"""Name normalisation shared by the matching steps."""
import re, unicodedata

PREFIX = re.compile(r"^(commune (rurale|urbaine)|commune|arrondissement|municipalite|province|prefecture|region)\b\s*(de la |de l |des |du |de |d )?")


def basic(s):
    """Lowercase label without the administrative prefix; spelling is untouched (used for 'exact')."""
    s = re.sub(r"\s+", " ", str(s).replace("’", "'").replace("*", "")).strip().lower()
    return re.sub(r"^(commune|arrondissement|province|préfecture)( rurale| urbaine)?( de la | de l'| des | du | de | d'| )", "", s).strip()


def norm(s):
    """Accent, case, punctuation, article and spacing insensitive key."""
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9]+", " ", s).strip()
    s = PREFIX.sub("", s)
    # Spelling variants of the same Arabic word (transliteration only)
    for a, b in ((r"\bbeni\b", "bni"), (r"\b(ouled|awlad)\b", "oulad"), (r"\bmy\b", "moulay")):
        s = re.sub(a, b, s)
    s = re.sub(r"\b(el|al|es|ed|er|et|en|ech|as|ad|ar|an|at|l|d|de|du|des|la|le)\b", " ", s)
    s = s.replace("ou", "u").replace("ee", "i").replace("dj", "j")
    s = re.sub(r"(.)\1+", r"\1", s)
    return re.sub(r"\s+", "", s)
