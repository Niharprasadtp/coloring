"""Add digital-friendly PNGs to every Google Drive full-pack ZIP.

For each pack in output/drive_zips/ this writes a new ZIP with the same name to
png_fix/output/drive_zips/: everything from the original pack, an updated
READ_ME.txt, and per design a Digital_PNG/ folder with Outline_Only,
Light_Numbered and Dark_Numbered pages (cropped to the art, closed frame,
600 DPI). Every new page is leak-checked. The main pipeline is not changed.

Usage (from coloring/):
    .venv/Scripts/python.exe png_fix/fix_packs.py            # all packs
    .venv/Scripts/python.exe png_fix/fix_packs.py cats_and_dogs
"""
import io, json, sys, zipfile
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import fix_pngs as F                      # noqa: E402
import make_books as MB                   # noqa: E402  (read-only reuse)

SRC = HERE.parent / "output" / "drive_zips"
OUT = HERE / "output" / "drive_zips"

README_ADD = """
DIGITAL PAINTING (Procreate, ibisPaint, etc.)
Each design also has a Digital_PNG/ folder with pages made for painting apps:
    Outline_Only.png     clean outlines, no numbers
    Light_Numbered.png   soft gray lines and numbers
    Dark_Numbered.png    dark lines and numbers
They are cropped to the artwork (no white page border) and have a frame line around
the edge, so every shape is closed and ColorDrop / fill / selection tools stay inside
the lines. 600 DPI. If a fill ever spills, lower the ColorDrop threshold a little.
"""


def pack_name(key):
    return MB.PRODUCTS[key]["name"].replace("&", "and").replace(" ", "_") + "_Paint_by_Number_Full_Pack.zip"


def check_box(d, style_file):
    """The computed art box must contain all line pixels (guards the geometry)."""
    g = np.asarray(Image.open(d / "PNG" / style_file).convert("L"))
    ys, xs = np.where(g < 230)
    x0, y0, x1, y1, s = F.art_box(d)
    t = max(2, round(s * 1.2)) + 2
    return xs.min() >= x0 - t and xs.max() <= x1 + t and ys.min() >= y0 - t and ys.max() <= y1 + t


def png_bytes(im):
    buf = io.BytesIO()
    im.quantize(64, method=Image.Quantize.MEDIANCUT).save(buf, "PNG", optimize=True)
    return buf.getvalue()


def fix_pack(key):
    src = SRC / pack_name(key)
    dirs = MB.ordered_dirs(MB.PRODUCTS[key])
    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / src.name
    problems = []
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(out, "w") as zout:
        folders = sorted({n.split("/")[1] for n in zin.namelist() if n.startswith("Designs/")})
        assert len(folders) == len(dirs), (key, len(folders), len(dirs))
        for info in zin.infolist():
            data = zin.read(info)
            if info.filename == "READ_ME.txt":
                data = data.decode("utf-8").replace("\nPROCREATE (iPad)", README_ADD + "\nPROCREATE (iPad)").encode("utf-8")
                data = data.replace(b"1. Import a Light or Dark Numbered PNG.",
                                    b"1. Import a PNG from the Digital_PNG folder.")
            zout.writestr(info, data, compress_type=info.compress_type)
        for i, (folder, d) in enumerate(zip(folders, dirs), 1):
            nm = MB.pretty(d.name).replace(" ", "_").replace("'", "")
            assert folder == f"{i:02d}_{nm}", (folder, nm)
            if not check_box(d, "Contour.png"):
                problems.append(f"{folder}: art box mismatch")
            for style in F.STYLES:
                im = F.fix(d, style)
                if F.leaks(im):
                    problems.append(f"{folder} {style}: leaks")
                zout.writestr(f"Designs/{folder}/Digital_PNG/{folder}_{style}.png", png_bytes(im),
                              compress_type=zipfile.ZIP_STORED)
    print(f"{out.name}: {len(dirs)} designs, {src.stat().st_size / 1e6:.0f} -> {out.stat().st_size / 1e6:.0f} MB",
          "OK" if not problems else problems, flush=True)
    return problems


def main(keys):
    keys = keys or list(json.loads((SRC / "links.json").read_text()))
    bad = sum((fix_pack(k) for k in keys), [])
    print("ALL PROBLEMS:", bad or "none")


if __name__ == "__main__":
    main(sys.argv[1:])
