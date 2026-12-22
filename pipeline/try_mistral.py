"""Try the cloned voice of Mistral: convert the recording, write samples to listen to, compare listening with Whisper.

    --demo   prepare the answers to config/questions_demo.txt, which then play at once (about 0.25 $)

Put one recording (any audio format, 10 to 30 s, person who agreed) in data/voix_reference/. Costs less than 0.02 $ a run.
"""
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from idara import voice  # noqa: E402
from idara.bot import Bot  # noqa: E402
from idara.data import ROOT, Store  # noqa: E402

load_dotenv(ROOT / ".env")
FOLDER = voice.REFERENCE.parent
KINDS = {".wav", ".mp3", ".m4a", ".ogg", ".opus", ".oga", ".aac", ".flac", ".webm", ".mp4", ".3gp", ".amr"}
QUESTIONS = ("بغيت السجل العدلي فإملشيل", "بغيت لاكارط ناسيونال فورزازات", "بغيت الباسبور فالريصاني")


def prepare() -> str | None:
    """Mono WAV, blanks trimmed, 29 s at most (Mistral accepts 30). Returns a problem, or None."""
    found = [p for p in FOLDER.glob("*") if p.suffix.lower() in KINDS and p != voice.REFERENCE and not p.name.startswith("essai_")]
    if found:
        source = max(found, key=lambda p: p.stat().st_mtime)
        trim = "silenceremove=start_periods=1:start_threshold=-45dB"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(source), "-vn", "-af", f"{trim},highpass=f=70,loudnorm=I=-18:TP=-2", "-t", "29",
                        "-ac", "1", "-ar", "24000", str(voice.REFERENCE)], check=True, timeout=60)
        print(f"Enregistrement utilisé : {source.name}")
    if not voice.REFERENCE.exists():
        return f"Mettez l'enregistrement dans {FOLDER}"
    seconds = (voice.REFERENCE.stat().st_size - 44) / 48000
    print(f"Durée : {seconds:.0f} s")
    return "Enregistrement trop court : il faut au moins 8 s." if seconds < 8 else None


def listen_mistral(mp3: bytes, key: str) -> str:
    r = httpx.post(f"{voice.MISTRAL}/transcriptions", headers={"Authorization": f"Bearer {key}"}, timeout=30,
                   data={"model": "voxtral-small-transcribe-3-1", "language": "ar"}, files={"file": ("a.mp3", mp3, "audio/mpeg")})
    return r.json().get("text", "") if r.status_code == 200 else f"refus, code {r.status_code}"


def demo(bot) -> int:
    lines = (ROOT / "config/questions_demo.txt").read_text(encoding="utf-8").splitlines()
    replies = [bot.reply(q) for q in lines if q.strip() and not q.startswith("#")]
    texts = dict.fromkeys([voice.UNHEARD["ar"]] + [voice.spoken(r) for r in replies if r["langue"] == "ar"])
    todo = [t for t in texts if not voice.ready_path(t).exists()]
    print(f"{len(texts)} réponses, {len(todo)} à préparer, {sum(map(len, todo))} caractères", flush=True)

    def one(text):
        for _ in range(3):
            if mp3 := voice.cloned(text):
                path = voice.ready_path(text)
                path.parent.mkdir(exist_ok=True)
                path.write_bytes(mp3)
                return True
            time.sleep(3)
        return False
    with ThreadPoolExecutor(2) as pool:  # more in parallel and Mistral times out
        done = sum(pool.map(one, todo))
    print(f"Prêtes : {done}, manquantes : {len(todo) - done}. Relancez pour compléter.")
    return 0


def main() -> int:
    import os
    key = os.getenv("MISTRAL_API_KEY")
    if not key:
        print("Il manque MISTRAL_API_KEY dans .env.")
        return 1
    if problem := prepare():
        print(problem)
        return 1
    bot = Bot(Store(), llm=lambda *_: None)

    def one(item):
        n, q = item
        text, start = voice.spoken(bot.reply(q)), time.time()
        mp3 = voice.cloned(text)
        took = time.time() - start
        if not mp3:
            return n, None
        (FOLDER / f"essai_{n}.mp3").write_bytes(mp3)
        return n, (took, text, voice.transcribe(mp3, "audio/mpeg", "ar"), listen_mistral(mp3, key))
    if "--demo" in sys.argv:
        return demo(bot)
    with ThreadPoolExecutor(3) as pool:
        for n, r in pool.map(one, enumerate(QUESTIONS, 1)):
            print(f"\nessai_{n}.mp3 : " + ("échec" if r is None else f"{r[0]:.1f} s\n  texte   : {r[1]}\n  Whisper : {r[2]}\n  Voxtral : {r[3]}"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
