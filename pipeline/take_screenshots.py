"""Screenshots of the README. Start both apps first (Lancer_Idara_Qriba.bat), then:

    uv run --no-project --with playwright --with pillow python pipeline/take_screenshots.py

Uses the Edge already installed on Windows: nothing else to download.
"""
import io
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

OUT = Path(__file__).resolve().parents[1] / "docs/captures"
SITE, BOARD = "http://127.0.0.1:8000", "http://127.0.0.1:8501"
IMILCHIL = "commune=83631507&demarche=casier_judiciaire"


def save(png: bytes, name: str, width: int) -> None:
    im = Image.open(io.BytesIO(png)).convert("RGB")
    im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    im.save(OUT / f"{name}.webp", quality=88, method=6)
    print(name, im.size, (OUT / f"{name}.webp").stat().st_size // 1024, "Ko", flush=True)


def shoot(job: tuple) -> None:
    name, url, (w, h), width, ready, action = job
    with sync_playwright() as p:
        b = p.chromium.launch(channel="msedge")
        page = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, locale="fr-FR", reduced_motion="reduce").new_page()
        page.goto(url)
        if action:
            page.evaluate(action)
        page.wait_for_selector(ready, timeout=45000)
        page.wait_for_timeout(5000 if url.startswith(BOARD) else 1200)  # maps are drawn after the page is ready
        page.evaluate("document.activeElement && document.activeElement.blur()")
        save(page.screenshot(), name, width)
        b.close()


JOBS = [
    ("site_accueil", SITE, (1360, 800), 1360, "#exemples button", None),
    ("site_reponse", f"{SITE}/?{IMILCHIL}", (1360, 1240), 1360, ".fiche", None),
    ("mobile_accueil", SITE, (390, 844), 520, "#exemples button", None),
    ("mobile_reponse", SITE, (390, 844), 520, ".fiche", "envoyer('Casier judiciaire à Imilchil')"),
    ("mobile_darija", SITE, (390, 844), 520, ".fiche", "traduire('ar'); envoyer('بغيت لاكارط فورزازات')"),
    ("tableau_carte", BOARD, (1440, 1080), 1360, "text=Les 10 communes", None),
    ("tableau_classement", f"{BOARD}/classement", (1440, 1000), 1360, "text=Comparer avec prudence", None),
    ("tableau_simulateur", f"{BOARD}/simulateur?demarche=casier_judiciaire", (1440, 1000), 1360, "text=Par dossier", None),
    ("tableau_fiche", f"{BOARD}/fiche?{IMILCHIL}", (1440, 1080), 1360, "text=Accès au guichet", None),
]

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(shoot, JOBS))
