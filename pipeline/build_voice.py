"""Prepare the Darija voice (XTTS) sentence by sentence, for the questions of the demo.

    --colab              write colab/voix_darija.ipynb, to run on a free Google Colab GPU
    --import voix.zip    read the takes made by that notebook, keep the best ones
    (no option)          use the hosted demo; its free quota stops after a few sentences a day

Each take is read back by Whisper: a take that is not understood is rejected, and the bot keeps its online voice for that answer.
Only public sentences of the bot are sent, never a message of a user. Resumable: existing sentences are skipped.
Needs GROQ_API_KEY and ffmpeg, and HF_TOKEN (free account, token without any permission) for the hosted demo.
Model: medmac01/darija_xtt_2.0, no licence stated by its author: demo only, ask before any other use.
"""
import difflib
import json
import os
import re
import subprocess
import sys
import time
import zipfile
from pathlib import Path

import httpx
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from idara import voice  # noqa: E402
from idara.bot import Bot  # noqa: E402
from idara.data import ROOT, Store  # noqa: E402
from idara.understand import norm  # noqa: E402

load_dotenv(ROOT / ".env")
SPACE = "https://medmac01-darija-arabic-tts.hf.space/gradio_api"
QUESTIONS = ROOT / "config/questions_demo.txt"
TAKES = (0.65, 0.45, 0.75)  # temperatures
GOOD, ENOUGH = 0.9, 0.8


class Quota(Exception):
    pass


def wanted() -> list[str]:
    """Sentences of the demo answers, in order, without duplicates."""
    bot, out = Bot(Store(), llm=lambda *_: None), voice.sentences(voice.UNHEARD["ar"])
    for q in QUESTIONS.read_text(encoding="utf-8").splitlines():
        if q.strip() and not q.startswith("#"):
            r = bot.reply(q)
            if r["langue"] == "ar":
                out += voice.sentences(voice.spoken(r))
    return list(dict.fromkeys(out))


def generate(c: httpx.Client, defaults: list, text: str, temperature: float) -> bytes:
    data = [text, defaults[1], temperature]
    job = c.post(f"{SPACE}/call/infer_EGTTS", json={"data": data})
    job.raise_for_status()
    event = ""
    with c.stream("GET", f"{SPACE}/call/infer_EGTTS/{job.json()['event_id']}", timeout=60) as s:
        for line in s.iter_lines():
            if line.startswith("event:"):
                event = line[6:].strip()
            elif line.startswith("data:") and event == "complete":
                path = json.loads(line[5:])[0]["path"]
                r = c.get(f"{SPACE}/file={path}")
                r.raise_for_status()
                return r.content
            elif line.startswith("data:") and event == "error":
                raise Quota
    raise Quota


def score(wav: bytes, text: str) -> float:
    heard = voice.whisper(wav, "audio/wav", "ar").get("text", "")
    return difflib.SequenceMatcher(None, norm(text).replace(" ", ""), norm(heard).replace(" ", "")).ratio()


def to_mp3(wav: bytes) -> bytes:
    """Same format for all sentences so that they can be joined, with a short pause at the end."""
    trim = "silenceremove=start_periods=1:start_threshold=-45dB"
    inside = "silenceremove=stop_periods=-1:stop_duration=0.25:stop_threshold=-40dB"  # long blanks in the middle
    return subprocess.run(["ffmpeg", "-v", "error", "-i", "pipe:0", "-af", f"{trim},areverse,{trim},areverse,{inside},loudnorm=I=-16:TP=-1.5,apad=pad_dur=0.3",
                           "-ac", "1", "-ar", "24000", "-b:a", "64k", "-write_xing", "0", "-id3v2_version", "0", "-f", "mp3", "pipe:1"],
                          input=wav, capture_output=True, check=True, timeout=30).stdout


def save(text: str, wav: bytes):
    voice.RECORDED.mkdir(parents=True, exist_ok=True)
    voice.record_path(text).write_bytes(to_mp3(wav))


