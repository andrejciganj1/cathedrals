"""Paints the Protestant church's Ten Commandments board (tools/blender/protestant_board.py). Needs numpy and Pillow;
the letters are EB Garamond (SIL OFL 1.1), the pinned original of fonts/LOCK.json's "humanist"."""
import io
import json

import protestant_board as pb

VERSION = 1
GROUND = (26, 24, 24)
GOLD = (206, 164, 82)
FRAME = (120, 88, 40)


def _font_bytes():
    import fonts
    lock = json.loads((fonts.ROOT / "fonts" / "LOCK.json").read_text())["fonts"]["humanist"]
    return fonts.fetch(lock["source_url"], lock["source_sha256"])


def board(np):
    from PIL import Image, ImageDraw, ImageFont
    ss = 2
    w, h = (v * ss for v in pb.SIZE)
    img = Image.new("RGB", (w, h), GROUND)
    d = ImageDraw.Draw(img)
    data = _font_bytes()
    face = lambda px, wght=500: _face(ImageFont, data, px * ss, wght)
    for t, lines in enumerate(pb.TABLETS):
        x0, x1 = (36 + t * 488) * ss, (36 + t * 488 + 464) * ss
        y0, y1, r = 40 * ss, 992 * ss, (x1 - x0) // 2
        for inset, col in ((0, FRAME), (8 * ss, GROUND), (14 * ss, GOLD), (17 * ss, GROUND)):
            d.pieslice([x0 + inset, y0 + inset, x1 - inset, y0 + 2 * r - inset], 180, 360, fill=col)
            d.rectangle([x0 + inset, y0 + r, x1 - inset, y1 - inset], fill=col)
        xm = (x0 + x1) // 2
        f = face(46)
        d.text((xm, y0 + 104 * ss), pb.HEADING if t == 0 else "\u2767", font=f, fill=GOLD, anchor="mm")
        body, num = face(38), face(40, 700)
        blocks = []
        for n, text in lines:
            rows, row = [], ""
            for word in text.split():
                if d.textlength(row + " " + word, font=body) > (x1 - x0) - 84 * ss and row:
                    rows.append(row)
                    row = word
                else:
                    row = (row + " " + word).strip()
            blocks.append((n, rows + [row]))
        lh = 41 * ss
        total = sum(len(r_) + 1 for _, r_ in blocks) * lh
        top = y0 + 160 * ss
        gap = (y1 - 40 * ss - top - total) / (len(blocks) - 1)
        y = top
        for n, rows in blocks:
            d.text((xm, y + lh / 2), n, font=num, fill=GOLD, anchor="mm")
            y += lh
            for row in rows:
                d.text((xm, y + lh / 2), row, font=body, fill=GOLD, anchor="mm")
                y += lh
            y += gap
    img = img.resize(pb.SIZE, Image.LANCZOS)
    a = np.asarray(img, dtype=np.float64)
    rng = np.random.default_rng(61)
    n = np.asarray(Image.fromarray((rng.random((64, 64)) * 255).astype(np.uint8)).resize(pb.SIZE, Image.BICUBIC), dtype=np.float64) / 255
    return a * (0.93 + 0.14 * n[..., None])


def _face(ImageFont, data, px, wght):
    f = ImageFont.truetype(io.BytesIO(data), px)
    try:
        f.set_variation_by_axes([wght])
    except OSError:
        pass
    return f
