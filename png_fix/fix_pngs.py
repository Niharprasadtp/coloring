"""Digital-friendly PNGs for a book: art cropped tight + a closed frame line.

The pipeline's PNGs are full A4 pages (art inset by a 5% margin) with no frame,
so every region that touches the edge of the art is open to the white margin and
fill / selection tools in Procreate etc. leak. This script reads the 600 DPI
PNGs from output/books_build, crops to the art box, draws a frame on the art
edge (closing every edge region) and checks that no region leaks outside.

Does not touch the main pipeline. Usage (from coloring/):
    .venv/Scripts/python.exe png_fix/fix_pngs.py around_the_world_30
"""
import sys, zipfile, re
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "output" / "books_build"
BOOKS = ROOT / "output" / "books"
OUT = Path(__file__).resolve().parent / "output"

PNG_W, PNG_H, PAGE_MARGIN = 4961, 7016, 0.05      # must match cbn/package.py
PAD = 24                                          # white kept outside the frame (600 DPI px)
STYLES = {"Outline_Only": ("Contour.png", (40, 40, 40)),          # no numbers
          "Light_Numbered": ("Light_Numbered.png", (185, 185, 185)),
          "Dark_Numbered": ("Dark_Numbered.png", (40, 40, 40))}


def art_box(design_dir):
    w, h = Image.open(design_dir / "preview_colored.png").size
    s = min(PNG_W * (1 - 2 * PAGE_MARGIN) / w, PNG_H * (1 - 2 * PAGE_MARGIN) / h)
    x0, y0 = round((PNG_W - w * s) / 2), round((PNG_H - h * s) / 2)
    return x0, y0, x0 + round(w * s), y0 + round(h * s), s


def line_color(im):
    """Most common non-white color = the outline color (light pages differ per build)."""
    a = np.asarray(im.reduce(4)).reshape(-1, 3)
    a = a[a.min(1) < 225]
    a = a[(a.max(1) - a.min(1)) < 6]                  # grays only (skip colored details)
    u, c = np.unique(a, axis=0, return_counts=True)
    return tuple(int(v) for v in u[c.argmax()])


def fix(design_dir, style, half=False):
    fname, _ = STYLES[style]
    im = Image.open(design_dir / "PNG" / fname).convert("RGB")
    color = line_color(im)
    x0, y0, x1, y1, s = art_box(design_dir)
    thick = max(2, round(s * 1.2))                # same width as the outlines
    ImageDraw.Draw(im).rectangle((x0, y0, x1, y1), outline=color, width=thick)
    im = im.crop((x0 - thick - PAD, y0 - thick - PAD, x1 + thick + PAD, y1 + thick + PAD))   # full 600 DPI
    return im.reduce(2) if half else im          # 300 DPI, same 2x box filter as the kit builder


def leaks(im):
    """Regions that connect the inside of the frame to the outside margin."""
    open_px = np.asarray(im.convert("L")) > 235
    lab, _ = ndimage.label(open_px)
    outside = lab[0, 0]
    inner = lab[PAD:-PAD, PAD:-PAD]
    m = 8                                          # look well inside the frame
    return int((inner[m:-m, m:-m] == outside).sum())


def kit_names(product):
    names = []
    for z in sorted((BOOKS / product / "files").glob("*Procreate_Kit*.zip")):
        names += sorted({n.split("/")[0] for n in zipfile.ZipFile(z).namelist() if "/" in n})
    return names


def main(product):
    names = kit_names(product)
    builds = {re.sub(r"^\d+_[A-Z]_(EXTRA_HARD|[A-Z]+)_", "", d.name).lower(): d
              for sub in BUILD.iterdir() if sub.is_dir() for d in sub.iterdir() if d.is_dir()}
    out = OUT / product
    out.mkdir(parents=True, exist_ok=True)
    bad = []
    for name in names:
        key = re.sub(r"^\d+_", "", name).lower()
        d = builds[key]
        for style in STYLES:
            im = fix(d, style)
            n = leaks(im)
            if n:
                bad.append((name, style, n))
            p = out / name / f"{name}_{style}.png"
            p.parent.mkdir(exist_ok=True)
            im.quantize(64, method=Image.Quantize.MEDIANCUT).save(p, optimize=True)   # small files, like the kit
        print(f"{name}: {im.size}  leaks={n}")
    zp = OUT / f"{product}_Digital_PNGs.zip"
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(out.rglob("*.png")):
            z.write(f, f.relative_to(out))
    print("zip:", zp, f"{zp.stat().st_size / 1e6:.1f} MB")
    print("LEAKS:", bad or "none")


if __name__ == "__main__":
    main(sys.argv[1])
