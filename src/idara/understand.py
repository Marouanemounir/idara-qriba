"""Local understanding: procedure keywords and commune names, in French, Arabic script and Latin Darija."""
import re
import unicodedata
from functools import cached_property

from rapidfuzz import fuzz, process

from .data import Store, load_yaml

ARABIC = re.compile(r"[\u0600-\u06ff]")
DARIJA_LATIN = set("bghit bghina khassni khasni fin fine chhal ch7al kifach kifash dyal dial wach wash 3afak chno chnou achno nakhod ndir ana f men mn lwra9 wra9 salam slm".split())
FRENCH = set("je veux voudrais faire pour comment est quel quelle combien mon ma mes dans une besoin bonjour ou le la les un".split())
ARTICLES = r"\b(el|al|es|ed|er|et|en|ech|ez|as|ad|ar|an|at|l)\b"
# Everyday words that are also commune names somewhere, or too vague to match alone
STOP = set("centre ville commune province maroc naissance mariage carte acte extrait besoin bonjour salam merci demande tribunal police caidat annexe passeport oui non sidi oulad ait beni bni moulay oued had sebt tnine tlat arbaa khemis jemaa".split())

FILLER = set(norm_w for norm_w in "habite habitant suis vis viens chez depuis pres loin obtenir avoir refaire renouveler renouvellement combien coute cout temps papiers pieces documents documents guichet aller faut dois savoir svp stp merci alors aussi et puis que qui avec sur cette celui celle nouvelle nouveau premiere fois biometrique electronique copie "
    "saken sakna sakn hna ghir nakhd njib njadded nsaweb nsawb 3ndi 3andi "
    "بغيت بغينا نجيب نصاوب ندير ناخد نجدد فين كيفاش شحال شنو اشنو من في على ديال ديالي انا ساكن ساكنه السلام عليكم سلام عفاك خاصني واش هي هو الاوراق الوثائق نعرف جماعه عمري واحد واحده".split())


def norm(s: str) -> str:
    """Lowercase, no accents or punctuation; Arabic letter variants merged."""
    s = unicodedata.normalize("NFKD", str(s).lower())
    s = "".join(ch for ch in s if not unicodedata.combining(ch)).replace("ـ", "")
    for a, b in (("أ", "ا"), ("إ", "ا"), ("آ", "ا"), ("ٱ", "ا"), ("ى", "ي"), ("ئ", "ي"), ("ؤ", "و"), ("ة", "ه"), ("گ", "ك"), ("ڭ", "ك"), ("œ", "oe")):
        s = s.replace(a, b)
    return re.sub(r"\s+", " ", re.sub(r"[^0-9a-z\u0621-\u064a]+", " ", s)).strip()


def key(s: str) -> str:
    """Spelling-tolerant key of a commune name: no article, no space."""
    s = re.sub(ARTICLES, " ", norm(s))
    for a, b in ((r"\bbeni\b", "bni"), (r"\b(ouled|awlad|oulad|ulad)\b", "oulad"), (r"\bmy\b", "moulay")):
        s = re.sub(a, b, s)
    s = " ".join(w[2:] if w.startswith("ال") and len(w) > 4 else w for w in s.split())
    s = s.replace("ou", "u").replace("ch", "sh")
    return re.sub(r"(.)\1+", r"\1", s).replace(" ", "")


def language(text: str) -> str:
    if ARABIC.search(text):
        return "ar"
    w = set(norm(text).split())
    return "ar" if len(w & DARIJA_LATIN) > len(w & FRENCH) else "fr"


CITY_WORD = key("المدينة")  # also means "the city": understood only with the name of the city
OLD_TOWN = {key("Médina"), key("المدينة القديمة")}  # every old city has one: ask which, unless a city is already known


