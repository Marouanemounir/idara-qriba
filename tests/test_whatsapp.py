"""WhatsApp webhook with fake messages: 360dialog is never called, no real number."""
import itertools
import json
import time

import pytest
from fastapi.testclient import TestClient

from idara import whatsapp as w

ids = itertools.count()


class Reply:
    status_code = 201


@pytest.fixture
def chat(monkeypatch):
    out = []
    monkeypatch.setattr(w, "PROVIDER", "360dialog")
    monkeypatch.setenv("D360_API_KEY", "test-key")
    monkeypatch.setattr(w.httpx, "post", lambda url, **k: out.append((url, k)) or Reply())
    monkeypatch.setattr(w.bot, "llm", lambda *_: None)
    monkeypatch.setattr(w, "sent", 0)
    w.contexts.clear(), w.seen.clear()
    c = TestClient(w.app)

    def go(body="", who="10000000000", path=None, **over):
        m = {"from": who, "id": f"wamid.{next(ids)}", "timestamp": str(int(time.time())), "type": "text", "text": {"body": body}} | over
        r = c.post(path or f"/whatsapp/{w.HOOK}", json={"entry": [{"changes": [{"field": "messages", "value": {"messages": [m]}}]}]})
        go.status = r.status_code
        new = [k["json"] for _, k in out]
        out.clear()
        return new[0]["text"]["body"] if new else None
    go.client, go.out = c, out
    return go


def test_answer_in_french_and_darija(chat):
    assert "Er-Rich" in chat("casier judiciaire à Imilchil")
    assert "ورزازات" in chat("بغيت لاكارط فورزازات")


def test_request_sent_to_360dialog(chat, monkeypatch):
    got = []
    monkeypatch.setattr(w.httpx, "post", lambda url, **k: got.append((url, k)) or Reply())
    chat("passeport")
    url, k = got[0]
    assert url == "https://waba-sandbox.360dialog.io/v1/messages" and k["headers"] == {"D360-API-KEY": "test-key"}
    assert k["json"]["to"] == "10000000000" and k["json"]["messaging_product"] == "whatsapp" and "recipient" not in k["json"]


def test_hidden_number_uses_the_user_id(chat, monkeypatch):
    got = []
    monkeypatch.setattr(w.httpx, "post", lambda url, **k: got.append(k["json"]) or Reply())
    chat("passeport", who=None, from_user_id="MA.123")
    assert got[0]["recipient"] == "MA.123" and "to" not in got[0]


def test_conversation_continues(chat):
    assert "dans quelle commune" in chat("passeport")
    assert "Passeport" in chat("Er-Rissani")
    assert "Er-Rissani" in chat("et le casier judiciaire ?")


def test_two_people_never_share_a_context(chat):
    chat("passeport")
    assert "*Passeport" not in chat("Er-Rissani", who="10000000001")


def test_context_is_forgotten_after_ten_minutes(chat):
    chat("passeport")
    k, (t, ctx) = next(iter(w.contexts.items()))
    w.contexts[k] = (t - w.CONTEXT_S - 1, ctx)
    assert "*Passeport" not in chat("Er-Rissani")


def test_memory_holds_no_number_and_no_message(chat):
    chat("casier judiciaire à Imilchil")
    held = repr((w.contexts, w.seen))
    assert w.contexts and "10000000000" not in held and "Imilchil" not in held and "wamid" not in held


def test_nothing_private_is_logged(chat, caplog, capfd):
    caplog.set_level(0)
    chat("casier judiciaire à Imilchil")
    # The test client itself logs the address it calls: keep only the records of the server
    seen = "".join(r.getMessage() for r in caplog.records if "testserver" not in r.getMessage()) + "".join(capfd.readouterr())
    assert "envoi 1" in seen and not any(x in seen for x in ("10000000000", "Imilchil", "test-key", w.HOOK))


def test_duplicate_and_old_messages_do_not_spend_the_quota(chat):
    assert chat("passeport", id="same") and chat("passeport", id="same") is None
    assert chat("passeport", timestamp=str(int(time.time()) - 3600)) is None
    assert chat("passeport", timestamp="x") is None and w.sent == 1


def test_wrong_path_is_refused(chat):
    assert chat("passeport", path="/whatsapp/faux") is None and chat.status == 404
    assert [chat.client.get(p).status_code for p in ("/", "/docs", "/openapi.json", "/cout", "/chat")] == [404] * 5


def test_statuses_reactions_and_garbage_are_ignored(chat):
    url = f"/whatsapp/{w.HOOK}"
    for d in ({"entry": [{"changes": [{"value": {"statuses": [{"status": "read"}]}}]}]}, {}, [], {"entry": None}, {"entry": [{"changes": [{"value": {"messages": ["x"]}}]}]}):
        assert chat.client.post(url, content=json.dumps(d)).status_code == 200
    assert chat.client.post(url, content="{").status_code == 400
    assert chat(type="reaction") is None and chat(type="text", text="x") is None and w.sent == 0


def test_voice_and_images_get_a_clear_message(chat):
    assert "que le texte" in chat(type="audio", audio={"id": "1"})


def test_unknown_request_says_i_do_not_know(chat):
    assert chat("certificat de célibat à Zagora").startswith("Je ne sais pas")


def test_network_failure_does_not_crash(chat, monkeypatch, capfd):
    def fail(*_, **__):
        raise w.httpx.ConnectError("x")
    monkeypatch.setattr(w.httpx, "post", fail)
    chat("passeport")
    assert chat.status == 200 and "échoué" in capfd.readouterr().out


def test_every_answer_fits_in_one_message(store, bot):
    zone = [c for c, v in store.communes.items() if v["en_zone"]]
    assert max(len(bot.answer(c, d, l)["texte"]) for c in zone[::4] for d in store.sheets for l in ("fr", "ar")) < 4096
