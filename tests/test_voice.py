"""Voice routes with fake external services: no network, no real voice."""
import base64

import pytest
from fastapi.testclient import TestClient

from idara import api, voice

c = TestClient(api.app)
AUDIO = base64.b64encode(b"fake").decode()


def whisper(text, no_speech=0.01, logprob=-0.2):
    return {"text": text, "segments": [{"no_speech_prob": no_speech, "avg_logprob": logprob}]}


class Fake:
    def __init__(self, data):
        self.data = data

    def raise_for_status(self):
        pass

    def json(self):
        return self.data


@pytest.fixture
def ask(monkeypatch):
    monkeypatch.setattr(api.bot, "llm", lambda *_: None)

    def go(data, lang="ar", ctx=None):
        monkeypatch.setattr(voice.httpx, "post", lambda *a, **k: Fake(data))
        r = c.post("/vocal", json={"audio": AUDIO, "langue": lang, "contexte": ctx})
        assert r.status_code == 200
        return r.json()
    return go


def test_darija_question(ask):
    r = ask(whisper("بغيت السجل العدلي وأنا ساكن في إملشيل."))
    assert r["resultat"]["guichet"]["localise"]["commune"] == "Er-Rich" and r["entendu"].startswith("بغيت")
    assert "ميتين وتلاتة وخمسين" in r["oral"] and "ساعتين وخمسة وخمسين دقيقة" in r["oral"] and "http" not in r["oral"]


def test_french_question(ask):
    assert "2 heures 55 minutes" in ask(whisper("Casier judiciaire à Imilchil"), "fr")["oral"]


@pytest.mark.parametrize("data", [whisper("اشتركوا في القناة", no_speech=0.9), whisper("بغيت الباسبور", logprob=-1.4), whisper(""), {"text": "x"}, whisper("ترجمة نانسي قنقر"), whisper("Sous-titrage Société Radio-Canada"),
                                  whisper(voice.HINT["ar"]), whisper("فورزازات، الريصاني، إملشيل، زاكورة، تنغير")])
def test_silence_never_becomes_a_question(ask, data):
    ctx = {"demarche": "cnie", "commune": None}
    r = ask(data, ctx=ctx)
    assert r["type"] == "je_ne_sais_pas" and r["entendu"] is None and r["resultat"] is None and r["contexte"] == ctx


def test_conversation_and_spoken_number(ask):
    r = ask(whisper("بغيت الباسبور"))
    assert "جماعة" in r["oral"] and r["contexte"]["demarche"] == "passeport"
    r = ask(whisper("إملشيل."), ctx=r["contexte"])
    assert r["type"] == "reponse"
    assert ask(whisper("جوج"))["entendu"] == "2"


def test_spoken_text_is_short_for_every_answer(store, bot):
    zone = [x for x, v in store.communes.items() if v["en_zone"]]
    for code in zone[::5]:
        for s in store.sheets:
            for lang in ("ar", "fr"):
                r = bot.answer(code, s, lang)
                t = voice.spoken(r)
                assert 20 < len(t) < voice.MAX_SPOKEN and "http" not in t
                if r["resultat"]["cout"]["total"]["valeur"] is None:
                    assert ("pas disponible" if lang == "fr" else "ما عرفتوش بالضبط") in t


def test_services_down(monkeypatch):
    def fail(*_, **__):
        raise voice.httpx.ConnectError("x")
    monkeypatch.setattr(voice.httpx, "post", fail)
    assert c.post("/vocal", json={"audio": AUDIO}).status_code == 503
    monkeypatch.setattr(voice.edge_tts, "Communicate", fail)
    assert c.post("/voix", json={"texte": "salam"}).status_code == 503


def test_bad_input_is_refused():
    assert c.post("/vocal", json={"audio": "@@"}).status_code == 400
    assert c.post("/vocal", json={"audio": AUDIO, "type": "text/html"}).status_code == 422
    assert c.post("/voix", json={"texte": "x" * 701}).status_code == 422


def test_no_sentence_is_lost_when_split():
    t = "السجل العدلي، إملشيل. تقدر ما تتنقلش. " * 5 + "واش قصدك إملشيل؟ نعم"
    assert " ".join(voice.pieces(t)) == t and len(voice.pieces(t)) > 2