class Matcher:
    def __init__(self, store: Store):
        self.store = store

    @cached_property
    def index(self) -> dict[str, list[str]]:
        out: dict[str, list[str]] = {}
        for code, c in self.store.communes.items():
            for name in (c["nom_affiche"], c["nom_ar"]):
                if name and len(key(name)) >= 3:
                    codes = out.setdefault(key(name), [])
                    if code not in codes:
                        codes.append(code)
        for name, code in load_yaml(self.store.root / "config/alias_communes.yaml").items():
            out.setdefault(key(name), [code])
        return out

    @cached_property
    def zone_keys(self) -> list[str]:
        return [k for k, v in self.index.items() if any(self.store.communes[c]["couverte"] for c in v)]

    @cached_property
    def keywords(self) -> list[tuple[str, str]]:
        pairs = [(norm(k), s["id"]) for s in self.store.sheets.values() for k in s["mots_cles"]]
        return sorted(pairs, key=lambda p: -len(p[0]))

    @staticmethod
    def _find(word: str, text: str):
        """Whole-word search; Arabic words may carry a glued prefix (ف، ب، ل، و، ال...)."""
        pre = r"(?:[وفبلك]?(?:ال|ل)?)" if ARABIC.search(word) else r"(?:l|d|f|b)?"
        return re.search(rf"(?<!\S){pre}{re.escape(word)}(?!\S)", text)

    def procedures(self, text: str) -> tuple[list[str], str]:
        """Return matched procedure ids and the text without the matched words."""
        t, found = norm(text), []
        for word, pid in self.keywords:
            m = self._find(word, t)
            if m:
                # The same word may name several procedures ("permis"): the user then chooses
                found += [p for w, p in self.keywords if w == word and p not in found]
                t = (t[:m.start()] + " | " + t[m.end():]).strip()
        return self._variants(found, norm(text), t)

    def _variants(self, found: list[str], full: str, rest: str) -> tuple[list[str], str]:
        """A detail changes the procedure: "passeport" + "enfant", "livret de famille" + "perdu"."""
        out = []
        for pid in found:
            target = [pid]
            for v in self.store.sheets[pid].get("variantes", []):
                hits = [norm(w) for w in v["mots"] if self._find(norm(w), full)]
                if hits:
                    target = v["vers"]
                    for w in hits:
                        if m := self._find(w, rest):
                            rest = (rest[:m.start()] + " | " + rest[m.end():]).strip()
                    break
            out += [p for p in target if p not in out]
        return out, rest

    def excluded(self, pid: str, text: str) -> bool:
        t = norm(text)
        return any(self._find(norm(w), t) for w in self.store.sheets[pid].get("exclure", []))

    def _spans(self, text: str):
        for part in norm(text.replace("|", "\n")).split("\n") if "|" not in text else [norm(p) for p in text.split("|")]:
            w = part.split()
            for n in range(min(7, len(w)), 0, -1):
                for i in range(len(w) - n + 1):
                    span = w[i:i + n]
                    if all(x in STOP or x in FRENCH or x in DARIJA_LATIN for x in span):
                        continue
                    yield (i, i + n), " ".join(span)

    def _exact(self, text: str) -> tuple[list[str], str]:
        """Longest exact commune name; returns (codes, text without it)."""
        for _, span in sorted(self._spans(text), key=lambda s: -len(s[1])):
            variants = [span]
            if ARABIC.search(span) and span[0] in "فبلوم" and len(span) > 3:
                variants.append(span[1:])
            elif re.match(r"[fbl][a-z]{4}", span):
                variants.append(span[1:])
            for v in variants:
                codes = self.index.get(key(v))
                if codes:
                    zone = sorted((c for c in codes if self.store.communes[c]["couverte"]), key=lambda c: not self.store.communes[c]["en_zone"])
                    parts = [norm(x) for x in text.split("|")]
                    rest = " | ".join(re.sub(rf"(?<!\S){re.escape(span)}(?!\S)", " | ", x) for x in parts)
                    return zone or codes, rest
        return [], text

    @cached_property
    def districts(self) -> dict[str, list[str]]:
        out: dict[str, list[str]] = {}
        for code, a in self.store.arrondissements.items():
            for k in dict.fromkeys(key(n) for n in a["noms"]):
                out.setdefault(k, []).append(code)
        return out

    def district(self, text: str, near: str | None) -> tuple[list[str], bool, str] | None:
        """Arrondissement of a big city. Sure only with the city: many towns have a "Hay Hassani" or a "Médina"."""
        info = self.store.arrondissements
        for _, span in sorted(self._spans(text), key=lambda s: -len(s[1])):
            for v in [span] + ([span[1:]] if ARABIC.search(span) and span[0] in "فبلوم" else []):
                codes = self.districts.get(key(v))
                if not codes:
                    continue
                rest = " | ".join(re.sub(rf"(?<!\S){re.escape(span)}(?!\S)", " | ", norm(x)) for x in text.split("|"))
                city, left = self._exact(rest)
                named = [c for c in codes if key(info[c]["ville"]) in key(v)]
                inside = named or [c for c in codes if info[c]["parent"] in (city or [near])]
                if inside:
                    return inside, True, left if city and info[inside[0]]["parent"] in city else rest
                if not city and not self._exact(text)[0] and key(v) != CITY_WORD and not (near and key(v) in OLD_TOWN):
                    return codes, False, rest
        return None

    def communes(self, text: str, near: str | None = None) -> tuple[list[str], bool, str]:
        """Return (codes, exact, leftover text). Several codes = the user must choose. `near`: city already known."""
        if found := self.district(text, near):
            return found
        first, rest = self._exact(text)
        if first:
            second, rest2 = self._exact(rest)
            if second and set(second) != set(first):
                info = self.store.communes
                # "Tazarine, Zagora" or "Imilchil Midelt": the second name is only the province
                for a, b in ((first, second), (second, first)):
                    provs = {key(re.sub(r"^(Province|Préfecture) (de |d')", "", info[c]["province"])) for c in b} | {key(info[c]["nom_affiche"]) for c in b}
                    inside = [c for c in a if key(re.sub(r"^(Province|Préfecture) (de |d')", "", info[c]["province"])) in provs]
                    if inside:
                        return inside, True, rest2
                return first + second, True, rest2
            return first, True, rest
        best, score, used = None, 0.0, ""
        for _, span in self._spans(text):
            k = key(span)
            if len(k) < 5:
                continue
            m = process.extractOne(k, self.zone_keys, scorer=fuzz.ratio, score_cutoff=80)
            if m and m[1] > score:
                best, score, used = m[0], m[1], span
        if best:
            return [c for c in self.index[best] if self.store.communes[c]["couverte"]], False, norm(text.replace("|", " ")).replace(used, " ")
        return [], False, text

    @staticmethod
    def leftover(text: str) -> list[str]:
        """Meaningful words that nothing explained. Used to avoid reusing an old context wrongly."""
        return [w for w in norm(text).split() if len(w) > 2 and w not in STOP | FRENCH | DARIJA_LATIN | FILLER]
