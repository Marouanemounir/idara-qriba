"""Meta channel with fake calls: signature, voice note in, written and spoken answers out."""
import hashlib
import hmac
import itertools
import json
import time

import pytest
from fastapi.testclient import TestClient

from idara import whatsapp as w

ids = itertools.count()


class Reply:
    def __init__(self, data=None, content=b"", status_code=200):
        self.data, self.content, self.status_code = data or {}, content, status_code

    def json(self):
        return self.data

    def raise_for_status(self):
        pass


@pytest.fixture
def meta(monkeypatch):
    out, got, media = [], [], {"url": "https://lookaside.fbsbx.com/x"}
    for k, v in {"WHATSAPP_TOKEN": "tok", "WHATSAPP_PHONE_NUMBER_ID": "42", "WHATSAPP_APP_SECRET": "sec"}.items():
        monkeypatch.setenv(k, v)
    monkeypatch.setattr(w, "PROVIDER", "meta")
    monkeypatch.setattr(w.bot, "llm", lambda *_: None)
    monkeypatch.setattr(w.voice, "speak", lambda text, lang: f"{lang}:{text}".encode())
    monkeypatch.setattr(w.voice, "transcribe", lambda *_: "بغيت لاكارط فورزازات")

    def get(url, **k):
        got.append(url)
        return Reply({"url": media["url"], "mime_type": "audio/ogg", "file_size": 10}) if "graph" in url else Reply(content=b"ogg")

    def post(url, **k):
        if url.endswith("/media"):
            out.append(("media", k["files"]["file"][1].decode()))
            return Reply({"id": "77"})
        out.append((k["json"]["type"], k["json"][k["json"]["type"]]))
        return Reply()
    monkeypatch.setattr(w.httpx, "get", get)
    monkeypatch.setattr(w.httpx, "post", post)
    w.contexts.clear(), w.seen.clear()
    c = TestClient(w.app)

    def go(secret="sec", **over):
        m = {"from": "10000000000", "id": f"m{next(ids)}", "timestamp": str(int(time.time()))} | over
        raw = json.dumps({"entry": [{"changes": [{"value": {"messages": [m]}}]}]}).encode()
        sig = "sha256=" + hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest()
        go.status = c.post(f"/whatsapp/{w.HOOK}", content=raw, headers={"X-Hub-Signature-256": sig}).status_code
        new = out[:]
        out.clear()
        return new
    go.client, go.got, go.media = c, got, media
    return go


VOICE = {"type": "audio", "audio": {"id": "123", "voice": True}}


def test_voice_note_gets_written_and_spoken_answers(meta):
    text, media, audio = meta(**VOICE)
    assert text[0] == "text" and "بغيت لاكارط" in text[1]["body"] and "الإدارة المختصة" in text[1]["body"]
    assert media[1].startswith("ar:") and audio == ("audio", {"id": "77"})


def test_text_gets_text_only(meta):
    assert [k for k, _ in meta(type="text", text={"body": "passeport à Rissani"})] == ["text"]


def test_silence_invents_nothing(meta, monkeypatch):
    monkeypatch.setattr(w.voice, "transcribe", lambda *_: None)
    assert "pas bien entendu" in meta(**VOICE)[0][1]["body"]


def test_listening_or_speaking_failure_keeps_a_written_answer(meta, monkeypatch):
    def fail(*_):
        raise w.voice.VoiceError("x")
    monkeypatch.setattr(w.voice, "speak", fail)
    assert [k for k, _ in meta(**VOICE)] == ["text"]
    monkeypatch.setattr(w.voice, "transcribe", fail)
    assert "pas écouter" in meta(**VOICE)[0][1]["body"]


def test_token_is_never_sent_to_another_host(meta):
    meta.media["url"] = "https://evil.example/fbsbx.com"
    assert "pas écouter" in meta(**VOICE)[0][1]["body"] and not any("evil" in u for u in meta.got)


def test_wrong_signature_is_refused(meta):
    assert meta(secret="other", type="text", text={"body": "passeport"}) == [] and meta.status == 403


def test_address_verification(meta):
    ok = {"hub.mode": "subscribe", "hub.verify_token": w.VERIFY, "hub.challenge": "99"}
    r = meta.client.get(f"/whatsapp/{w.HOOK}", params=ok)
    assert r.status_code == 200 and r.text == "99"
    assert meta.client.get(f"/whatsapp/{w.HOOK}", params=ok | {"hub.verify_token": "x"}).status_code == 404
    assert meta.client.get("/whatsapp/faux", params=ok).status_code == 404
