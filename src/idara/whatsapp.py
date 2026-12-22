"""WhatsApp channel: Meta Cloud API (text and voice) or 360dialog sandbox (text only, spare). Separate app: only this webhook is exposed to the Internet.

Privacy: numbers and messages are never written or logged. A small context (known ids only) stays in RAM
for 10 minutes, under a keyed hash of the sender whose key dies with the process.
"""
import hashlib
import hmac
import os
import secrets
import threading
import time
from contextlib import asynccontextmanager

from urllib.parse import urlsplit

import httpx
from dotenv import load_dotenv
from fastapi import BackgroundTasks, FastAPI, Request, Response

from . import voice
from .bot import Bot
from .data import ROOT, Store

load_dotenv(ROOT / ".env")
API = "https://waba-sandbox.360dialog.io/v1"
GRAPH = "https://graph.facebook.com/v23.0"
MEDIA_HOSTS = (".fbsbx.com", ".facebook.com", ".fbcdn.net", ".whatsapp.net")  # the token is sent nowhere else
PROVIDER = "meta" if os.getenv("WHATSAPP_TOKEN") else "360dialog"  # the launcher can force the spare
QUOTA = 25  # 360dialog sandbox limit, all sends included
CONTEXT_S = 600
MAX_AGE_S = 300  # an old retry is not worth one of the 25 messages
MAX_BODY = 256_000
MEDIA = {"audio", "image", "video", "document", "sticker", "location", "contacts"}
NOT_TEXT = ("Je ne lis que le texte pour le moment. Écrivez votre commune et votre démarche, par exemple « passeport à Rissani ».\n\n"
            "دابا كنقرا غير الكتابة. كتب ليا الجماعة والوثيقة اللي بغيتي.")
NO_LISTENING = ("Je ne peux pas écouter les vocaux pour le moment. Écrivez votre commune et votre démarche.\n\n"
                "ما نقدرش نسمع الأوديو دابا. كتب ليا الجماعة والوثيقة اللي بغيتي.")
CARRIER_META = {"fr": "\nWhatsApp (Meta), qui transporte les messages, a ses propres règles de conservation. Vocal : l'audio est envoyé à Groq et la réponse lue à Microsoft.",
                "ar": "\nواتساب (Meta) كيوصل الرسائل، وعندو القواعد ديالو فالتخزين. الأوديو كيتصيفط ل Groq، والجواب المقروء ل Microsoft."}
CARRIER = {"fr": "\nWhatsApp et 360dialog, qui transportent les messages, ont leurs propres règles de conservation.",
           "ar": "\nواتساب و 360dialog كيوصلو الرسائل، وعندهم القواعد ديالهم فالتخزين."}
VERIFY = secrets.token_urlsafe(24)  # repeated by Meta when the address is registered
HOOK = secrets.token_urlsafe(24)  # secret path, new at each start: the 360dialog sandbox does not sign its calls
SALT = secrets.token_bytes(32)

store = Store()
bot = Bot(store)
lock = threading.Lock()
contexts: dict[str, tuple[float, dict]] = {}
seen: dict[str, float] = {}
sent = 0


def anonymous(value: str) -> str:
    return hmac.new(SALT, value.encode(), hashlib.sha256).hexdigest()


def forget(now: float):
    for k in [k for k, (t, _) in contexts.items() if now - t > CONTEXT_S]:
        del contexts[k]
    for k in [k for k, t in seen.items() if now - t > CONTEXT_S]:
        del seen[k]


def is_new(m: dict) -> bool:
    """Drop duplicates and old retries."""
    now, mid = time.time(), anonymous(str(m.get("id")))
    try:
        fresh = now - float(m.get("timestamp", 0)) <= MAX_AGE_S
    except (TypeError, ValueError):
        fresh = False
    with lock:
        forget(now)
        if not fresh or mid in seen:
            return False
        seen[mid] = now
        return True


def bearer() -> dict:
    return {"Authorization": f"Bearer {os.getenv('WHATSAPP_TOKEN', '')}"}


def numero() -> str:
    return os.getenv("WHATSAPP_PHONE_NUMBER_ID", "")


def send(target: dict, text: str):
    post(target, {"type": "text", "text": {"body": text}})


def post(target: dict, content: dict):
    """One attempt only: every request counts towards the sandbox quota. Logs a status, never the content."""
    global sent
    sent += 1
    try:
        meta = PROVIDER == "meta"
        r = httpx.post(f"{GRAPH}/{numero()}/messages" if meta else f"{API}/messages", timeout=15,
                       headers=bearer() if meta else {"D360-API-KEY": os.getenv("D360_API_KEY", "")},
                       json={"messaging_product": "whatsapp", "recipient_type": "individual", **target, **content})
        why = ({401: "jeton refusé ou expiré"} if meta else
               {401: "clé refusée", 403: "téléphone non lié à la clé", 429: f"quota de {QUOTA} messages épuisé"}).get(r.status_code, "")
        if meta and r.status_code >= 400:
            why += f" (erreur Meta {error_code(r)})"
        print(f"[whatsapp] envoi {sent} depuis le lancement : {r.status_code} {why}", flush=True)
    except httpx.HTTPError as e:
        print(f"[whatsapp] envoi {sent} échoué : {type(e).__name__}", flush=True)


def error_code(r) -> str:
    try:
        return str(int(r.json()["error"]["code"]))
    except (KeyError, TypeError, ValueError):
        return "inconnue"


