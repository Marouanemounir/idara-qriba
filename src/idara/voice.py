"""Voice for the web chat: speech to text (Whisper on Groq) and spoken summary (Moroccan voices of edge-tts).

Audio stays in RAM and is never logged. edge-tts is a free, unofficial client of Microsoft voices: demo only.
"""
import asyncio
import base64
import hashlib
import os
import re
from concurrent.futures import ThreadPoolExecutor

import edge_tts
import httpx

from .data import ROOT
from .understand import norm

MAX_AUDIO = 3_000_000  # about 60 s in the browser format
MAX_SPOKEN = 700
REFERENCE = ROOT / "data/voix_reference/reference.wav"  # voice of a consenting person, never in git
MISTRAL = "https://api.mistral.ai/v1/audio"
MISTRAL_EAR = os.getenv("MISTRAL_EAR_MODEL") or "voxtral-small-transcribe-3-1"
MISTRAL_VOICE = os.getenv("MISTRAL_VOICE_MODEL") or "voxtral-mini-tts-3-1"
RECORDED = ROOT / "data/processed/voix"  # sentences prepared by pipeline/build_voice.py
VOICES = {"ar": os.getenv("VOIX_DARIJA") or "ar-MA-MounaNeural", "fr": "fr-FR-DeniseNeural"}
RATE = {"ar": "+10%", "fr": "+8%"}
# Helps Whisper with names it misspells. Communes chosen among the most populated and the demo ones (limit: 224 tokens).
HINT = {
    "ar": "بغيت الباسبور، لاكارط ناسيونال، السجل العدلي، عقد الازدياد، شهادة الملكية، الضمان الاجتماعي. "
          "فورزازات، الريصاني، إملشيل، زاكورة، تنغير، الرشيدية، ميدلت، صفرو، تازة، تاونات، أكدز، تازارين.",
    "fr": "Passeport, carte nationale, casier judiciaire, acte de naissance, certificat de propriété, CNSS. "
          "Ouarzazate, Rissani, Imilchil, Zagora, Tinghir, Errachidia, Midelt, Sefrou, Taza, Taounate, Agdz, Tazarine.",
}
# Names given to Mistral, same choice as the hint of Whisper
NAMES = ["إملشيل", "ورزازات", "الريصاني", "زاكورة", "تنغير", "الرشيدية", "ميدلت", "صفرو", "تازة", "تاونات", "أكدز", "تازارين",
         "لاكارط ناسيونال", "الباسبور", "السجل العدلي", "عقد الازدياد", "شهادة الملكية", "الضمان الاجتماعي"]
# Subtitles credits that Whisper writes when nobody speaks
INVENTED = ("نانسي قنقر", "اشتركوا في القناه", "شكرا للمشاهده", "شكرا على المشاهده", "sous titrage", "sous titres", "amara org", "merci d avoir regarde")
NUMBERS = {"واحد": "1", "الاول": "1", "الاولي": "1", "جوج": "2", "الثاني": "2", "التاني": "2", "الثانيه": "2", "تلاته": "3", "ثلاثه": "3", "ربعه": "4",
           "خمسه": "5", "سته": "6", "un": "1", "deux": "2", "trois": "3", "quatre": "4", "cinq": "5", "six": "6"}
UNHEARD = {"fr": "Je n'ai pas bien entendu. Réessayez plus près du micro, ou écrivez votre demande.",
           "ar": "ما سمعتكش مزيان. عاود هضر حدا الميكرو، ولا كتب ليا الطلب ديالك."}


class VoiceError(Exception):
    """The external service failed."""


def heard(data: dict, lang: str) -> str | None:
    """Keep the transcript only when Whisper really heard speech: on silence it invents text or repeats the hint."""
    text, parts = (data.get("text") or "").strip(), data.get("segments") or []
    if not norm(text) or not parts:
        return None
    if min(p.get("no_speech_prob", 0) for p in parts) > 0.6 or max(p.get("avg_logprob", 0) for p in parts) < -1.0:
        return None
    if any(norm(x) in norm(text) for x in INVENTED):
        return None
    if len(norm(text)) > 25 and norm(text) in norm(HINT[lang]):
        return None
    return NUMBERS.get(norm(text), text)


def whisper(audio: bytes, mime: str, lang: str | None) -> dict:
    kind = re.sub(r"[^a-z0-9]", "", mime.split(";")[0].split("/")[-1].lower()) or "webm"
    try:
        r = httpx.post("https://api.groq.com/openai/v1/audio/transcriptions", timeout=20,
                       headers={"Authorization": f"Bearer {os.getenv('GROQ_API_KEY', '')}"},
                       files={"file": (f"audio.{kind}", audio, mime.split(";")[0])},
                       data={"model": "whisper-large-v3", "temperature": "0", "response_format": "verbose_json",
                             "prompt": HINT[lang or "ar"]} | ({"language": lang} if lang else {}))
        r.raise_for_status()
        return r.json()
    except (httpx.HTTPError, ValueError) as e:
        raise VoiceError(type(e).__name__) from None


