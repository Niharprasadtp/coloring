"""Color by Sight Word bundle: 10 pictures x 4 Dolch levels (Pre-Primer, Primer, 1st, 2nd grade).
Different pictures from the math bundle, so a teacher who buys both gets 20 pictures.

    ../.venv/Scripts/python.exe make_reading_bundle.py     # -> ../output/learn_color/reading_bundle/

Every worksheet is verified while it is drawn (color_by_code.worksheet raises on any mismatch).
"""
from __future__ import annotations

import zipfile
from pathlib import Path

from reportlab.lib.colors import black
from reportlab.lib.pagesizes import A4, letter
from reportlab.pdfgen import canvas

import color_by_code as cbc
import make_bundle as MB

IB = MB.IB
OUT = MB.ROOT / "output" / "learn_color" / "reading_bundle"
PICTURES = [IB / p for p in (
    "book2/24_red_panda_maple_branch.png", "cars/05_safari_offroader.png", "book1/05_santa_sleigh.png",
    "book1/14_husky_puppy_snow.png", "cars/03_little_london_city_car.png", "book1/02_christmas_wreath.png",
    "book2/31_golden_retriever_puppy.png", "book1/16_polar_bear_mother_cub.png", "cars/08_1970s_square_body_truck.png",
    "book1/13_mug_hot_cocoa_mitten.png")]
# Left out: kingfisher and kittens (muddy after crayon snapping).

LEVELS = [  # skill, file name, grade line
    ("dolch_pp", "Pre-Primer", "Pre-K - Kindergarten"),
    ("dolch_p", "Primer", "Kindergarten"),
    ("dolch_1", "First_Grade", "Grade 1"),
    ("dolch_2", "Second_Grade", "Grade 2"),
]


def teacher_page(c, W, H, skill, grade, n):
    name = cbc.SKILLS[skill].replace("Sight Words: ", "")
    c.setFont("Helvetica-Bold", 30)
    c.drawCentredString(W / 2, H - 110, "Color by Sight Word")
    c.setFont("Helvetica-Bold", 24)
    c.drawCentredString(W / 2, H - 145, f"Dolch {name}  ·  {n} Mystery Pictures")
    c.setFont("Helvetica", 14)
    c.setFillColor(MB.GREY)
    c.drawCentredString(W / 2, H - 170, grade)
    c.setFillColor(black)
    words = sorted(set(cbc.DOLCH[skill].split()), key=str.lower)
    lines = [
        "HOW IT WORKS",
        "Every space in the picture holds a sight word. Students read the word, find it in the",
        "color key at the bottom of the page and color the space with that crayon.",
        "A mystery picture appears when the words are read correctly.",
        "",
        "WHAT YOU NEED",
        "Plain crayons or colored pencils. Every color is a standard crayon color, and its",
        "name is printed in the key (RED, ORANGE, BROWN, LIGHT BLUE ...).",
        "",
        "TIPS",
        "- Read the color key together first, then let students work on their own.",
        "- Small parts that are too tiny to hold a word are already colored in.",
        "- Color words (red, blue, yellow ...) are left out so they never clash with the key.",
        "- The same 10 pictures come in 4 levels: Pre-Primer, Primer, 1st Grade and 2nd Grade.",
        "- Answer keys (the finished pictures) are at the end of this file.",
        "",
        "TERMS OF USE",
        "For use in your own classroom or home. Copy as many as you need for your students.",
        "Please don't share the file, upload it to other sites or resell it.",
    ]
    y = H - 225
    for ln in lines:
        bold = ln.isupper() and ln
        c.setFont("Helvetica-Bold" if bold else "Helvetica", 13 if bold else 12)
        c.drawString(72, y, ln)
        y -= 25 if bold else 18
    c.setFont("Helvetica-Bold", 11)
    c.drawString(72, y - 6, f"WORDS PRACTICED AT THIS LEVEL ({len(words)})")
    c.setFont("Helvetica", 10.5)
    line, yy = "", y - 24
    for w in words:
        trial = (line + ", " + w) if line else w
        if c.stringWidth(trial, "Helvetica", 10.5) > W - 144:
            c.drawString(72, yy, line + ",")
            line, yy = w, yy - 15
        else:
            line = trial
    c.drawString(72, yy, line)
    c.setFont("Helvetica", 10)
    c.setFillColor(MB.GREY)
    c.drawCentredString(W / 2, 40, f"© {MB.BRAND} on Etsy")
    c.setFillColor(black)


def build_level(skill, fname, grade, size_name, pagesize, folder):
    W, H = pagesize
    pics = [cbc.prepare(p, W, H, coarse=True) for p in PICTURES]
    name = cbc.SKILLS[skill]
    pdf = folder / f"Color_by_Sight_Word_{fname}_{size_name}.pdf"
    c = canvas.Canvas(str(pdf), pagesize=pagesize)
    c.setTitle(f"Color by Sight Word: {name}")
    c.setAuthor(MB.BRAND)
    teacher_page(c, W, H, skill, grade, len(pics))
    c.showPage()
    stats = []
    title = "Color by Sight Word: " + name.replace("Sight Words: ", "")
    for i, pic in enumerate(pics, 1):
        stats.append(cbc.worksheet(c, pic, skill, i, W, H, title,
                                   page_label=f"Mystery Picture {i} of {len(pics)}  ·  {grade}"))
        c.showPage()
    MB.answer_pages(c, W, H, pics, stats, name.replace("Sight Words: ", "Sight Words, "))
    c.save()
    n_words = sum(s["problems"] for s in stats)
    pre = sum(s["prefill"] for s in stats)
    spaces = sum(s["spaces"] for s in stats)
    print(f"{pdf.name}: {len(pics)} worksheets, {n_words} words, {pre}/{spaces} spaces pre-colored, all verified "
          f"({pdf.stat().st_size / 1e6:.1f} MB)", flush=True)
    return pdf


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    a4_dir = OUT / "a4"
    a4_dir.mkdir(exist_ok=True)
    for skill, fname, grade in LEVELS:
        build_level(skill, fname, grade, "Letter", letter, OUT)
    a4 = [build_level(skill, fname, grade, "A4", A4, a4_dir) for skill, fname, grade in LEVELS]
    z = OUT / "Color_by_Sight_Word_All_4_Levels_A4.zip"
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in a4:
            zf.write(p, p.name)
    print(f"{z.name} ({z.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
