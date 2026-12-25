"""Look and feel: colours, number formats, reliability dots and the small HTML blocks used by every view."""
from __future__ import annotations

import html

import streamlit as st

from core import api

INK, MAIN, BG, LINE = "#14201C", "#0F5C4D", "#F6F7F4", "#DCE1DA"
COST = ["#F3D9A4", "#E3A33B", "#C0601A", "#8E2F12"]
GAIN = ["#E3EEEA", "#9CC7BA", "#4E9483", "#0F5C4D"]
NO_DATA = "#D9DDD6"
TIME_LEGEND = ["moins de 30 min", "30 min à 1 h", "1 h à 2 h", "plus de 2 h"]
COST_LEGEND = ["moins de 100 DH", "100 à 200 DH", "200 à 400 DH", "plus de 400 DH"]

LABELS = {"officiel": "officiel", "calcule": "calculé", "hypothese": "hypothèse", "indisponible": "indisponible", "exemple": "exemple"}


# ---------- formats ----------
def num(v, d=0):
    if v is None or v != v:  # None or NaN
        return "—"
    return f"{v:,.{d}f}".replace(",", "\u202f").replace(".", ",")


def dur(minutes):
    if minutes is None or minutes != minutes:
        return "—"
    m = int(round(minutes))
    return f"{m} min" if m < 60 else f"{m // 60} h {m % 60:02d}"


def big(n):
    if n is None:
        return "—"
    if n >= 1e6:
        return f"{num(n / 1e6, 1)} M"
    if n >= 1e4:
        return f"{num(n / 1e3, 0)} k"
    return num(n)


# ---------- reliability ----------
def engine_label(etiquette: str | None) -> str:
    """Label of a value computed by the engine: everything from the stand-in is an example."""
    if api.is_example() and etiquette not in ("officiel", "indisponible"):
        return "exemple"
    return etiquette or "indisponible"


@st.cache_data(show_spinner=False)
def _logo_b64() -> str:
    import base64
    from pathlib import Path
    return base64.b64encode((Path(__file__).resolve().parents[1] / "assets" / "logo.png").read_bytes()).decode()


def logo_img(height: int = 46) -> str:
    """The Idara Qriba logo as an inline image (works in the app and in the downloaded fiche)."""
    return f'<img src="data:image/png;base64,{_logo_b64()}" alt="Idara Qriba" style="height:{height}px;width:auto;display:block">'


def key_labels():
    """Status keys shown under the filters: 'exemple' only when the figures are example values."""
    return ("officiel", "calcule", "hypothese", "exemple") if api.is_example() else ("officiel", "calcule", "hypothese", "indisponible")


def origin(source_name: str) -> str:
    """Which publisher a source comes from, to check the data.gov.ma / HCP rule."""
    n = source_name.lower()
    if "openstreetmap" in n or "osrm" in n:
        return "OpenStreetMap (hors data.gov.ma / HCP)"
    if "décret" in n or "bulletin officiel" in n:
        return "Bulletin officiel"
    if "secondaire" in n:
        return "Source secondaire, à remplacer"
    if "hcp" in n:
        return "HCP"
    if "data.gov.ma" in n or "géoportail" in n or "idarati" in n:
        return "data.gov.ma"
    return "—"


def dot(etiquette: str, title: str | None = None) -> str:
    kind = etiquette if etiquette in LABELS else "indisponible"
    tip = html.escape(title or LABELS[kind])
    return f'<span class="lb {kind}" title="{tip}" aria-label="{tip}"></span>'


