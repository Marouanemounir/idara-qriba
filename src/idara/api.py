"""Shared API: cost engine for the dashboard, dialogue for the chat channels."""
import base64
import binascii
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import voice
from .analysis import Analysis
from .bot import Bot
from .data import ROOT, Store
from .llm import providers
from .service import NotFound, cost_for
from .understand import Matcher

load_dotenv(ROOT / ".env")
store = Store()
bot = Bot(store)
matcher = Matcher(store)
analysis = Analysis(store)


@asynccontextmanager
async def lifespan(_):
    """Load the tables once, so that the first user does not wait."""
    store.distances, store.offices, store.sheets, matcher.zone_keys, bot.m.zone_keys, bot.m.keywords, analysis.shapes
    yield


app = FastAPI(title="Idara Qriba", lifespan=lifespan, description="Coût d'accès aux démarches administratives")
app.add_middleware(GZipMiddleware, minimum_size=2000)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET", "POST"], allow_headers=["Content-Type"])
app.mount("/static", StaticFiles(directory=Path(ROOT) / "web"), name="static")
WHY = {
    "commune_inconnue": "Je ne sais pas : commune inconnue.",
    "commune_ambigue": "Plusieurs communes portent ce nom : précisez le code.",
    "demarche_inconnue": "Je ne sais pas : aucune fiche vérifiée pour cette démarche.",
    "region_inconnue": "Région inconnue ou non couverte.",
    "hors_zone": "Je ne sais pas : commune hors des régions couvertes.",
}


class Message(BaseModel):
    message: str = Field(max_length=500)
    contexte: dict | None = None


@app.exception_handler(NotFound)
def not_found(_, e: NotFound):
    return JSONResponse(status_code=404, content={"reponse": "je_ne_sais_pas", "raison": e.reason, "message": WHY[e.reason], **e.info})


def resolve(commune: str) -> str:
    """Accept an HCP code or an exact name. No fuzzy guess here."""
    if commune in store.places:
        return commune
    codes, exact, _ = matcher.communes(commune)
    if not codes or not exact:
        raise NotFound("commune_inconnue")
    if len(codes) > 1:
        raise NotFound("commune_ambigue", choix=[{k: store.places[c][k] for k in ("code", "nom_affiche", "province")} for c in codes])
    return codes[0]


@app.get("/cout")
def cout(commune: str = Query(max_length=80), demarche: str = Query(max_length=40), nb_deplacements: float | None = Query(None, ge=0, le=20),
         tarif_km: float | None = Query(None, ge=0, le=50), valeur_heure: float | None = Query(None, ge=0, le=1000),
         transport: Literal["partage", "individuel"] | None = None):
    return cost_for(store, resolve(commune), demarche, nb_deplacements, tarif_km, valeur_heure, transport=transport)


@app.get("/fiche/{commune}")
def fiche(commune: str, toutes: bool = Query(False, description="Toutes les fiches complètes, pas seulement les plus demandées")):
    code = resolve(commune)
    c = store.places[code]
    return {"commune": c, "sources": {"population": "RGPH 2024 (HCP)", "taux_pauvrete_2024": "HCP 2024"},
            "demarches": [cost_for(store, code, s) for s in (store.sheets if toutes else store.main_sheets)] if c["couverte"] else [], "couverte": c["couverte"], "guichets_verifies": c["en_zone"]}


def settings(tarif_km: float | None = Query(None, ge=0, le=50), valeur_heure: float | None = Query(None, ge=0, le=1000),
             transport: Literal["partage", "individuel"] | None = None) -> dict:
    """Adjustable assumptions, shared by the three dashboard routes."""
    return {"km_rate": tarif_km, "hour_value": valeur_heure, "transport": transport}


@app.get("/carte")
def carte(demarche: str = Query(max_length=40), zone: Literal["regions", "national", "toutes"] = "regions", s: dict = Depends(settings)):
    """GeoJSON : une forme par commune (regions) ou par province (national, vue grossière). `toutes` : les 1 503 communes, sans formes."""
    return analysis.map(demarche, zone, **s)


@app.get("/classement")
def classement(par: Literal["commune", "demarche"] = "commune", demarche: str | None = Query(None, max_length=40), region: str | None = Query(None, max_length=2),
               critere: Literal["cout", "minutes"] = "cout", limite: int = Query(20, ge=1, le=400), toutes: bool = False, s: dict = Depends(settings)):
    """Communes les plus pénalisées pour une démarche, ou démarches les plus coûteuses d'accès."""
    if par == "demarche":
        return analysis.rank_procedures(region, toutes, **s)
    return analysis.rank_communes(demarche, region, critere, limite, **s)


