"""Logos and font of the web page, from the two original logos at the root of the project.

    uv run --no-project --with pillow --with "fonttools[woff]" python pipeline/build_web_assets.py Alexandria.ttf

Font: Alexandria (Arabic and Latin), SIL Open Font License, https://github.com/google/fonts/tree/main/ofl/alexandria
"""
import subprocess
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "web/assets"
STACKED, WIDE = ROOT / "Idara Qriba Moroccan Arch Logo.png", ROOT / "Idara Qriba emerald arch pin logo.png"


def cut_out(im: Image.Image) -> Image.Image:
    """Remove the plain background: each pixel is a mix of the background and of one of the two inks."""
    im = im.convert("RGB")
    bg, inks = im.getpixel((5, 5)), ((0, 104, 56), (193, 0, 31))
    out = []
    for p in im.get_flattened_data() if hasattr(im, "get_flattened_data") else im.getdata():
        ink = inks[p[0] > p[1] + 12]
        d = [b - i for b, i in zip(bg, ink)]
        a = sum((b - x) * k for b, x, k in zip(bg, p, d)) / sum(k * k for k in d)
        out.append((*ink, 0 if a < 0.06 else min(255, round(a * 255))))
    res = Image.new("RGBA", im.size)
    res.putdata(out)
    return res


def save(im: Image.Image, name: str, width: int) -> None:
    im = im.crop(im.getchannel("A").point(lambda a: 255 if a > 40 else 0).getbbox())
    im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    im.save(OUT / name, optimize=True)
    print(name, im.size, (OUT / name).stat().st_size)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    wide = Image.open(WIDE).convert("RGBA")
    save(cut_out(Image.open(STACKED)), "logo-vertical.png", 720)
    save(wide, "logo-horizontal.png", 760)
    pin = wide.crop((0, 0, 520, wide.height))
    pin = pin.crop(pin.getchannel("A").point(lambda a: 255 if a > 40 else 0).getbbox())
    side = round(pin.height * 1.12)
    icon = Image.new("RGBA", (side, side), (255, 255, 255, 255))
    icon.alpha_composite(pin, ((side - pin.width) // 2, (side - pin.height) // 2))
    icon.resize((192, 192), Image.LANCZOS).save(OUT / "icone.png", optimize=True)
    if len(sys.argv) > 1:
        subprocess.run([sys.executable, "-m", "fontTools.subset", sys.argv[1], "--flavor=woff2", "--layout-features=*", f"--output-file={OUT / 'alexandria.woff2'}",
                        "--unicodes=U+0020-017F,U+0192,U+02C6,U+02DC,U+0600-06FF,U+2010-2026,U+202F,U+2030,U+2039,U+203A,U+2066-2069,U+20AC,U+2192,U+2212,U+FB50-FDFF,U+FE70-FEFC"], check=True)
        print("alexandria.woff2", (OUT / "alexandria.woff2").stat().st_size)
