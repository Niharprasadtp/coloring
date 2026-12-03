"""Fix the Procreate / digital files attached to Etsy listings (cropped art + closed frame).

    .venv/Scripts/python.exe png_fix/fix_kits.py build     # write fixed files to png_fix/output/etsy_kits/<listing_id>/
    .venv/Scripts/python.exe png_fix/fix_kits.py upload    # replace those files on Etsy (same name, same rank)

Covers book listings (Procreate_Kit zips), single-design listings (Dark/Light PNGs + kit zip)
and the pack bundles (Full_Kit zips). Main pipeline code is only read, never changed.
"""
import io, json, re, sys, zipfile
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import fix_pngs as F                      # noqa: E402
import make_books as MB                   # noqa: E402
import fix_packs as FP                    # noqa: E402
import make_combined_pdf as CP            # noqa: E402

C = HERE.parent / "output"
BUNDLES = HERE.parent.parent / "bundles"
OUT = HERE / "output" / "etsy_kits"
LIMIT = 20_000_000

DIGITAL_NOTE = """DIGITAL PAINTING
The PNG pages are cropped to the artwork (no white page border) and have a frame line around
the edge, so every shape is closed and ColorDrop / fill / selection tools stay inside the lines.
If a fill ever spills, lower the ColorDrop threshold a little.

"""


def png(im, gray=False):
    buf = io.BytesIO()
    if gray:
        im = im.convert("L")
    elif im.mode != "P":
        im = im.quantize(64, method=Image.Quantize.MEDIANCUT)
    im.save(buf, "PNG", optimize=True)
    return buf.getvalue()


def to_palette(im, d):
    """Snap every pixel to the design palette (gray ramp + design colors), like make_combined_pdf.page_image."""
    pal = CP.design_palette(d)
    a = np.asarray(im.convert("RGB"), np.int32)
    key = (a[..., 0] << 16) | (a[..., 1] << 8) | a[..., 2]
    uniq, inv = np.unique(key, return_inverse=True)
    rgb = np.stack([uniq >> 16, (uniq >> 8) & 255, uniq & 255], 1)
    nearest = np.empty(len(uniq), np.uint8)
    for i in range(0, len(uniq), 4096):
        nearest[i:i + 4096] = ((rgb[i:i + 4096, None, :] - pal[None]) ** 2).sum(2).argmin(1)
    out = Image.fromarray(nearest[inv].reshape(key.shape), "P")
    out.putpalette(pal.astype(np.uint8).ravel().tolist())
    return out


def checked(d, style, half, problems, label):
    im = F.fix(d, style, half)
    if half:
        im = to_palette(im, d)
    if F.leaks(im.convert("RGB")):
        problems.append(f"{label} {style}: leaks")
    return im


def readme(data):
    t = data.decode("utf-8")
    for anchor in ("PROCREATE (iPad)", "PRINTING"):
        if anchor in t and "DIGITAL PAINTING" not in t:
            t = t.replace(anchor, DIGITAL_NOTE + anchor, 1)
    t = t.replace("1. Import a design's Numbered PNG into Procreate.",
                  "1. Import a design's Numbered PNG (or the Outline_Only PNG for free coloring) into Procreate.")
    t = t.replace("    PNG/  6 styles at A4 300 DPI (2480 x 3508 px):",
                  "    PNG/  6 styles at 300 DPI (contour, dark and light cropped to the art, with a closed frame):")
    return t.encode("utf-8")


def rewrite_zip(src, dst, replace, add=None):
    """Copy src -> dst, replacing entries via replace(name) -> bytes|None, adding add() -> [(name, bytes)]."""
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
        names = zin.namelist()
        for info in zin.infolist():
            data = zin.read(info)
            new = readme(data) if info.filename == "READ_ME.txt" else replace(info.filename)
            zout.writestr(info.filename, new if new is not None else data)
        for name, data in (add(names) if add else []):
            zout.writestr(name, data)


# ---------- targets: listing id -> local files + design dirs ----------

def targets():
    t = []
    books = json.loads((C / "books" / "uploaded.json").read_text())
    for key, lid in books.items():
        files = sorted((C / "books" / key / "files").glob("*Procreate_Kit*.zip"))
        if files:
            t.append(dict(kind="book", lid=lid, name=key, files=files, dirs=MB.ordered_dirs(MB.PRODUCTS[key])))
    for n, lid in json.loads((C / "singles" / "uploaded.json").read_text()).items():
        d = next((C / "singles").glob(f"{int(n):02d}_*"))
        t.append(dict(kind="single", lid=lid, name=d.name, files=sorted((d / "files").iterdir()),
                      dirs=[C / "collection" / f"Design_{int(n):02d}"]))
    for slug, lid in json.loads((C / "car_singles" / "uploaded.json").read_text()).items():
        d = C / "car_singles" / slug
        t.append(dict(kind="single", lid=lid, name=slug, files=sorted((d / "files").iterdir()),
                      dirs=[C / "books_build" / "cars" / slug]))
    sys.path.insert(0, str(BUNDLES))
    import make_packs as MP                # chdirs into coloring/, harmless
    for key, lid in json.loads((BUNDLES / "output" / "uploaded.json").read_text()).items():
        dirs = [C / "books_build" / "cars" / it[1] if it[0] == "car" else C / "collection" / f"Design_{it[1]:02d}"
                for it in MP.PACKS[key]["designs"]]
        t.append(dict(kind="pack", lid=lid, name=key, dirs=dirs,
                      files=sorted((BUNDLES / "output" / key / "files").glob("*Full_Kit*.zip"))))
    return t


