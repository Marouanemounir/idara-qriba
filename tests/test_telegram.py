"""Telegram channel with fake calls: no real chat, no real token."""
import time

import pytest

from idara import telegram as t
from idara.bot import dh


class Reply:
    def __init__(self, result=None, content=b"", status_code=200):
        self.result, self.content, self.status_code = result, content, status_code

    def json(self):
        return {"ok": True, "result": self.result}


@pytest.fixture
def chat(monkeypatch):
    out = []
    monkeypatch.setenv("TELEGRAM_TOKEN", "secret-token")
    monkeypatch.setattr(t.bot, "llm", lambda *_: None)
    monkeypatch.setattr(t.voice, "speak", lambda text, lang: f"{lang}:{text}".encode())
    monkeypatch.setattr(t.voice, "transcribe", lambda *_: "بغيت لاكارط فورزازات")

    def post(url, **k):
        out.append((url.rsplit("/", 1)[1], k.get("json") or k))
        return Reply({"file_path": "voice/1.oga"})
    monkeypatch.setattr(t.httpx, "post", post)
    monkeypatch.setattr(t.httpx, "get", lambda *_, **__: Reply(content=b"ogg"))
    t.contexts.clear()

    def go(text=None, who=1000000001, kind="private", **over):
        t.safe({"chat": {"id": who, "type": kind}, "date": int(time.time())} | ({"text": text} if text else {}) | over)
        new = out[:]
        out.clear()
        return new
    return go


NOTE = {"voice": {"file_id": "a", "mime_type": "audio/ogg", "file_size": 9}}


def said(calls):
    return next(k for m, k in calls if m == "sendMessage")


def test_voice_note_gets_the_audio_first_with_a_short_text(chat):
    calls = chat(**NOTE)
    assert [m for m, _ in calls] == ["sendChatAction", "getFile", "sendVoice"]
    k = calls[-1][1]
    assert k["files"]["voice"][1].startswith(b"ar:")
    cap = k["data"]["caption"]
    assert "بغيت لاكارط" in cap and "🔎" in cap and "الوثائق" in cap


def test_long_text_follows_the_audio(chat, monkeypatch):
    monkeypatch.setattr(t, "CAPTION", 50)
    calls = chat(**NOTE)
    assert [m for m, _ in calls][-2:] == ["sendVoice", "sendMessage"] and "caption" not in calls[-2][1]["data"]


def test_text_gets_text_only(chat):
    calls = chat("casier judiciaire à Imilchil")
    assert [m for m, _ in calls] == ["sendMessage"] and "Er-Rich" in calls[0][1]["text"] and "<b>" in calls[0][1]["text"]


def test_conversation_continues_and_is_not_shared(chat):
    chat("passeport")
    assert "<b>Passeport" not in said(chat("Er-Rissani", who=2))["text"]
    assert "<b>Passeport" in said(chat("Er-Rissani"))["text"]


def test_start_and_unknown_request(chat):
    assert "Idara Qriba" in said(chat("/start"))["text"]
    assert said(chat("certificat de célibat à Zagora"))["text"].startswith("Je ne sais pas")


def test_official_list_is_proposed_then_chosen(chat):
    assert "liste officielle" in said(chat("permis de construire à Zagora"))["text"]
    assert "a7efb3a8-1ef0-4e36-a0b2-cc1bc1482127" in said(chat("1"))["text"]


def test_silence_and_failures_keep_a_clear_answer(chat, monkeypatch):
    def fail(*_):
        raise t.voice.VoiceError("x")
    monkeypatch.setattr(t.voice, "speak", fail)
    assert "الإدارة المختصة" in said(chat(**NOTE))["text"]
    monkeypatch.setattr(t.voice, "transcribe", lambda *_: None)
    assert "pas bien entendu" in said(chat(**NOTE))["text"]  # the voice is down too
    monkeypatch.setattr(t.voice, "transcribe", fail)
    assert "pas écouter" in said(chat(**NOTE))["text"]


def test_old_and_group_messages_are_ignored(chat):
    assert chat("passeport", date=1) == [] and chat("passeport", kind="group") == []


def test_photo_gets_a_clear_message(chat):
    assert "pas ce type" in said(chat(photo=[{}]))["text"]


def test_markup_is_escaped():
    assert t.rich("*A* <b> & 1*") == "<b>A</b> &lt;b&gt; &amp; 1*"


def test_nothing_private_is_kept_or_logged(chat, monkeypatch, capfd):
    chat("casier judiciaire à Imilchil")

    def cut(*_, **__):
        raise t.httpx.ConnectError("https://api.telegram.org/botsecret-token/x")
    monkeypatch.setattr(t.httpx, "post", cut)
    chat("passeport à Rissani")
    log = "".join(capfd.readouterr())
    assert "message perdu : ConnectError" in log
    assert not any(x in log + repr(t.contexts) for x in ("1000000001", "Imilchil", "Rissani", "secret-token"))


def test_every_answer_fits_in_one_message(store, bot):
    zone = [c for c, v in store.communes.items() if v["en_zone"]]
    assert max(len(bot.answer(c, d, l)["texte"]) for c in zone[::4] for d in store.sheets for l in ("fr", "ar")) < 4000


def test_short_text_keeps_the_same_numbers_and_the_source(store, bot):
    zone = [c for c, v in store.communes.items() if v["en_zone"]]
    fits = []
    for c in zone[::7]:
        for d in store.sheets:
            for lang in ("fr", "ar"):
                r = bot.answer(c, d, lang)
                b = t.brief(r["resultat"], lang)
                total = r["resultat"]["cout"]["total"]["valeur"]
                assert r["resultat"]["source"]["url"] in b and all(x in b for x in r["resultat"]["pieces"][lang] or [])
                assert total is None or dh(total) in b
                fits.append(len(b) <= t.CAPTION - 60)
    print(sum(fits), len(fits))