def voxtral(audio: bytes, mime: str) -> str | None:
    """Darija as it is spoken (Whisper tends to turn it into standard Arabic). Empty when nobody spoke, None when not set up or failing."""
    key = os.getenv("MISTRAL_API_KEY")
    if not key:
        return None
    kind = re.sub(r"[^a-z0-9]", "", mime.split(";")[0].split("/")[-1].lower()) or "webm"
    try:
        r = httpx.post(f"{MISTRAL}/transcriptions", headers={"Authorization": f"Bearer {key}"}, timeout=8,
                       data={"model": MISTRAL_EAR, "context_bias": NAMES}, files={"file": (f"audio.{kind}", audio, mime.split(";")[0])})
        r.raise_for_status()
        return (r.json().get("text") or "").strip()
    except (httpx.HTTPError, ValueError) as e:
        print(f"[voix] écoute Mistral indisponible : {type(e).__name__}", flush=True)
        return None


def silent(data: dict) -> bool:
    """Whisper found no speech. Voxtral alone may invent a sentence there."""
    parts = data.get("segments") or []
    text = norm(data.get("text") or "")
    return not text or not parts or min(p.get("no_speech_prob", 0) for p in parts) > 0.6 or any(norm(x) in text for x in INVENTED)


def transcribe(audio: bytes, mime: str, lang: str | None) -> str | None:
    """Text, or None when nobody spoke or nothing was understood. Voxtral writes, Whisper checks that somebody spoke and replaces it."""
    if not os.getenv("MISTRAL_API_KEY"):
        return by_whisper(audio, mime, lang)
    with ThreadPoolExecutor(2) as pool:
        text, check = pool.submit(voxtral, audio, mime), pool.submit(whisper, audio, mime, lang)
        text = text.result()
        if text == "":
            return None
        try:
            data = check.result()
            if silent(data):
                return None
            if lang == "fr" or str(data.get("language", "")).lower() in ("french", "fr"):
                return by_whisper(audio, mime, "fr")  # Voxtral would write our commune names in Arabic
        except VoiceError:
            if text:
                return NUMBERS.get(norm(text), text)
            raise
    return NUMBERS.get(norm(text), text) if text else by_whisper(audio, mime, lang)


def by_whisper(audio: bytes, mime: str, lang: str | None) -> str | None:
    """Without a language, Whisper detects it: Arabic unless it hears French."""
    data = whisper(audio, mime, lang)
    if not lang:
        found = str(data.get("language", "")).lower()
        lang = "fr" if found in ("french", "fr") else "ar"
        if found not in ("arabic", "ar"):  # wrong hint or wrong language: listen again
            data = whisper(audio, mime, lang)
    return heard(data, lang)


ONES = ["", "واحد", "جوج", "تلاتة", "ربعة", "خمسة", "ستة", "سبعة", "تمنية", "تسعود", "عشرة", "حضاش", "طناش", "تلطاش", "ربعطاش",
        "خمسطاش", "سطاش", "سبعطاش", "تمنطاش", "تسعطاش"]
TENS = ["", "", "عشرين", "تلاتين", "ربعين", "خمسين", "ستين", "سبعين", "تمانين", "تسعين"]
HUNDREDS = ["", "مية", "ميتين", "تلتمية", "ربعمية", "خمسمية", "ستمية", "سبعمية", "تمنمية", "تسعمية"]
THOUSANDS = {1: "ألف", 2: "ألفين", 3: "تلتالاف", 4: "ربعالاف", 5: "خمسالاف", 6: "ستالاف", 7: "سبعالاف", 8: "تمنالاف", 9: "تسعالاف"}
# How people say it, instead of the official name kept in the written answer
SAY = {"cnie": "لاكارط ناسيونال", "casier_judiciaire": "السجل العدلي", "passeport": "الباسبور", "cnss": "التسجيل فالضمان الاجتماعي",
       "acte_naissance": "نسخة من رسم الولادة", "acte_deces": "نسخة من رسم الوفاة"}  # wording of the prepared recordings
OFFICES = {"وكالة CNSS": "وكالة الضمان الاجتماعي", "الجماعة، مكتب الحالة المدنية": "الجماعة، عند مكتب الحالة المدنية"}


