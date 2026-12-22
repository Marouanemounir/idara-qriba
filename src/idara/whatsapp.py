"""WhatsApp channel (360dialog sandbox). Separate app: only this webhook is exposed to the Internet.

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

import httpx
from dotenv import load_dotenv
from fastapi import BackgroundTasks, FastAPI, Request, Response

from .bot import Bot
from .data import ROOT, Store

load_dotenv(ROOT / ".env")
API = "https://waba-sandbox.360dialog.io/v1"
QUOTA = 25  # sandbox limit, all sends included
CONTEXT_S = 600
MAX_AGE_S = 300  # an old retry is not worth one of the 25 messages
MAX_BODY = 256_000
MEDIA = {"audio", "image", "video", "document", "sticker", "location", "contacts"}
NOT_TEXT = ("Je ne lis que le texte pour le moment. Écrivez votre commune et votre démarche, par exemple « passeport à Rissani ».\n\n"
            "دابا كنقرا غير الكتابة. كتب ليا الجماعة والوثيقة اللي بغيتي.")
CARRIER = {"fr": "\nWhatsApp et 360dialog, qui transportent les messages, ont leurs propres règles de conservation.",
           "ar": "\nواتساب و 360dialog كيوصلو الرسائل، وعندهم القواعد ديالهم فالتخزين."}
HOOK = secrets.token_urlsafe(24)  # secret path, new at each start: the sandbox does not sign its calls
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


def send(target: dict, text: str):
    """One attempt only: every request counts towards the quota. Logs a status, never the content."""
    global sent
    sent += 1
    try:
        r = httpx.post(f"{API}/messages", headers={"D360-API-KEY": os.getenv("D360_API_KEY", "")}, timeout=15,
                       json={"messaging_product": "whatsapp", "recipient_type": "individual", **target, "type": "text", "text": {"body": text}})
        why = {401: "clé refusée", 403: "téléphone non lié à la clé", 429: f"quota de {QUOTA} messages épuisé"}.get(r.status_code, "")
        print(f"[whatsapp] envoi {sent} depuis le lancement : {r.status_code} {why}", flush=True)
    except httpx.HTTPError as e:
        print(f"[whatsapp] envoi {sent} échoué : {type(e).__name__}", flush=True)


def handle(m: dict):
    number, user = m.get("from"), m.get("from_user_id")
    who = number or user
    if not isinstance(who, str):
        return
    target = {"to": number} if number else {"recipient": user}
    if m.get("type") in MEDIA:
        return send(target, NOT_TEXT)
    body = m.get("text")
    text = body.get("body") if m.get("type") == "text" and isinstance(body, dict) else None
    if not isinstance(text, str) or not text.strip():
        return  # reactions, system events
    k = anonymous(who)
    with lock:  # keep the order of quick messages
        forget(time.time())
        r = bot.reply(text, contexts.get(k, (0, None))[1])
        contexts[k] = (time.time(), r["contexte"])
    send(target, r["texte"] + (CARRIER[r["langue"]] if r["type"] == "aide" else ""))


def messages(data) -> list[dict]:
    """Incoming messages of a webhook call. Delivery statuses are ignored."""
    try:
        return [m for e in data["entry"] for c in e["changes"] for m in c["value"].get("messages") or [] if isinstance(m, dict)]
    except (KeyError, TypeError, AttributeError):
        return []


@asynccontextmanager
async def lifespan(_):
    store.distances, store.offices, store.sheets, bot.m.zone_keys, bot.m.keywords
    yield


app = FastAPI(title="Idara Qriba WhatsApp", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)


@app.post("/whatsapp/{key}")
async def whatsapp(key: str, request: Request, tasks: BackgroundTasks):
    if not hmac.compare_digest(key.encode(), HOOK.encode()):
        return Response(status_code=404)
    raw = await request.body()
    if len(raw) > MAX_BODY:
        return Response(status_code=413)
    try:
        data = await request.json()
    except ValueError:
        return Response(status_code=400)
    for m in messages(data):
        if is_new(m):
            tasks.add_task(handle, m)
    return Response(status_code=200)  # at once: 360dialog retries after 5 seconds


@app.get("/sante")
def sante():
    return {"ok": True}