NOTEBOOK = [
    ("markdown", "# Voix darija Idara Qriba\nMenu **Exécution > Modifier le type d'exécution > T4 GPU**, puis **Exécution > Tout exécuter**. "
                 "À la fin, `voix.zip` se télécharge. Ne collez aucune clé ici."),
    ("code", """import torch
assert torch.cuda.is_available(), "Choisissez d'abord Execution > Modifier le type d'execution > T4 GPU"
print(torch.cuda.get_device_name(0), torch.__version__)
!pip -q install "coqui-tts>=0.29,<0.30" soundfile
!pip -q install torchcodec
from huggingface_hub import hf_hub_download
for f in ("config.json", "vocab.json", "speaker_ref.wav", "model_2.1.pth"):
    hf_hub_download("medmac01/darija_xtt_2.0", f, local_dir="m")
print("fichiers prets")"""),
    ("code", """import gc, os
from TTS.tts.configs.xtts_config import XttsConfig
from TTS.tts.models.xtts import Xtts
# Keep only the weights of the voice: the file also holds the training state and would fill the memory
if not os.path.exists("m/petit.pth"):
    ck = torch.load("m/model_2.1.pth", map_location="cpu", mmap=True, weights_only=True)
    ck = ck.get("model", ck)
    torch.save({"model": {k: v.clone() for k, v in ck.items() if "dvae" not in k and "torch_mel" not in k}}, "m/petit.pth")
    del ck; gc.collect()
config = XttsConfig(); config.load_json("m/config.json")
model = Xtts.init_from_config(config)
model.load_checkpoint(config, checkpoint_path="m/petit.pth", vocab_path="m/vocab.json", eval=True, use_deepspeed=False)
model.cuda()
latent, speaker = model.get_conditioning_latents(audio_path=["m/speaker_ref.wav"])
print("modele pret")"""),
    ("code", "PHRASES = __SENTENCES__\nprint(len(PHRASES), 'phrases')"),
    ("code", """import time, zipfile
import numpy as np, soundfile as sf
from IPython.display import Audio, display
os.makedirs("out", exist_ok=True)
start = time.time()
for i, (name, text) in enumerate(PHRASES.items(), 1):
    for n, temperature in enumerate((0.65, 0.45, 0.75)):
        path = f"out/{name}_{n}.wav"
        if os.path.exists(path): continue
        torch.manual_seed(n)
        wav = model.inference(text, "ar", latent, speaker, temperature=temperature)["wav"]
        sf.write(path, np.asarray(wav, dtype="float32"), 24000)
    if i == 1: display(Audio(path))
    if i % 10 == 0: print(i, "/", len(PHRASES), round(time.time() - start), "s")
with zipfile.ZipFile("voix.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(os.listdir("out")): z.write("out/" + f, f)
from google.colab import files
files.download("voix.zip")"""),
]


def write_notebook(todo: list[str]) -> Path:
    data = json.dumps({voice.record_path(x).stem: x for x in todo}, ensure_ascii=False, indent=1)
    cells = [{"cell_type": k, "metadata": {}, "source": t.replace("__SENTENCES__", data)} | ({"outputs": [], "execution_count": None} if k == "code" else {})
             for k, t in NOTEBOOK]
    out = ROOT / "colab/voix_darija.ipynb"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({"nbformat": 4, "nbformat_minor": 0, "cells": cells,
                               "metadata": {"accelerator": "GPU", "colab": {"gpuType": "T4"}, "kernelspec": {"name": "python3", "display_name": "Python 3"}}},
                              ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    return out


def patient_score(wav: bytes, text: str) -> float:
    """Whisper on the free plan accepts about 20 requests a minute."""
    for wait in (0, 20, 40):
        time.sleep(wait or 2.5)
        try:
            return score(wav, text)
        except voice.VoiceError:
            pass
    raise voice.VoiceError("listening")


def import_zip(path: str, todo: list[str]) -> int:
    kept, rejected = 0, []
    with zipfile.ZipFile(path) as z:
        takes: dict[str, list[str]] = {}
        for i in z.infolist():
            if (m := re.fullmatch(r"([0-9a-f]{20})_\d\.wav", i.filename)) and i.file_size < 5_000_000:
                takes.setdefault(m[1], []).append(i.filename)
        for text in todo:
            best = (0.0, b"")
            for name in sorted(takes.get(voice.record_path(text).stem, [])):
                wav = z.read(name)
                best = max(best, (patient_score(wav, text), wav), key=lambda x: x[0])
                if best[0] >= GOOD:
                    break
            if best[0] >= ENOUGH:
                save(text, best[1])
                kept += 1
            else:
                rejected.append(text)
            print(f"{best[0]:.2f} {'gardée' if best[0] >= ENOUGH else 'REJETÉE'} : {text}", flush=True)
    print(f"Terminé. Gardées : {kept}, rejetées ou absentes : {len(rejected)}")
    return 0


def main() -> int:
    token = os.getenv("HF_TOKEN")
    todo = [x for x in wanted() if not voice.record_path(x).exists()]
    print(f"{len(wanted())} phrases, {len(todo)} à préparer", flush=True)
    if not todo:
        return 0
    if "--colab" in sys.argv:
        print(write_notebook(todo))
        return 0
    if "--import" in sys.argv:
        return import_zip(sys.argv[sys.argv.index("--import") + 1], todo)
    if not token:
        print("Il manque HF_TOKEN dans .env.")
        return 1
    rejected = []
    with httpx.Client(timeout=30, headers={"x-hf-authorization": f"Bearer {token}"}) as c:
        info = c.get(f"{SPACE}/info").json()["named_endpoints"]["/infer_EGTTS"]["parameters"]
        defaults = [p.get("parameter_default") for p in info]
        for i, text in enumerate(todo, 1):
            best = (0.0, b"")
            try:
                for t in TAKES:
                    wav = generate(c, defaults, text, t)
                    best = max(best, (score(wav, text), wav), key=lambda x: x[0])
                    if best[0] >= GOOD:
                        break
            except Quota:
                if best[0] < ENOUGH:
                    print(f"Arrêt : le service refuse la demande (quota du jour probable). Reste {len(todo) - i + 1} phrases. Relancez plus tard.")
                    return 2
            except (httpx.HTTPError, voice.VoiceError) as e:
                print(f"Réseau : {type(e).__name__}. Relancez.")
                return 1
            if best[0] >= ENOUGH:
                save(text, best[1])
            else:
                rejected.append(text)
            print(f"{i}/{len(todo)} {best[0]:.2f} {'gardée' if best[0] >= ENOUGH else 'REJETÉE'} : {text}", flush=True)
            time.sleep(0.5)
    print(f"Terminé. Rejetées : {len(rejected)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