def download(media: str) -> tuple[bytes, str]:
    """Voice note received by Meta. Kept in RAM only."""
    if not media.isalnum():
        raise ValueError("media id")
    info = httpx.get(f"{GRAPH}/{media}", params={"phone_number_id": numero()}, headers=bearer(), timeout=10)
    info.raise_for_status()
    info = info.json()
    url = urlsplit(info["url"])
    if url.scheme != "https" or not (url.hostname or "").endswith(MEDIA_HOSTS):
        raise ValueError("media host")
    if int(info.get("file_size") or 0) > voice.MAX_AUDIO:
        raise ValueError("too long")
    r = httpx.get(info["url"], headers=bearer(), timeout=15)
    r.raise_for_status()
    return r.content, info.get("mime_type") or "audio/ogg"


def send_voice(target: dict, text: str, lang: str):
    """The written answer is already sent: a failure here only loses the audio."""
    try:
        mp3 = voice.speak(text, lang)
        r = httpx.post(f"{GRAPH}/{numero()}/media", headers=bearer(), timeout=20,
                       data={"messaging_product": "whatsapp", "type": "audio/mpeg"}, files={"file": ("reponse.mp3", mp3, "audio/mpeg")})
        r.raise_for_status()
        post(target, {"type": "audio", "audio": {"id": r.json()["id"]}})
    except (voice.VoiceError, httpx.HTTPError, KeyError, ValueError) as e:
        print(f"[whatsapp] réponse audio impossible : {type(e).__name__}", flush=True)


def listen(m: dict) -> tuple[bool, str | None]:
    """(service worked, text heard)."""
    try:
        return True, voice.transcribe(*download(str(m["audio"]["id"])), None)
    except (voice.VoiceError, httpx.HTTPError, KeyError, TypeError, ValueError) as e:
        print(f"[whatsapp] écoute impossible : {type(e).__name__}", flush=True)
        return False, None


def handle(m: dict):
    number, user = m.get("from"), m.get("from_user_id")
    who = number or user
    if not isinstance(who, str):
        return
    target = {"to": number} if number else {"recipient": user}
    oral = m.get("type") == "audio" and PROVIDER == "meta"
    if m.get("type") in MEDIA and not oral:
        return send(target, NOT_TEXT)
    body = m.get("text")
    if oral:
        worked, text = listen(m)
        if not worked:
            return send(target, NO_LISTENING)
        if text is None:
            send(target, f"{voice.UNHEARD['ar']}\n\n{voice.UNHEARD['fr']}")
            return send_voice(target, voice.UNHEARD["ar"], "ar")
    else:
        text = body.get("body") if m.get("type") == "text" and isinstance(body, dict) else None
    if not isinstance(text, str) or not text.strip():
        return  # reactions, system events
    k = anonymous(who)
    with lock:  # keep the order of quick messages
        forget(time.time())
        r = bot.reply(text, contexts.get(k, (0, None))[1])
        contexts[k] = (time.time(), r["contexte"])
    carrier = CARRIER_META if PROVIDER == "meta" else CARRIER
    send(target, (f"🎤 « {text} »\n\n" if oral else "") + r["texte"] + (carrier[r["langue"]] if r["type"] == "aide" else ""))
    if oral:
        send_voice(target, voice.spoken(r), r["langue"])


def messages(data) -> list[dict]:
    """Incoming messages of a webhook call. Delivery statuses are ignored."""
    try:
        return [m for e in data["entry"] for c in e["changes"] for m in c["value"].get("messages") or [] if isinstance(m, dict)]
    except (KeyError, TypeError, AttributeError):
        return []


def log_failures(data):
    """Meta reports refused deliveries later, as a status. Only the error code is logged."""
    try:
        for e in data["entry"]:
            for c in e["changes"]:
                for s in c["value"].get("statuses") or []:
                    if s.get("status") == "failed":
                        print(f"[whatsapp] non remis : erreur Meta {[int(x['code']) for x in s.get('errors') or []]}", flush=True)
    except (KeyError, TypeError, AttributeError, ValueError):
        pass


def signed(raw: bytes, header: str) -> bool:
    secret = os.getenv("WHATSAPP_APP_SECRET", "")
    good = "sha256=" + hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest()
    return bool(secret) and hmac.compare_digest(good.encode(), header.encode())


@asynccontextmanager
async def lifespan(_):
    store.distances, store.offices, store.sheets, bot.m.zone_keys, bot.m.keywords
    yield


app = FastAPI(title="Idara Qriba WhatsApp", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)


@app.get("/whatsapp/{key}")
def verify(key: str, request: Request):
    """Meta checks the address before saving it."""
    q = request.query_params
    if hmac.compare_digest(key.encode(), HOOK.encode()) and hmac.compare_digest(q.get("hub.verify_token", "").encode(), VERIFY.encode()):
        return Response(q.get("hub.challenge", ""), media_type="text/plain")
    return Response(status_code=404)


@app.post("/whatsapp/{key}")
async def whatsapp(key: str, request: Request, tasks: BackgroundTasks):
    if not hmac.compare_digest(key.encode(), HOOK.encode()):
        return Response(status_code=404)
    raw = await request.body()
    if len(raw) > MAX_BODY:
        return Response(status_code=413)
    if PROVIDER == "meta" and not signed(raw, request.headers.get("x-hub-signature-256", "")):
        print("[whatsapp] appel refusé : signature invalide (vérifiez WHATSAPP_APP_SECRET)", flush=True)
        return Response(status_code=403)
    try:
        data = await request.json()
    except ValueError:
        return Response(status_code=400)
    log_failures(data)
    for m in messages(data):
        if is_new(m):
            tasks.add_task(handle, m)
    return Response(status_code=200)  # at once: the sender retries when we are slow


@app.get("/sante")
def sante():
    return {"ok": True}