def darija(n: int) -> str:
    """Number in Moroccan words: the voice reads digits in standard Arabic. Digits above 9999."""
    if not 0 < n < 10000:
        return str(n)
    parts = [THOUSANDS.get(n // 1000, ""), HUNDREDS[n % 1000 // 100]]
    r = n % 100
    if r < 20:
        parts.append(ONES[r])
    else:
        parts += [{1: "واحد", 2: "اتنين"}.get(r % 10, ONES[r % 10]), TENS[r // 10]]
    return " و".join(x for x in parts if x)


def spoken_duration(minutes: float, lang: str) -> str:
    h, m = divmod(int(round(minutes)), 60)
    if lang == "fr":
        if not h and not m:
            return "moins d'une minute"
        return " ".join(x for x in (f"{h} heure{'s' if h > 1 else ''}" if h else "", f"{m} minute{'s' if m > 1 else ''}" if m or not h else "") if x)
    hours = {0: "", 1: "ساعة", 2: "ساعتين"}.get(h, f"{darija(h)} ديال السوايع")
    # "10 minutes" takes a plural from 2 to 10
    mins = "" if not m else "دقيقة" if m == 1 else f"{darija(m)} ديال الدقايق" if m <= 10 else f"{darija(m)} دقيقة"
    return " و".join(x for x in (hours, mins) if x) or "أقل من دقيقة"


def to(place: str) -> str:
    """'to the ...' in Arabic: ل + ال is written لل."""
    return "لل" + place[2:] if place.startswith("ال") else "ل" + place


def spoken(reply: dict) -> str:
    """Short text to read aloud. Same numbers as the written answer, which holds the details."""
    lang, r = reply["langue"], reply.get("resultat")
    if reply.get("oral"):
        return clean(reply["oral"])
    if not r:
        first = reply["texte"].split("\n")[0]
        if not reply["options"]:
            first = re.sub(r"\s*\([^)]*\)", "", first)
            name = SAY.get((reply["contexte"] or {}).get("demarche"))
            if lang == "ar" and name and ": " in first:
                first = f"{name}: {first.split(': ', 1)[1]}"
        if len(reply["options"]) > 1 and reply["options"][0] not in ("Oui", "نعم"):
            first += " " + ". ".join(f"{i}: {o}" for i, o in enumerate(reply["options"], 1))
        return clean(first)
    return clean(" ".join(spoken_fr(r) if lang == "fr" else spoken_ar(r)))


def aloud(name: str) -> str:
    """"Zouagha (Fès)" is read "Zouagha, Fès"."""
    return name.replace(" (", "، " if re.search(r"[\u0600-\u06ff]", name) else ", ").replace(")", "")


def far(r: dict, text: str) -> str:
    """Name the means of transport only when the person has to leave the commune."""
    loc = r["guichet"]["localise"]
    return text if loc and not loc["meme_ville"] else ""


def spoken_fr(r: dict) -> list[str]:
    by = far(r, ", en grand taxi partagé ou en car")
    loc, cost = r["guichet"]["localise"], r["cout"]["total"]["valeur"]
    name = re.sub(r"\s*\([^)]*\)", "", r["demarche"]["fr"])
    S = [f"{name}, {aloud(r['commune']['nom_affiche'])}."]
    if r["en_ligne"]:
        S.append("Vous pouvez éviter le déplacement, les détails sont écrits.")
    if not loc:
        S.append("Je ne sais pas où se trouve le guichet exactement.")
    else:
        S.append(f"{'Sinon, le guichet' if r['en_ligne'] else 'Le guichet'} : {aloud(loc['nom'])}.")
        S.append("C'est dans votre commune." if loc["dans_la_commune"] else f"Comptez {spoken_duration(r['trajet']['minutes_aller']['valeur'], 'fr')} de route à l'aller.")
        if loc["a_confirmer"] or r["guichet"]["etiquette"] != "officiel":
            S.append("Vérifiez l'adresse avant de partir.")
    S.append("Le coût total n'est pas disponible." if cost is None else "C'est gratuit." if round(cost) == 0 else f"Le coût estimé est de {round(cost)} dirhams{by}.")
    S.append("Les pièces à apporter sont écrites ici." if r["pieces"]["fr"] else "Je n'ai pas trouvé de liste officielle des pièces.")
    return S


def spoken_ar(r: dict) -> list[str]:
    by = far(r, " بالطاكسي الكبير ولا الكار")
    loc, cost = r["guichet"]["localise"], r["cout"]["total"]["valeur"]
    name = SAY.get(r["demarche"]["id"]) or r["demarche"].get("court_ar") or re.sub(r"\s*\([^)]*\)", "", r["demarche"]["ar"])
    S = [f"{name} ف{aloud(r['commune']['nom_ar'] or r['commune']['nom_affiche'])}."]
    if r["en_ligne"]:
        S.append("تقدر ديرها بلا ما تتنقل.")
    if not loc:
        S.append("سمح ليا، ما عرفتش فين كاينة الإدارة بالضبط.")
    else:
        place = f"{to(OFFICES.get(loc['nom_type_ar'], loc['nom_type_ar']))} ديال {aloud(loc['commune_ar'])}"
        S.append(f"{'وإلا بغيتي تمشي، سير' if r['en_ligne'] else 'خاصك تمشي'} {place}.")
        S.append("راها فالجماعة ديالك." if loc["dans_la_commune"] else
                 f"الطريق فيها {spoken_duration(r['trajet']['minutes_aller']['valeur'], 'ar')} فالذهاب.")
        if loc["a_confirmer"] or r["guichet"]["etiquette"] != "officiel":
            S.append("تأكد من العنوان قبل.")
    if r["frais"]["valeur"] is None:
        S.append("الواجبات كتبدل على حساب الحالة.")
    S.append("الثمن الكامل ما عرفتوش بالضبط." if cost is None and r["frais"]["valeur"] is None else "الثمن ما عرفتوش بالضبط." if cost is None else "هادشي فابور." if round(cost) == 0 else f"غادي يتقام عليك تقريبا {darija(round(cost))} {'ديال الدراهم' if 3 <= round(cost) <= 10 else 'درهم'}{by}.")
    S.append("والوثائق كتبتهم ليك هنا." if r["pieces"]["ar"] else "ما لقيتش لائحة رسمية ديال الوثائق.")
    return S


def clean(text: str) -> str:
    text = re.sub(r"https?://\S+|[*\u2066-\u2069«»]", " ", text)
    return re.sub(r"\s+", " ", text).strip()[:MAX_SPOKEN]


def pieces(text: str, size: int = 90) -> list[str]:
    """Groups of whole sentences, read in parallel: the voice service answers at about reading speed."""
    out = [""]
    for part in re.split(r"(?<=[.؟?!])\s+", text):
        if out[-1] and len(out[-1]) + len(part) > size:
            out.append("")
        out[-1] = f"{out[-1]} {part}".strip()
    return [x for x in out if x]


def sentences(text: str) -> list[str]:
    return [x for x in re.split(r"(?<=[.؟?!])\s+", text.strip()) if x]


def record_path(sentence: str):
    return RECORDED / f"{hashlib.sha256(sentence.encode()).hexdigest()[:20]}.mp3"


def recorded(text: str) -> bytes | None:
    """The prepared Darija voice, only when every sentence exists: two voices in one answer would sound wrong."""
    try:
        return b"".join(record_path(x).read_bytes() for x in sentences(text)) or None
    except OSError:
        return None


def ready_path(text: str):
    """Demo answer prepared by pipeline/try_mistral.py --demo. A new recording or model makes a new name."""
    mark = hashlib.sha256(REFERENCE.read_bytes() + MISTRAL_VOICE.encode() + text.encode()).hexdigest()[:24]
    return REFERENCE.parent / "pret" / f"{mark}.mp3"


def cloned(text: str) -> bytes | None:
    """Voice of the reference recording, by Mistral. None when it is not set up or fails: another voice takes over.

    Live answers are never written to disk: they would tell what people asked.
    """
    key = os.getenv("MISTRAL_API_KEY")
    if not key or not REFERENCE.exists():
        return None
    try:
        if (ready := ready_path(text)).exists():
            return ready.read_bytes()
        r = httpx.post(f"{MISTRAL}/speech", headers={"Authorization": f"Bearer {key}"}, timeout=12,
                       json={"model": MISTRAL_VOICE, "input": text, "language": "ar", "response_format": "mp3", "watermarking": True,
                             "ref_audio": base64.b64encode(REFERENCE.read_bytes()).decode()})
        if r.status_code != 200:
            print(f"[voix] Mistral refuse : code {r.status_code}", flush=True)
            return None
        return base64.b64decode(r.json()["audio_data"]) or None
    except (httpx.HTTPError, OSError, KeyError, ValueError) as e:
        print(f"[voix] Mistral indisponible : {type(e).__name__}", flush=True)
        return None


def speak(text: str, lang: str) -> bytes:
    """MP3 of the text. Darija: cloned voice, then prepared sentences, then the online voice."""
    if lang == "ar" and (mp3 := cloned(text)):
        return mp3
    if lang == "ar" and (ready := recorded(text)):
        return ready

    async def one(part):
        out = bytearray()
        async for x in edge_tts.Communicate(part, VOICES[lang], rate=RATE[lang]).stream():
            if x["type"] == "audio":
                out += x["data"]
        if not out:
            raise ValueError("empty")
        return bytes(out)

    async def run():
        return b"".join(await asyncio.gather(*(one(x) for x in pieces(text))))  # MP3 frames can be joined
    try:
        return asyncio.run(asyncio.wait_for(run(), 15))
    except Exception as e:  # network, protocol change, timeout: the written answer is enough
        raise VoiceError(type(e).__name__) from None
