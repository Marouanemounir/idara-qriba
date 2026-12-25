"""Search in the official list of procedures, for requests without a full sheet.

It never decides alone: it proposes titles, the user chooses. It knows the administration, the fee text and the official
page. Documents, delay, trip and total cost are unknown here, and the answer says so.
"""
import json
import math
import re
from collections import Counter
from functools import cached_property

from rapidfuzz import fuzz, process

from .data import load_yaml
from .understand import DARIJA_LATIN, FILLER, FRENCH, norm

PORTAL = "https://www.idarati.ma/idarati-procedures/procedures/procedure/"
SKIP = {norm(w) for w in FRENCH | DARIJA_LATIN | FILLER | set(
    "de du des d l au aux en sur sous par pas ne se sa son ses ce cet ces y a ai as est sont ete etre avoir j je tu il elle nous vous "
    "marocain marocaine maroc cas suite titre nouveau invest svr "
    "من الى الي على علي عن في او مع بعد قبل ذلك هذا هذه التي الذي حاله بشان بالنسبه اطار الحصول طلب المتعلق المتعلقه الخاص الخاصه لدى لدي كان ما لا "
    "ديالو ديالها دابا شي حاجه بغا بغات نتا نتي لي اللي كيف كيفاش دير ندخل خاصني عندي نقدر".split())}
# Usual French names, to search and to read. An administration missing here is shown in Arabic only
ADMIN_FR = {
    "الصندوق الوطني للضمان الاجتماعي": "Caisse nationale de sécurité sociale (CNSS)", "الصندوق الوطني لمنظمات الاحتياط الاجتماعي": "CNOPS",
    "الوكالة الوطنية للسلامة الطرقية": "Agence nationale de la sécurité routière (NARSA)", "مكتب الصرف": "Office des changes",
    "المكتب الوطني للسلامة الصحية للمنتجات الغذائية": "ONSSA", "الوكالة الوطنية للمحافظة العقارية والمسح العقاري والخرائطية": "Conservation foncière (ANCFCC)",
    "الصندوق المغربي للتقاعد": "Caisse marocaine des retraites (CMR)", "النظام الجماعي لمنح رواتب التقاعد": "RCAR", "وزارة العدل": "Ministère de la Justice",
    "وزارة الاقتصاد والمالية-المديرية العامة للضرائب": "Direction générale des impôts (DGI)", "وزارة الاقتصاد والمالية-الخزينة العامة للمملكة": "Trésorerie générale du Royaume",
    "وزارة الاقتصاد والمالية-إدارة الجمارك والضرائب غير المباشرة": "Administration des douanes", "المكتب المغربي للملكية الصناعية والتجارية": "OMPIC",
    "مكتب التكوين المهني وإنعاش الشغل": "OFPPT", "بريد المغرب": "Poste Maroc", "الجماعة": "Commune", "وزارة الداخلية-المديرية العامة للأمن الوطني": "Sûreté nationale (DGSN)",
}
MIN_COVER = 0.75  # long questions; every word must be found in a question of 3 words or less
TAGS = re.compile(r"\s*\(?\b(?:invest|SVR|SVA)\b\)?|\s*\((?:Acte avec )?Expertise(?: CNSS)?\)", re.I)  # internal marks of the portal
WEIGHTS = {"mots": 1.0, "titre": 0.95, "administration": 0.5}


# Special cases: shown after the ordinary procedure unless the person mentions them
SPECIAL = ("الاتفاقية", "بالخارج", "خارج", "العسكريين", "العسكرية", "للعسكرين", "سفينة", "لسفينة", "السفينة")


def stem(w: str) -> str:
    """Light stemming, the same for the list and for the question."""
    if re.match(r"[\u0621-\u064a]", w):
        w = re.sub(r"^(?:[وف]?(?:بال|كال|لل|ال)|و(?=[\u0621-\u064a]{4}))", "", w) if len(w) > 4 else w
        return re.sub(r"(?:ات|ه|ي)$", "", w) if len(w) > 4 else w
    w = re.sub(r"(?:s|x)$", "", w) if len(w) > 3 else w
    return re.sub(r"e$", "", w) if len(w) > 4 and w != "retraite" else w  # not "retrait"


