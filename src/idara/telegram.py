"""Telegram channel: text and voice notes in, written and spoken answers out. Long polling, so no public address.

Privacy: ids and messages are never written or logged. A small context (known ids only) stays in RAM
for 10 minutes, under a keyed hash of the chat whose key dies with the process.
The token is part of Telegram addresses: errors are logged by type only.
"""
import hashlib
import hmac
import html
import json
import os
import re
import secrets
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import httpx
from dotenv import load_dotenv

from . import voice
from .bot import Bot, brief
from .data import ROOT, Store

load_dotenv(ROOT / ".env")
HOST = "https://api.telegram.org"
CAPTION = 1000  # Telegram allows 1024 characters under a voice note
CONTEXT_S = 600
MAX_AGE_S = 300  # do not answer old messages received while the bot was off
SALT = secrets.token_bytes(32)
NOT_READ = ("Je lis le texte et j'écoute les vocaux, mais pas ce type de message.\n\n"
            "كنقرا الكتابة وكنسمع الأوديو، ولكن ماشي هاد النوع ديال الرسائل.")
NO_LISTENING = ("Je ne peux pas écouter ce vocal pour le moment. Écrivez votre commune et votre démarche.\n\n"
                "ما نقدرش نسمع هاد الأوديو دابا. كتب ليا الجماعة والوثيقة اللي بغيتي.")
CARRIER = {"fr": "\nTelegram, qui transporte les messages, a ses propres règles de conservation. Vocal : l'audio est envoyé à Groq et Mistral, et la réponse lue à Mistral ou à Microsoft.",
           "ar": "\nتيليغرام كيوصل الرسائل، وعندو القواعد ديالو فالتخزين. الأوديو كيتصيفط ل Groq و Mistral، والجواب المقروء ل Mistral ولا Microsoft."}

store = Store()
bot = Bot(store)
lock = threading.Lock()
contexts: dict[str, tuple[float, dict]] = {}


class Refused(Exception):
    """Telegram refused the call. Holds the code only."""

    def __init__(self, code):
        super().__init__(f"code {code}")
        self.code = code


def call(method: str, wait=15, files=None, **data):
    url = f"{HOST}/bot{os.getenv('TELEGRAM_TOKEN', '')}/{method}"
    r = httpx.post(url, data=data, files=files, timeout=wait) if files else httpx.post(url, json=data, timeout=wait)
    if r.status_code != 200:
        raise Refused(r.status_code)
    return r.json()["result"]


def rich(text: str) -> str:
    """The *bold* of the shared answers, in Telegram HTML."""
    return re.sub(r"\*([^*\n]+)\*", r"<b>\1</b>", html.escape(text, quote=False))


def send(chat: int, text: str, options=()):
    call("sendMessage", chat_id=chat, text=rich(text), parse_mode="HTML", link_preview_options={"is_disabled": True}, reply_markup=keyboard(options))


def keyboard(options) -> dict:
    return {"keyboard": [[{"text": o}] for o in options], "resize_keyboard": True, "one_time_keyboard": True} if options else {"remove_keyboard": True}


def send_voice(chat: int, oral: str, lang: str, short: str, full: str, options=()):
    """Voice note first, with the short text under it. The full written answer replaces both when the voice fails."""
    fits = len(short) <= CAPTION
    try:
        call("sendVoice", wait=30, files={"voice": ("reponse.mp3", voice.speak(oral, lang), "audio/mpeg")}, chat_id=str(chat),
             reply_markup=json.dumps(keyboard(options)), **({"caption": rich(short), "parse_mode": "HTML"} if fits else {}))
    except (voice.VoiceError, Refused, httpx.HTTPError) as e:
        print(f"[telegram] réponse audio impossible : {type(e).__name__} {getattr(e, 'code', '')}", flush=True)
        return send(chat, full, options)
    if not fits:
        send(chat, short, options)


