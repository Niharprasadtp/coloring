"""Etsy listing (photos, text, video, upload) for the Color by Sight Word bundle.
Run make_reading_bundle.py first.

    ../.venv/Scripts/python.exe make_reading_listing.py photos
    ../.venv/Scripts/python.exe make_reading_listing.py text
    ../.venv/Scripts/python.exe make_reading_listing.py video
    ../.venv/Scripts/python.exe make_reading_listing.py upload     # DRAFT in Teacher Resources + video
    ../.venv/Scripts/python.exe make_reading_listing.py update     # push text + photos

Reuses the math listing's photo/video code (make_listing.py, make_video.py) pointed at the reading PDFs.
"""
from __future__ import annotations

import json
import sys

from PIL import Image, ImageDraw
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

import make_listing as L
import make_reading_bundle as RB

cbc = L.cbc
OUT = L.ROOT / "output" / "learn_color" / "reading_listing"
PRICE = 499
LEVELS = [("dolch_pp", "PRE-PRIMER", L.RED), ("dolch_p", "PRIMER", L.BLUE), ("dolch_1", "1ST GRADE", L.GREEN),
          ("dolch_2", "2ND GRADE", (131, 56, 236))]
HERO_N = 4          # husky

# point the shared helpers at the reading bundle
L.OUT, L.PHOTOS = OUT, OUT / "photos"
L.LEVEL_PDF = {s: RB.OUT / f"Color_by_Sight_Word_{f}_Letter.pdf" for s, f, _ in RB.LEVELS}
W, H = L.W, L.H
headline, put, paper, pill, wood_bg, crayons, body, lucky = (L.headline, L.put, L.paper, L.pill, L.wood_bg,
                                                            L.crayons, L.body, L.lucky)
NAVY, YELLOW, WHITE, RED, BLUE, GREEN = L.NAVY, L.YELLOW, L.WHITE, L.RED, L.BLUE, L.GREEN


def overlays():
    OUT.mkdir(parents=True, exist_ok=True)
    Wl, Hl = letter
    c = canvas.Canvas(str(OUT / "colored_overlays.pdf"), pagesize=letter)
    for path in RB.PICTURES:
        pic = cbc.prepare(path, Wl, Hl, coarse=True)
        cbc.answer_picture(c, pic, pic["ox"], pic["oy"] - pic["dh"], pic["dw"], pic["dh"])
        c.showPage()
    c.save()


# ---------- photos ----------