# ---------- blocks ----------
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap');
html,body,.stMarkdown p,button,input,textarea,select{font-family:Inter,"Segoe UI",system-ui,sans-serif}
.block-container{padding-top:3.4rem;padding-bottom:2rem;max-width:1600px}
@media (min-width:1700px){html{font-size:17px}.block-container{max-width:1760px}}
.iq-brand{font-family:'Space Grotesk',Inter,"Segoe UI",sans-serif;font-weight:700;font-size:1.45rem;color:#0F5C4D}
.iq-head{display:flex;align-items:center;gap:16px;flex-wrap:wrap}.iq-logo{height:46px;width:auto;display:block}
.iq-tag{color:#46554F;font-size:.98rem;padding-left:16px;border-left:1px solid #DCE1DA}
h1,h2,h3{font-family:'Space Grotesk',Inter,"Segoe UI",sans-serif!important;letter-spacing:-.01em}
.lb{display:inline-block;width:9px;height:9px;border-radius:50%;margin-left:6px;vertical-align:1px;flex:none}
.lb.officiel{background:#0F5C4D}.lb.calcule{background:#3D5A99}.lb.hypothese{background:#E3A33B}
.lb.indisponible{background:#A3ABA7}.lb.exemple{background:transparent;border:2px dashed #8E2F12;width:10px;height:10px}
.iq-q{font-family:'Space Grotesk',Inter,"Segoe UI",sans-serif;font-size:1.55rem;font-weight:700;margin:0;line-height:1.2}
.iq-sub{color:#46554F;font-size:.95rem;margin:.15rem 0 .8rem}
.iq-card{background:#fff;border:1px solid #DCE1DA;border-radius:10px;padding:14px 18px;height:100%;min-height:128px}
.iq-kpi .lab{font-size:.9rem;font-weight:600;color:#46554F;display:flex;align-items:center}
.iq-kpi .val{font-family:'Space Grotesk',Inter,"Segoe UI",sans-serif;font-size:2.35rem;font-weight:700;line-height:1.12;margin-top:4px;font-variant-numeric:tabular-nums}
.iq-kpi .val small{font:500 1rem Inter,sans-serif;color:#66746F}
.iq-kpi .sub{font-size:.86rem;color:#46554F}
.iq-kpi.accent{background:#FFF8EC;border-color:#F0D39E}.iq-kpi.accent .val{color:#8E2F12}
.iq-kpi.main{background:#0F5C4D;border-color:#0F5C4D;color:#fff}.iq-kpi.main .lab,.iq-kpi.main .sub{color:#fff}
.iq-kpi.main .lb.exemple{border-color:#fff}
.delta{display:inline-block;margin-top:6px;padding:2px 8px;border-radius:6px;font-size:.82rem;font-weight:700}
.delta.up{background:#F8E3DA;color:#8E2F12}.delta.down{background:#E3EEEA;color:#0F5C4D}
.iq-banner{display:flex;align-items:center;gap:10px;padding:8px 14px;border-radius:8px;border:2px dashed #8E2F12;background:#FFF7EE;color:#8E2F12;font-weight:600;font-size:.9rem}
.iq-scope{display:flex;gap:8px;align-items:center;min-height:42px;padding:8px 14px;border-radius:8px;background:#E3EEEA;color:#0F5C4D;font-weight:600;flex-wrap:wrap;line-height:1.25}
.iq-scope b{font-family:'Space Grotesk',Inter,"Segoe UI",sans-serif;font-size:1.05rem}
.iq-keys{display:flex;gap:14px;flex-wrap:wrap;font-size:.82rem;color:#46554F;align-items:center;justify-content:flex-end;margin:-4px 0 10px}
.iq-keys span{display:flex;align-items:center;gap:5px}.iq-keys .lb{margin:0}
.iq-legend{display:flex;flex-wrap:wrap;gap:14px;font-size:.86rem;color:#46554F;align-items:center;margin:.3rem 0}
.iq-legend i{display:inline-block;width:20px;height:12px;border-radius:3px;margin-right:6px;vertical-align:-1px}
.iq-legend .ring{background:transparent;border:2.5px solid #14201C}
.iq-list{display:flex;flex-direction:column}
.iq-li{display:grid;grid-template-columns:24px 1fr auto 64px;gap:8px;align-items:center;min-height:44px;padding:3px 4px;border-bottom:1px solid #EEF0EC}
.iq-li .rk{font-weight:700;color:#66746F;text-align:center}
.iq-li b{display:block;font-size:.92rem;line-height:1.2}.iq-li small{color:#66746F;font-size:.78rem}
.iq-li .tm{font-weight:700;padding:3px 8px;border-radius:6px;color:#fff;font-size:.84rem;white-space:nowrap}
.iq-li .pv{text-align:right;font-size:.82rem;color:#46554F}
.iq-lihead{display:grid;grid-template-columns:24px 1fr auto 64px;gap:8px;font-size:.75rem;font-weight:600;color:#66746F;padding:0 4px 4px;border-bottom:1px solid #DCE1DA}
.iq-lihead span{display:flex;align-items:center}
.iq-facts{display:grid;grid-template-columns:1fr auto;gap:8px 10px;margin:.4rem 0 .8rem}
.iq-facts dt{color:#46554F;font-size:.9rem}.iq-facts dd{margin:0;text-align:right;font-weight:700;display:flex;align-items:center;justify-content:flex-end}
.iq-note{font-size:.82rem;color:#46554F}
.iq-warn{padding:10px 12px;border-radius:8px;background:#FFF4E5;border:1px solid #F0CF9A;font-size:.86rem;color:#5C3A05}
.iq-ab .o{font-family:'Space Grotesk',Inter,"Segoe UI",sans-serif;font-size:1.2rem;color:#66746F;text-decoration:line-through;margin-right:10px}
.iq-ab .n{font-family:'Space Grotesk',Inter,"Segoe UI",sans-serif;font-size:1.7rem;font-weight:700;color:#0F5C4D}
.iq-pb{display:grid;grid-template-columns:180px auto 1fr;align-items:center;gap:10px;margin:5px 0;font-size:.9rem}
.iq-pb i{display:block;height:16px;border-radius:3px}
.iq-callout{padding:10px 14px;border-radius:8px;background:#FDF3EE;border-left:4px solid #8E2F12;margin:.5rem 0}
div[data-testid="stMetric"]{background:#fff;border:1px solid #DCE1DA;border-radius:10px;padding:10px 14px}
button[kind="primary"]{font-weight:600}
div[data-testid="stSelectbox"] label p,div[data-testid="stSlider"] label p{font-weight:600}
footer{visibility:hidden}
.iq-section{font-family:'Space Grotesk',Inter,"Segoe UI",sans-serif;font-weight:700;font-size:1.05rem;margin:.6rem 0 .4rem;color:#14201C}
.iq-section small{font:500 .85rem Inter,"Segoe UI",sans-serif;color:#66746F;margin-left:8px}
.iq-miss{padding:10px 12px;border-radius:8px;background:#EEF0EC;color:#46554F;font-size:.88rem;margin:.3rem 0 .6rem}
div[data-testid="stTextInput"] input{min-height:44px}
.stButton button{min-height:44px}
</style>
"""


def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)


def title(question: str, sub: str):
    st.markdown(f'<div class="iq-q">{html.escape(question)}</div><div class="iq-sub">{html.escape(sub)}</div>', unsafe_allow_html=True)


def kpi(label: str, value: str, sub: str = "", etiquette: str = "exemple", delta: str = "", style: str = "", tip: str | None = None):
    st.markdown(f'<div class="iq-card iq-kpi {style}"><div class="lab">{html.escape(label)}{dot(etiquette, tip)}</div>'
                f'<div class="val">{value}</div><div class="sub">{sub}</div>{delta}</div>', unsafe_allow_html=True)


def delta(a, b, kind: str) -> str:
    if a is None or b is None:
        return ""
    d = a - b
    if abs(d) < 1e-9:
        return '<span class="delta down">= Maroc</span>'
    txt = {"pts": f"{num(abs(d), 0)} pts", "min": dur(abs(d)), "dh": f"{num(abs(d))} DH"}[kind]
    return f'<span class="delta {"up" if d > 0 else "down"}">{"▲" if d > 0 else "▼"} {txt} vs Maroc</span>'


def legend(colors, labels, extra: str = ""):
    items = "".join(f'<span><i style="background:{c}"></i>{html.escape(l)}</span>' for c, l in zip(colors, labels))
    st.markdown(f'<div class="iq-legend">{items}{extra}</div>', unsafe_allow_html=True)


def time_color(minutes):
    if minutes is None:
        return NO_DATA
    return COST[0 if minutes < 30 else 1 if minutes < 60 else 2 if minutes < 120 else 3]


def hex_rgb(h: str, a: int = 255):
    h = h.lstrip("#")
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)] + [a]


def filters():
    """Current filter values: (region code or None, province code or None, procedure id)."""
    s = st.session_state
    pick = lambda k: None if s.get(k, "__all__") == "__all__" else s[k]
    return pick("region"), pick("province"), s.get("demarche")