def listen(note: dict) -> tuple[bool, str | None]:
    """(service worked, text heard). The audio stays in RAM."""
    try:
        if int(note.get("file_size") or 0) > voice.MAX_AUDIO:
            raise ValueError("too long")
        path = call("getFile", file_id=note["file_id"])["file_path"]
        r = httpx.get(f"{HOST}/file/bot{os.getenv('TELEGRAM_TOKEN', '')}/{path}", timeout=15)
        if r.status_code != 200:
            raise Refused(r.status_code)
        return True, voice.transcribe(r.content, note.get("mime_type") or "audio/ogg", None)
    except (voice.VoiceError, Refused, httpx.HTTPError, KeyError, TypeError, ValueError) as e:
        print(f"[telegram] écoute impossible : {type(e).__name__} {getattr(e, 'code', '')}", flush=True)
        return False, None


def handle(m: dict):
    chat = m["chat"]["id"]
    if m["chat"].get("type") != "private" or time.time() - m.get("date", 0) > MAX_AGE_S:
        return
    note, text = m.get("voice") or m.get("audio"), m.get("text")
    if note:
        call("sendChatAction", chat_id=chat, action="record_voice")
        worked, text = listen(note)
        if not worked:
            return send(chat, NO_LISTENING)
        if text is None:
            both = f"{voice.UNHEARD['ar']}\n\n{voice.UNHEARD['fr']}"
            return send_voice(chat, voice.UNHEARD["ar"], "ar", both, both)
    if not text:
        return send(chat, NOT_READ)
    k = hmac.new(SALT, str(chat).encode(), hashlib.sha256).hexdigest()
    if text.startswith("/"):  # /start, /help
        hello = [bot.reply(x, None) for x in ("bonjour", "سلام")]
        with lock:
            contexts.pop(k, None)
        return send(chat, "\n\n".join(r["texte"] + CARRIER[r["langue"]] for r in hello))
    with lock:  # keep the order of quick messages
        now = time.time()
        for old in [x for x, (t, _) in contexts.items() if now - t > CONTEXT_S]:
            del contexts[old]
        r = bot.reply(text, contexts.get(k, (0, None))[1])
        contexts[k] = (now, r["contexte"])
    full = r["texte"] + (CARRIER[r["langue"]] if r["type"] == "aide" else "")
    if not note:
        return send(chat, full, r["options"])
    said = f"🎤 « {text} »\n\n"
    send_voice(chat, voice.spoken(r), r["langue"], said + (brief(r["resultat"], r["langue"]) if r["resultat"] else full), said + full, r["options"])


def safe(m: dict):
    start = time.time()
    try:
        handle(m)
        print(f"[telegram] message traité en {time.time() - start:.1f} s", flush=True)
    except Exception as e:  # one bad message must not stop the bot
        print(f"[telegram] message perdu : {type(e).__name__} {getattr(e, 'code', '')}", flush=True)


def run():
    """Poll until Ctrl+C. Survives network cuts."""
    store.distances, store.offices, store.sheets, bot.m.zone_keys, bot.m.keywords
    print(f"PRÊT. Ouvrez Telegram et écrivez à @{call('getMe')['username']}. Ctrl+C pour arrêter.", flush=True)
    offset = 0
    with ThreadPoolExecutor(4) as pool:
        while True:
            try:
                for u in call("getUpdates", wait=40, timeout=25, offset=offset, limit=50, allowed_updates=["message"]):
                    offset = u["update_id"] + 1
                    if "message" in u:
                        pool.submit(safe, u["message"])
            except (Refused, httpx.HTTPError) as e:
                if getattr(e, "code", 0) == 401:
                    raise
                print("[telegram] un autre lancement utilise déjà ce bot" if getattr(e, "code", 0) == 409
                      else f"[telegram] réseau : {type(e).__name__} {getattr(e, 'code', '')}", flush=True)
                time.sleep(3)