def p01_hero(out):
    cv = wood_bg(51)
    crayons(cv, [(30, 1560, 14), (2050, 180, -150), (2120, 1650, 165), (40, 120, -18)])
    y = headline(cv, ["READ IT.", "COLOR IT!"], 40, [180, 180], [YELLOW, WHITE], stroke=16)
    pg = L.colored("dolch_pp", HERO_N, 1460, frac=0.55)
    put(cv, paper(pg), (W // 2 - pg.width // 2 - 120, y - 40), angle=-3)
    big = L.colored("dolch_pp", HERO_N, 2600, frac=0.55)
    pic = cbc.prepare(RB.PICTURES[HERO_N - 1], *letter, coarse=True)
    s = 2600 / 792
    cx, cy = pic["ox"] + pic["dw"] * 0.55, (792 - pic["oy"]) + pic["dh"] * 0.55
    box = tuple(int(v * s) for v in (cx - 70, cy - 70, cx + 70, cy + 70))
    L.zoom_circle(cv, big, box, (2010, 1180), 300, label="SIGHT WORD PRACTICE")
    L.save_jpg(cv.convert("RGB"), out)


def p02_benefits(out):
    left = [("Aa", "lucky", "SIGHT WORD FLUENCY", ["Dozens of high-frequency", "words read on every page"], RED),
            ("\U0001F50D", "sym", "VISUAL MATCHING", ["Find each word", "in the color key"], BLUE),
            ("\U0001F4A1", "sym", "MEMORY", ["Repetition helps", "words stick"], GREEN)]
    right = [("\U0001F3AF", "sym", "FOCUS & PATIENCE", ["Calm, steady work,", "one word at a time"], (131, 56, 236)),
             ("✎", "sym", "FINE MOTOR SKILLS", ["Coloring inside the lines", "builds hand control"], (244, 140, 50)),
             ("✓", "sym", "READING CONFIDENCE", ["A wrong color shows", "a word to read again"], RED)]
    L.p_benefits(out, skill="dolch_1", n=1, left=left, right=right,
                 banner="READ + COLOR = LEARNING THAT FEELS LIKE PLAY")


def p03_levels(out):
    cv = wood_bg(52)
    headline(cv, ["4 LEVELS, SAME PICTURE"], 50, [140], [YELLOW])
    for k, (skill, lab, col) in enumerate(LEVELS):
        im = L.page_img(L.LEVEL_PDF[skill], 8, 1180)
        x = 70 + k * 640
        put(cv, paper(im), (x, 320), angle=(-2, 1.5, -1.5, 2)[k])
        pill(cv, lab, x + im.width / 2, 1560, fill=col, size=44)
    d = ImageDraw.Draw(cv)
    t = "Dolch sight words from Pre-K to 2nd grade: every reader works at their own level"
    d.text((W / 2 - d.textlength(t, font=body(54)) / 2, 1740), t, font=body(54), fill=NAVY)
    L.save_jpg(cv.convert("RGB"), out)


def p04_pictures(out):
    cv = wood_bg(53)
    headline(cv, ["10 MYSTERY PICTURES"], 50, [150], [YELLOW])
    for k in range(10):
        im = L.colored("dolch_pp", k + 1, 1000)
        im = im.crop((0, int(im.height * 0.14), im.width, int(im.height * 0.84)))
        im = im.resize((460, int(460 * im.height / im.width)))
        col, row = k % 5, k // 5
        put(cv, paper(im), (90 + col * 505, 330 + row * 760), angle=((k % 3) - 1) * 2)
    L.save_jpg(cv.convert("RGB"), out)


def p_words(out):
    """Teacher page with the word list + an answer-key page."""
    cv = wood_bg(56)
    headline(cv, ["WORD LISTS + ANSWER KEYS"], 50, [130], [YELLOW])
    t = L.page_img(L.LEVEL_PDF["dolch_1"], 0, 1400)
    a = L.page_img(L.LEVEL_PDF["dolch_1"], 11, 1400)
    put(cv, paper(t), (250, 380), angle=-3)
    put(cv, paper(a), (1350, 380), angle=3)
    pill(cv, "EVERY WORD LISTED", 250 + t.width / 2, 1840, fill=BLUE, size=44)
    pill(cv, "4 ANSWER KEYS PER PAGE", 1350 + a.width / 2, 1840, fill=RED, size=44)
    L.save_jpg(cv.convert("RGB"), out)


def p_included(out):
    cv = wood_bg(57)
    headline(cv, ["WHAT YOU GET"], 50, [150], [YELLOW])
    d = ImageDraw.Draw(cv)
    d.rounded_rectangle([330, 330, W - 330, 1800], 50, fill=WHITE, outline=NAVY, width=8)
    n_words = sum(len(set(cbc.DOLCH[s].split())) for s, _, _ in RB.LEVELS)
    rows = [("40", "worksheets: 10 pictures x 4 levels"),
            ("4", "Dolch levels: Pre-Primer, Primer, 1st, 2nd Grade"),
            (str(n_words), "sight words practiced across the levels"),
            ("2", "paper sizes: US Letter + A4"),
            ("10", "answer keys in every PDF")]
    for k, (n, t) in enumerate(rows):
        y = 430 + k * 265
        d.ellipse([440, y, 640, y + 200], fill=(RED, BLUE, GREEN, YELLOW, RED)[k], outline=NAVY, width=6)
        f = lucky(100 if len(n) < 2 else 84 if len(n) < 3 else 70)
        d.text((540 - d.textlength(n, font=f) / 2, y + 48 + (100 - f.size) // 2), n, font=f,
               fill=WHITE if k != 3 else NAVY)
        d.text((700, y + 62), t, font=body(64), fill=NAVY)
    L.save_jpg(cv.convert("RGB"), out)


def p_uses(out):
    cv = wood_bg(58)
    crayons(cv, [(60, 1680, 10), (2000, 1700, -170)])
    headline(cv, ["PERFECT FOR"], 50, [160], [YELLOW])
    pg = L.colored("dolch_p", 3, 1300, frac=0.6)
    put(cv, paper(pg), (200, 360), angle=-4)
    d = ImageDraw.Draw(cv)
    uses = ["Literacy centers", "Morning work", "Early finishers & sub plans", "Homework & homeschool",
            "Guided reading practice", "Winter break & holiday fun"]
    for k, t in enumerate(uses):
        y = 430 + k * 205
        d.ellipse([1300, y, 1380, y + 80], fill=(RED, BLUE, YELLOW, GREEN, RED, BLUE)[k], outline=NAVY, width=5)
        d.text((1420, y + 2), t, font=body(66), fill=NAVY)
    L.save_jpg(cv.convert("RGB"), out)


def photos():
    P = L.PHOTOS
    P.mkdir(parents=True, exist_ok=True)
    for f in P.glob("*.jpg"):
        f.unlink()
    overlays()
    p01_hero(P / "01_hero.jpg")
    p02_benefits(P / "02_benefits.jpg")
    p03_levels(P / "03_four_levels.jpg")
    p04_pictures(P / "04_ten_pictures.jpg")
    L.p_pair(P / "05_pre_primer.jpg", "dolch_pp", 1, "PRE-PRIMER WORDS", 61)
    L.p_pair(P / "06_primer.jpg", "dolch_p", 7, "PRIMER WORDS", 62)
    L.p_pair(P / "07_first_grade.jpg", "dolch_1", 5, "1ST GRADE WORDS", 63)
    L.p_pair(P / "08_second_grade.jpg", "dolch_2", 2, "2ND GRADE WORDS", 64)
    p_words(P / "09_word_lists.jpg")
    p_included(P / "10_what_you_get.jpg")
    p_uses(P / "11_perfect_for.jpg")
    hero = Image.open(P / "01_hero.jpg")
    sq = hero.crop(((W - H) // 2, 0, (W + H) // 2, H))
    for s in (300, 150):
        sq.resize((s, s), Image.LANCZOS).save(OUT / f"CHECK_thumb_{s}.png")
    print(f"{len(list(P.glob('*.jpg')))} photos -> {P}")


# ---------- text ----------

TITLE = ("Color by Sight Word Worksheets, Dolch Sight Words Pre-Primer to 2nd Grade, Mystery Picture Reading "
         "Activity, Kindergarten Printable")
TAGS = ["color by sight word", "sight word worksheet", "dolch sight words", "sight word practice",
        "kindergarten reading", "1st grade reading", "2nd grade worksheet", "literacy centers", "reading worksheets",
        "homeschool reading", "sight word game", "morning work", "preschool printable"]


def description():
    n_words = sum(len(set(cbc.DOLCH[s].split())) for s, _, _ in RB.LEVELS)
    return f"""Sight word practice that kids actually want to finish! Every space in the picture holds a sight word. Kids read the word, find it in the color key and color the space with that crayon. Word by word, a cute mystery picture appears: a husky puppy, a red panda, Santa's sleigh, a red city car, polar bears and more. A color that looks wrong points to a word to read again.

4 DOLCH LEVELS, SAME 10 PICTURES
- Pre-Primer (Pre-K - Kindergarten)
- Primer (Kindergarten)
- 1st Grade
- 2nd Grade
{n_words} Dolch sight words in total. The whole class can color the same picture at their own reading level.

WHAT YOU GET
- 4 printable PDFs, one per level, each with:
  - a teacher page with tips and the full list of words practiced at that level
  - 10 color-by-sight-word worksheets (one mystery picture per page)
  - answer keys: the finished pictures with the word for every color, 4 per page
- 40 worksheets in total
- US Letter PDFs plus an A4 version of every level (zip)

KID-FRIENDLY DETAILS
- Only plain crayon colors, and each color's name is printed in the key (RED, ORANGE, BROWN, LIGHT BLUE ...)
- Color words (red, blue, yellow ...) are left out so they never clash with the key
- Words are printed big and clear; tiny parts come already colored in
- Name and date lines on every sheet
- Every word on every sheet was checked by computer against its color before the files were made

WHY KIDS LEARN WITH IT
Sight word fluency, visual matching, focus and patience, fine motor skills and reading confidence, with lots of repetition that helps words stick.

PERFECT FOR
Literacy centers, morning work, early finishers, sub plans, homework, homeschool, guided reading practice, winter break and holiday fun.

LOOKING FOR MATH TOO?
The same format is available as Color by Code Math (addition, subtraction, multiplication, division) with 10 different pictures. Search my shop for "Color by Code".

PLEASE NOTE
- This is a DIGITAL download. Nothing is shipped.
- Print at home or school on plain paper. Crayons or colored pencils work best.
- The colored pages in the photos show finished examples; the worksheets print in black and white with a colored key.
- The Dolch word lists are public domain; the pictures and worksheets are my own design.
- For use in your own classroom or home: copy as many as you need for your students. Please don't share the files, upload them to other sites or resell them."""


def text():
    OUT.mkdir(parents=True, exist_ok=True)
    assert len(TITLE) <= 140, len(TITLE)
    assert len(TAGS) == 13 and len(set(TAGS)) == 13 and all(len(t) <= 20 for t in TAGS), TAGS
    (OUT / "listing.json").write_text(json.dumps(dict(title=TITLE, tags=TAGS, description=description(),
                                                      price=PRICE), indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"title {len(TITLE)} chars -> {OUT / 'listing.json'}")


# ---------- video ----------

VIDEO = OUT / "video" / "color_by_sight_word.mp4"


def video():
    import make_video as V
    labels = [(s, lab, col) for s, lab, col in LEVELS]
    end = (("COLOR BY", "SIGHT WORD"), ["40 worksheets  ·  4 Dolch levels",
                                        "Pre-Primer · Primer · 1st Grade · 2nd Grade",
                                        "Answer keys  ·  US Letter + A4  ·  instant download"])
    scenes = [(7.2, V.coloring_scene(7.2, skill="dolch_pp", n=HERO_N, pictures=RB.PICTURES, coarse=True,
                                     title=("READ IT.", "COLOR IT!"),
                                     solved=("The picture appears when", "every word is read right"))),
              (2.8, V.levels_scene(2.8, labels=labels)),
              (2.6, V.pictures_scene(2.6, skill="dolch_pp")),
              (2.2, V.end_card(2.2, text=end))]
    V.build(scenes, VIDEO)


# ---------- Etsy ----------

def files():
    return [L.LEVEL_PDF[s] for s, _, _ in RB.LEVELS] + [RB.OUT / "Color_by_Sight_Word_All_4_Levels_A4.zip"]


def upload():
    L.files = files                      # L.upload() reads files() from its own module
    L.upload()
    if VIDEO.exists():
        import make_video as V
        V.upload(VIDEO, OUT, name="color by sight word")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    {"photos": photos, "text": text, "video": video, "upload": upload, "update": L.update}.get(
        cmd, lambda: sys.exit(__doc__))()