def test_numbers_in_moroccan_words():
    say = voice.darija
    assert say(946) == "تسعمية وستة وربعين" and say(1942) == "ألف وتسعمية واتنين وربعين" and say(75) == "خمسة وسبعين"
    assert say(300) == "تلتمية" and say(2015) == "ألفين وخمسطاش" and say(12000) == "12000"
    assert all(say(n) and "  " not in say(n) for n in range(1, 10000)) and len({say(n) for n in range(1, 10000)}) == 9999
    assert voice.spoken_duration(175, "ar") == "ساعتين وخمسة وخمسين دقيقة" and voice.spoken_duration(0, "ar")


def test_prepared_voice_only_when_every_sentence_exists(monkeypatch, tmp_path):
    monkeypatch.setattr(voice, "RECORDED", tmp_path)
    voice.record_path("جملة أولى.").write_bytes(b"A")
    assert voice.recorded("جملة أولى. جملة تانية.") is None and voice.recorded("") is None
    voice.record_path("جملة تانية.").write_bytes(b"B")
    assert voice.speak("جملة أولى. جملة تانية.", "ar") == b"AB"


def test_spoken_question_uses_the_everyday_name(bot):
    assert voice.spoken(bot.reply("بغيت لاكارط ناسيونال")) == "لاكارط ناسيونال: فأينا جماعة ساكن؟"
    assert voice.spoken(bot.reply("بغيت السجل العدلي")).startswith("السجل العدلي: ")


def test_cloned_voice_first_and_other_voice_when_it_fails(monkeypatch, tmp_path):
    ref = tmp_path / "reference.wav"
    ref.write_bytes(b"RIFF")
    monkeypatch.setattr(voice, "REFERENCE", ref)
    monkeypatch.setattr(voice, "RECORDED", tmp_path)
    voice.record_path("سلام.").write_bytes(b"prepared")
    sent = []

    class R:
        status_code = 200

        def json(self):
            return {"audio_data": base64.b64encode(b"cloned").decode()}
    monkeypatch.setattr(voice.httpx, "post", lambda url, **k: sent.append((url, k["json"])) or R())
    monkeypatch.delenv("MISTRAL_API_KEY", raising=False)
    assert voice.speak("سلام.", "ar") == b"prepared" and not sent
    monkeypatch.setenv("MISTRAL_API_KEY", "k")
    assert voice.speak("سلام.", "ar") == b"cloned"
    assert sent[0][1]["input"] == "سلام." and base64.b64decode(sent[0][1]["ref_audio"]) == b"RIFF"
    R.status_code = 429
    assert voice.speak("سلام.", "ar") == b"prepared"
    assert not (tmp_path / "pret").exists()  # live answers leave no trace
    (tmp_path / "pret").mkdir()
    voice.ready_path("سلام.").write_bytes(b"demo")
    assert voice.speak("سلام.", "ar") == b"demo"


def test_voxtral_writes_and_whisper_rejects_silence(monkeypatch):
    talk = {"text": "يجب", "language": "arabic", "segments": [{"no_speech_prob": 0.0, "avg_logprob": -0.2}]}
    monkeypatch.setenv("MISTRAL_API_KEY", "k")
    monkeypatch.setattr(voice, "voxtral", lambda *_: "خاصك")
    monkeypatch.setattr(voice, "whisper", lambda *_: talk)
    assert voice.transcribe(b"x", "audio/ogg", None) == "خاصك"
    monkeypatch.setattr(voice, "whisper", lambda *_: {"text": "", "segments": []})
    assert voice.transcribe(b"x", "audio/ogg", None) is None
    monkeypatch.setattr(voice, "whisper", lambda *_: talk)
    monkeypatch.setattr(voice, "voxtral", lambda *_: None)
    assert voice.transcribe(b"x", "audio/ogg", None) == "يجب"

    def busy(*_):
        raise voice.VoiceError("x")
    monkeypatch.setattr(voice, "whisper", busy)
    monkeypatch.setattr(voice, "voxtral", lambda *_: "")
    assert voice.transcribe(b"x", "audio/ogg", None) is None
    monkeypatch.setattr(voice, "voxtral", lambda *_: "خاصك")
    assert voice.transcribe(b"x", "audio/ogg", None) == "خاصك"


def test_french_is_written_by_whisper(monkeypatch):
    monkeypatch.setenv("MISTRAL_API_KEY", "k")
    monkeypatch.setattr(voice, "voxtral", lambda *_: "casier à إملشيل")
    monkeypatch.setattr(voice, "whisper", lambda *_: {"text": "casier à Imilchil", "language": "french", "segments": [{"no_speech_prob": 0.0, "avg_logprob": -0.2}]})
    assert voice.transcribe(b"x", "audio/ogg", None) == "casier à Imilchil"