def build_one(tg):
    out = OUT / str(tg["lid"])
    out.mkdir(parents=True, exist_ok=True)
    problems, made = [], []
    for d in tg["dirs"]:
        if not FP.check_box(d, "Contour.png"):
            problems.append(f"{d.name}: art box mismatch")
    for f in tg["files"]:
        dst = out / f.name
        if tg["kind"] == "book":
            def rep(name):
                m = re.match(r"(\d\d)_[^/]+/\1_[^/]+_Numbered\.png$", name)
                if m:
                    return png(checked(tg["dirs"][int(m[1]) - 1], "Light_Numbered", True, problems, name))

            def add(names):
                folders = sorted({n.split("/")[0] for n in names if re.match(r"\d\d_[^/]+/", n)})
                return [(f"{fo}/{fo}_Outline_Only.png",
                         png(checked(tg["dirs"][int(fo[:2]) - 1], "Outline_Only", True, problems, fo), gray=True))
                        for fo in folders]
            rewrite_zip(f, dst, rep, add)
            if dst.stat().st_size > LIMIT:      # big books: no room for outlines, they're in the Drive full pack
                global readme
                plain = readme
                readme = lambda data: plain(data).replace(   # noqa: E731
                    b"(or the Outline_Only PNG for free coloring)",
                    b"(clean outline pages without numbers are in the Digital_PNG folders of your full pack download)")
                try:
                    rewrite_zip(f, dst, rep)
                finally:
                    readme = plain
        elif tg["kind"] == "pack":
            styles = {"Contour_No_Numbers": ("Outline_Only", True), "Dark_Numbered": ("Dark_Numbered", False),
                      "Light_Numbered": ("Light_Numbered", False)}

            def rep(name):
                m = re.match(r"(\d\d)_[^/]+/PNG/\1_[^/]+_(Contour_No_Numbers|Dark_Numbered|Light_Numbered)\.png$", name)
                if m:
                    style, gray = styles[m[2]]
                    return png(checked(tg["dirs"][int(m[1]) - 1], style, True, problems, name), gray=gray)
            rewrite_zip(f, dst, rep)
        else:                                   # single design listing
            d = tg["dirs"][0]
            if f.name.endswith("_Dark_Numbered.png") or f.name.endswith("_Light_Numbered.png"):
                style = "Dark_Numbered" if "Dark" in f.name else "Light_Numbered"
                dst.write_bytes(png(checked(d, style, False, problems, f.name)))
            elif f.name.endswith("_Procreate_Kit.zip"):
                rewrite_zip(f, dst, lambda name: png(checked(d, "Outline_Only", False, problems, name), gray=True)
                            if name == "Contour_No_Numbers.png" else None)
            else:
                continue
        size = dst.stat().st_size
        if size > LIMIT:
            problems.append(f"{f.name}: {size / 1e6:.1f} MB over Etsy limit")
        made.append((f.name, f.stat().st_size, size))
    return problems, made


def build():
    report, allp = {}, []
    for tg in targets():
        problems, made = build_one(tg)
        report[tg["lid"]] = dict(name=tg["name"], files=[m[0] for m in made])
        print(f"{tg['name']} ({tg['lid']}): " + ", ".join(f"{n} {a / 1e6:.1f}->{b / 1e6:.1f}MB" for n, a, b in made),
              "OK" if not problems else problems, flush=True)
        allp += problems
    (OUT / "report.json").write_text(json.dumps(report, indent=1))
    print("ALL PROBLEMS:", allp or "none")


def upload(only=None):
    import etsy_api as e
    sid = e.get_token()["shop_id"]
    report = json.loads((OUT / "report.json").read_text())
    for lid, r in report.items():
        if only and r["name"] not in only and lid not in only:
            continue
        have = {f["filename"]: f for f in e.request("GET", f"/shops/{sid}/listings/{lid}/files")["results"]}
        for name in r["files"]:
            old = have.get(name)
            if not old:
                print(f"  {r['name']}: {name} not on Etsy, skipped"); continue
            new = OUT / lid / name
            e.request("DELETE", f"/shops/{sid}/listings/{lid}/files/{old['listing_file_id']}")
            e.request("POST", f"/shops/{sid}/listings/{lid}/files", form={"rank": old["rank"], "name": name},
                      files={"file": new})
        after = {f["filename"]: f["filesize"] for f in e.request("GET", f"/shops/{sid}/listings/{lid}/files")["results"]}
        missing = [n for n in r["files"] if n not in after]
        print(f"{r['name']} ({lid}): replaced {len(r['files'])} file(s)", "MISSING " + str(missing) if missing else "OK",
              flush=True)


if __name__ == "__main__":
    {"build": build, "upload": lambda: upload(sys.argv[2:])}[sys.argv[1]]()
