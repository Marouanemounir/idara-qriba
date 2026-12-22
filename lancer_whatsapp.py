"""Start the WhatsApp demo with one command: local server, public tunnel, then webhook registration.

Uses Meta (text and voice) when WHATSAPP_TOKEN is set, or 360dialog (text only) with --360dialog.

Stop with Ctrl+C. The public address and its secret path change at each start.
"""
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
PORT = 8001


def tunnel_program() -> str | None:
    return shutil.which("cloudflared") or next((str(p) for v in ("ProgramFiles(x86)", "ProgramFiles") if os.getenv(v)
                                               and (p := Path(os.environ[v]) / "cloudflared/cloudflared.exe").exists()), None)


def wait_until(check, seconds: int) -> bool:
    end = time.time() + seconds
    while time.time() < end:
        if check():
            return True
        time.sleep(1)
    return False


def register(w, address: str) -> str | None:
    """Give our public address to the provider. Returns the reason of a refusal."""
    import httpx

    def refused(r, step):
        return f"{step} : code {r.status_code}, erreur Meta {w.error_code(r)}" if r.status_code >= 300 else None
    if w.PROVIDER != "meta":
        r = httpx.post(f"{w.API}/configs/webhook", headers={"D360-API-KEY": os.environ["D360_API_KEY"]}, json={"url": address}, timeout=20)
        return f"360dialog : code {r.status_code}. Vérifiez la clé." if r.status_code >= 300 else None
    r = httpx.get(f"{w.GRAPH}/{w.numero()}", params={"fields": "health_status"}, headers=w.bearer(), timeout=20)
    if why := refused(r, "jeton ou numéro"):
        return why
    ids = {e["entity_type"]: e["id"] for e in r.json()["health_status"]["entities"]}
    if not {"APP", "WABA"} <= ids.keys():
        return "Meta ne donne pas l'identifiant de l'application ou du compte."
    r = httpx.post(f"{w.GRAPH}/{ids['APP']}/subscriptions", timeout=30,
                   data={"object": "whatsapp_business_account", "callback_url": address, "verify_token": w.VERIFY, "fields": "messages",
                         "access_token": f"{ids['APP']}|{os.environ['WHATSAPP_APP_SECRET']}"})
    if why := refused(r, "adresse du webhook"):
        return why
    return refused(httpx.post(f"{w.GRAPH}/{ids['WABA']}/subscribed_apps", headers=w.bearer(), timeout=20), "abonnement du compte")


def main() -> int:
    import httpx
    import uvicorn

    from idara import whatsapp as w

    def alive(base):
        try:
            return httpx.get(f"{base}/sante", timeout=5).status_code == 200
        except httpx.HTTPError:
            return False

    program = tunnel_program()
    if "--360dialog" in sys.argv:
        w.PROVIDER = "360dialog"
    needed = ["WHATSAPP_TOKEN", "WHATSAPP_PHONE_NUMBER_ID", "WHATSAPP_APP_SECRET", "GROQ_API_KEY"] if w.PROVIDER == "meta" else ["D360_API_KEY"]
    missing = [k for k in needed if not os.getenv(k)]
    if missing or not program:
        print(f"Il manque dans .env : {', '.join(missing)}" if missing else "cloudflared est introuvable.")
        return 1
    if alive(f"http://127.0.0.1:{PORT}"):
        print(f"Le port {PORT} est déjà utilisé : fermez l'autre lancement.")
        return 1
    server = uvicorn.Server(uvicorn.Config(w.app, host="127.0.0.1", port=PORT, access_log=False, log_level="warning"))
    threading.Thread(target=server.run, daemon=True).start()
    if not wait_until(lambda: alive(f"http://127.0.0.1:{PORT}"), 40):
        print("Le serveur local ne démarre pas.")
        return 1

    tunnel = subprocess.Popen([program, "tunnel", "--no-autoupdate", "--url", f"http://127.0.0.1:{PORT}"],
                              stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    state = {"url": None, "ready": False}

    def read():
        for line in tunnel.stderr:
            m = re.search(r"https://[a-z0-9-]+\.trycloudflare\.com", line)
            if m and "api." not in m[0]:
                state["url"] = m[0]
            state["ready"] |= "Registered tunnel connection" in line
    threading.Thread(target=read, daemon=True).start()
    try:
        if not wait_until(lambda: state["url"] and state["ready"], 45):
            print("Le tunnel ne s'ouvre pas. Vérifiez la connexion, puis relancez.")
            return 1
        time.sleep(5)  # let the new name reach the DNS before the first lookup
        if not wait_until(lambda: alive(state["url"]), 60):
            print("L'adresse publique ne répond pas. Relancez.")
            return 1
        if why := register(w, f"{state['url']}/whatsapp/{w.HOOK}"):
            print(f"Adresse refusée. {why}")
            return 1
        print(f"PRÊT ({w.PROVIDER}). Écrivez au bot depuis un téléphone autorisé. Ctrl+C pour arrêter.", flush=True)
        while tunnel.poll() is None and not server.should_exit:
            time.sleep(1)
        print("Arrêté : relancez la commande pour continuer.")
        return 1
    except KeyboardInterrupt:
        return 0
    except httpx.HTTPError as e:
        print(f"{w.PROVIDER} ne répond pas ({type(e).__name__}). Relancez.")
        return 1
    finally:
        tunnel.terminate()
        server.should_exit = True


if __name__ == "__main__":
    sys.exit(main())