@app.get("/simuler")
def simuler(demarche: str = Query(max_length=40), scenario: Literal["en_ligne", "un_deplacement", "guichet_local"] = "en_ligne", region: str | None = Query(None, max_length=2),
            communes: str | None = Query(None, max_length=4000, description="Codes HCP séparés par des virgules"),
            demandes_pour_1000_hab: float | None = Query(None, ge=0, le=1000), s: dict = Depends(settings)):
    """Coût moyen par demande avant et après une mesure."""
    codes = [resolve(c.strip()) for c in communes.split(",") if c.strip()] if communes else None
    return analysis.simulate(demarche, scenario, region, codes, demandes_pour_1000_hab, **s)


@app.get("/communes")
def communes():
    return [{k: c[k] for k in ("code", "nom_affiche", "nom_ar", "province", "region")} for c in store.communes.values() if c["en_zone"]]


@app.get("/demarches")
def demarches(toutes: bool = False):
    return [{"id": s["id"], "nom": s["nom"], "pieces_disponibles": bool(s.get("pieces")), "source": s["source"]} for s in (store.sheets if toutes else store.main_sheets).values()]


@app.get("/sources")
def sources():
    return {
        "regions": store.regions, "hypotheses": store.hypotheses,
        "fiches": {s["id"]: {"source": s["source"], "competence": s["competence"]} for s in store.sheets.values()},
        "donnees": {"guichets": "Géoportail des services publics 2022 (data.gov.ma), complété par le décret 2.23.665 (9 tribunaux) et OpenStreetMap (14 guichets)", "population_pauvrete": "HCP, RGPH 2024", "trajets": "OSRM sur OpenStreetMap (© contributeurs OpenStreetMap, ODbL)"},
        "etiquettes": ["officiel", "calculé", "hypothèse", "indisponible"],
    }


@app.get("/liens")
def liens():
    """Address of the dashboard, for the links of the chat page. Nothing is shown when it is not set."""
    url = os.environ.get("DASHBOARD_URL", "").strip().rstrip("/")
    return {"tableau_de_bord": url if url.startswith(("http://", "https://")) else None}


@app.get("/sante")
def sante():
    return {"ok": True, "communes": sum(c["en_zone"] for c in store.communes.values()), "fiches": len(store.sheets), "modeles": [p["model"] for p in providers()]}


@app.post("/chat")
def chat(m: Message):
    """Stateless: nothing is stored or logged."""
    return bot.reply(m.message, m.contexte)


class Vocal(BaseModel):
    audio: str = Field(max_length=voice.MAX_AUDIO * 4 // 3 + 4, description="Base64")
    type: str = Field("audio/webm", max_length=80, pattern=r"^audio/[\w.+-]+")
    langue: Literal["ar", "fr"] = "ar"
    contexte: dict | None = None


@app.post("/vocal")
def vocal(v: Vocal):
    """Voice question. The audio is sent to Groq for transcription, never stored here."""
    try:
        text = voice.transcribe(base64.b64decode(v.audio, validate=True), v.type, v.langue)
    except binascii.Error:
        raise HTTPException(400, "Audio illisible")
    except voice.VoiceError:
        raise HTTPException(503, "Écoute indisponible")
    if text is None:
        t = voice.UNHEARD[v.langue]
        return {"type": "je_ne_sais_pas", "texte": t, "langue": v.langue, "contexte": v.contexte, "options": [], "resultat": None, "entendu": None, "oral": t}
    r = bot.reply(text, v.contexte)
    return {**r, "entendu": text, "oral": voice.spoken(r)}


class Lecture(BaseModel):
    texte: str = Field(min_length=1, max_length=voice.MAX_SPOKEN)
    langue: Literal["ar", "fr"] = "ar"


@app.post("/voix")
def voix(m: Lecture):
    """Read a short answer aloud (MP3)."""
    try:
        return Response(voice.speak(m.texte, m.langue), media_type="audio/mpeg", headers={"Cache-Control": "no-store"})
    except voice.VoiceError:
        raise HTTPException(503, "Voix indisponible")


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(Path(ROOT) / "web/index.html")