def tokens(s: str) -> list[str]:
    return [stem(w) for w in norm(s).split() if w not in SKIP and len(w) > 1 and not w.isdigit()]


class Catalogue:
    def __init__(self, store):
        self.store = store

    @cached_property
    def data(self) -> dict:
        return json.loads((self.store.root / "data/processed/catalogue.json").read_text(encoding="utf-8"))

    @cached_property
    def entries(self) -> list[dict]:
        full = {s["brut"]: s["id"] for s in self.store.sheets.values() if s.get("brut")}
        usual = {s["brut"]: s.get("aussi", []) for s in self.store.sheets.values() if s.get("brut")}
        more = load_yaml(self.store.root / "config/alias_demarches.yaml")
        return [{**e, "mots": e["mots"] + more.get(e["ar"], []) + usual.get(e["brut"], []), "aussi": usual.get(e["brut"], []), "fiche": full.get(e["brut"])} for e in self.data["demarches"]]

    @cached_property
    def by_id(self) -> dict[str, tuple[dict, dict]]:
        """Procedure id -> (title entry, administration)."""
        return {o["id"]: (e, o) for e in self.entries for o in e["ou"]}

    @cached_property
    def index(self) -> dict:
        docs, df, posts = [], Counter(), {}
        for n, e in enumerate(self.entries):
            fields = {"administration": " ".join(f"{o['administration']} {ADMIN_FR.get(o['administration'], '')}" for o in e["ou"][:3]), "titre": f"{e['ar']} {e['fr'] or ''}", "mots": " ".join(e["mots"])}
            best = {}
            for f, text in fields.items():  # the last field wins when a word is in several
                best |= {t: WEIGHTS[f] for t in tokens(text)}
            docs.append(best)
            df.update(best.keys())
            for t in best:
                posts.setdefault(t, []).append(n)
        idf = {t: math.log(1 + len(docs) / c) for t, c in df.items()}
        heads = [[{*tokens(x)} for x in (e["fr"] or "", e["ar"], *e["mots"]) if x] for e in self.entries]
        special = {stem(norm(w)) for w in SPECIAL}
        rare = [special & {stem(w) for w in norm(e["ar"]).split()} for e in self.entries]
        return {"docs": docs, "special": rare, "idf": idf, "posts": posts, "heads": heads, "max": math.log(1 + len(docs)), "vocab": [t for t in idf if len(t) >= 5]}

    def search(self, text: str, limit: int = 5, tight_only: bool = False) -> list[dict]:
        """Closest titles, or nothing. `tight_only`: the wording must be nearly the same as a title."""
        ix = self.index
        asked = []
        for t in dict.fromkeys(tokens(text)):
            if t not in ix["idf"] and len(t) >= 5 and (m := process.extractOne(t, ix["vocab"], scorer=fuzz.ratio, score_cutoff=86)):
                t = m[0]  # small typo
            asked.append((t, ix["idf"].get(t, ix["max"])))  # an unknown word weighs the most: we did not understand it
        total = sum(w for _, w in asked)
        if not total:
            return []
        score: Counter = Counter()
        cover: Counter = Counter()
        for t, w in asked:
            for n in ix["posts"].get(t, []):
                score[n] += w * ix["docs"][n][t] / total
                cover[n] += w / total
        words, out = {t for t, _ in asked}, []
        special_asked = bool(words & {stem(norm(w)) for w in ("convention", "étranger", "militaire", "bateau", "navire", "الخارج", "برا", "عسكري")})
        need = 0.99 if len(asked) <= 3 or tight_only else MIN_COVER
        for n, s in score.items():
            if cover[n] < need or not any(ix["docs"][n].get(t, 0) > WEIGHTS["administration"] for t in words):
                continue
            # Closest wording first: "permis de construire" before a long title that contains it
            tight = max((len(words & h) / len(words | h) for h in ix["heads"][n] if h), default=0)
            if tight_only and tight < 0.6:
                continue
            full = 1.1 if self.entries[n]["fiche"] else 1  # a full sheet first when two titles are equally close
            out.append(((0.6 * s + 0.4 * tight) * full * (0.6 if ix["special"][n] - words and not special_asked else 1), -n))
        out.sort(reverse=True)
        return [self.entries[-n] for s, n in out[:limit] if s >= out[0][0] * 0.7]

    def exact(self, text: str) -> dict | None:
        """The one title (or usual name) made of exactly these words, if it has a full sheet."""
        words, cnss = {*tokens(text)}, {stem("cnss")}
        same = lambda e, h: h == words or (h | cnss == words and e["fiche"] and self.store.sheets[e["fiche"]]["type_guichet"] == "cnss")
        hits = [e for e, heads in zip(self.entries, self.index["heads"]) if any(same(e, h) for h in heads if h)]
        if len(hits) > 1:  # our own wording says which one is the ordinary case
            hits = [e for e in hits if any(same(e, {*tokens(a)}) for a in e["aussi"])]
        return hits[0] if len(hits) == 1 and hits[0]["fiche"] else None

    @cached_property
    def usual(self) -> dict[frozenset, str]:
        """Our own wordings of the sheets that have no keywords -> sheet."""
        return {frozenset(tokens(w)): s["id"] for s in self.store.sheets.values() for w in s.get("aussi", [])}

    @staticmethod
    def label(e: dict, lang: str) -> str:
        t = (e["fr"] if lang == "fr" and e["fr"] else e["ar"]).strip()
        t = TAGS.sub("", t).strip() or t
        return t if len(t) <= 140 else t[:139].rsplit(" ", 1)[0] + "…"

    def write(self, pid: str, lang: str) -> str:
        e, o = self.by_id[pid]
        fr = lang == "fr"
        day = lambda d: "/".join(reversed(d.split("-")))
        L = [f"*{(e['fr'] or e['ar']) if fr else e['ar']}*" + (f"\n{e['ar']}\n[titre arabe officiel ; le français est une traduction]" if fr and e["fr"] else "")]
        name = f"{ADMIN_FR[o['administration']]}, " if fr and o["administration"] in ADMIN_FR else ""
        L.append(f"🏛️ {'Administration' if fr else 'الإدارة'} : {name}{o['administration']} [{'officiel' if fr else 'رسمي'}]")
        known = o["frais_statut"] not in ("indisponible", "vide")
        if o["lieu_depot"]:
            place = o["lieu_depot"].replace(" || ", "، ")
            L.append(f"📍 {'Dépôt du dossier' if fr else 'فين كيتحط الملف'} : {place[:300]}{'…' if len(place) > 300 else ''} [{'officiel' if fr else 'رسمي'}]")
        if known:
            m = re.fullmatch(r"(\d+(?:[.,]\d+)?)\s*(?:درهم|دراهم|DH)", o["frais_texte"])
            fee = ("gratuit" if fr else "بالمجان") if o["frais_statut"] == "gratuit" else f"{m.group(1)} DH" if m else o["frais_texte"][:300] + ("…" if len(o["frais_texte"]) > 300 else "")
            L.append(f"🧾 {'Frais' if fr else 'الواجبات'} : {fee} [{'officiel' if fr else 'رسمي'}]")
        else:
            L.append("🧾 Frais : indisponible dans mes données" if fr else "🧾 الواجبات : ما كايناش فالمعطيات ديالي")
        L.append("❓ Pièces, délai, trajet et coût total : je ne sais pas encore pour cette démarche, et je préfère ne pas inventer. Vérifiez-les sur la page officielle avant de partir." if fr
                 else "❓ الوثائق والمدة والطريق والتكلفة : مازال ما عرفتش بالنسبة لهاد المسطرة، وما بغيتش نخترع ليك. شوف الصفحة الرسمية قبل ما تمشي.")
        src = f"{'liste du' if fr else 'لائحة'} {day(self.data['liste_consultee_le'])}" + (f"{' ; frais et lieu : données ouvertes du' if fr else '، الواجبات والمكان: المعطيات المفتوحة'} {day(self.data['fichier_ouvert_du'])}" if known else "")
        L.append(f"🔎 {'Source : Portail national Idarati' if fr else 'المصدر : البوابة الوطنية إدارتي'}{', ' if fr else '، '}{src}\n{PORTAL}{pid}")
        return "\n\n".join(L)
