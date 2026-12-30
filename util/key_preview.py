"""Generate monochrome key legends from a local Furore font and original line art."""
import argparse
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def icons(size):
    # Work in pixel-edge coordinates. Snap vertices before filling spans at
    # pixel centres. Neither panel uses a resampled bitmap from the other.
    side, stroke = (48, 6) if size == 60 else (104, 12)
    mid = side // 2
    half = stroke // 2

    def blank():
        return Image.new("1", (side, side))

    def snap(v):
        return round(v * side / 48)

    def poly(im, points, ink=1):
        points = [(snap(x), snap(y)) for x, y in points]
        edges = list(zip(points, points[1:] + points[:1]))
        for row in range(side):
            y = row + .5
            cuts = sorted(x1 + (y-y1)*(x2-x1)/(y2-y1)
                          for (x1, y1), (x2, y2) in edges
                          if min(y1, y2) <= y < max(y1, y2))
            for a, b in zip(cuts[::2], cuts[1::2]):
                # Use a consistent tie break on 45-degree edges. Rounding
                # halves to even would alternate between one and two steps.
                im.paste(ink, (int(a+.5), row, int(b+.5), row+1))
        return im

    def bar(im, x1, x2, y):
        im.paste(1, (snap(x1), snap(y)-half, snap(x2), snap(y)+half))

    def stem(im, x, y1, y2):
        im.paste(1, (snap(x)-half, snap(y1), snap(x)+half, snap(y2)))

    def flip(im):
        return im.transpose(Image.Transpose.FLIP_TOP_BOTTOM)

    def ring():
        im = blank()
        for y in range(side):
            for x in range(side):
                radius = math.hypot(x+.5-mid, y+.5-mid)
                im.putpixel((x, y), mid-stroke <= radius < mid)
        return im

    def cross(center, radius, weight):
        im = blank()
        for y in range(side):
            for x in range(side):
                dx = abs(x+.5-snap(center))
                dy = abs(y+.5-mid)
                if dx+dy <= snap(2*radius) and abs(dx-dy) < snap(weight):
                    im.putpixel((x, y), 1)
        return im

    esc = ring()
    esc.paste(0, (0, 0, mid, mid))
    poly(esc, [(0, 0), (21, 5), (15, 11), (27, 23),
               (23, 27), (11, 15), (5, 21)])
    shift = poly(blank(), [(24, 0), (48, 24), (34, 24), (34, 48),
                           (14, 48), (14, 24), (0, 24)])
    poly(shift, [(24, 8), (34, 18), (28, 18), (28, 42),
                 (20, 42), (20, 18), (14, 18)], 0)
    ctrl = poly(blank(), [(1, 33), (24, 10), (47, 33),
                          (43, 37), (24, 18), (5, 37)])
    gui = poly(blank(), [(24, 0), (41, 24), (24, 48), (7, 24)])
    poly(gui, [(24, 10), (34, 24), (24, 38), (14, 24)], 0)
    alt = poly(blank(), [(0, 34), (11, 34), (30, 9), (48, 9),
                         (48, 15), (33, 15), (14, 40), (0, 40)])
    bar(alt, 32, 48, 37)
    menu = blank()
    for y in (10, 24, 38):
        bar(menu, 1, 47, y)

    def left(y, end):
        im = poly(blank(), [(0, y), (19, y-12), (19, y-5),
                            (11, y), (19, y+5), (19, y+12)])
        bar(im, 7, end, y)
        return im

    arrow = left(24, 48)
    enter = left(33, 48)
    stem(enter, 45, 12, 36)
    kp_enter = left(36, 39)
    stem(kp_enter, 36, 0, 39)
    tab = poly(blank(), [(10, 12), (26, 1), (26, 8), (20, 12),
                         (26, 16), (26, 23)])
    stem(tab, 3, 1, 23)
    bar(tab, 16, 48, 12)
    tab.paste(tab.rotate(180).crop((0, mid, side, side)), (0, mid))

    home = poly(blank(), [(2, 2), (28, 9), (23, 14), (16, 12),
                          (47, 43), (43, 47), (12, 16), (14, 23), (9, 28)])
    page = poly(blank(), [(24, 0), (39, 21), (31, 21),
                          (24, 11), (17, 21), (9, 21)])
    stem(page, 24, 8, 48)
    for y in (27, 38):
        bar(page, 10, 38, y)
    delete = poly(blank(), [(0, 8), (32, 8), (48, 24), (32, 40), (0, 40)])
    poly(delete, [(5, 13), (30, 13), (41, 24), (30, 35), (5, 35)], 0)
    mark = cross(19, 6, 3)
    delete.paste(1, mask=mark)

    printer = poly(blank(), [(0, 18), (13, 18), (13, 10), (20, 3),
                             (35, 3), (35, 18), (48, 18), (48, 45), (0, 45)])
    poly(printer, [(6, 24), (13, 24), (13, 32), (35, 32), (35, 24),
                   (42, 24), (42, 39), (6, 39)], 0)
    poly(printer, [(19, 13), (23, 9), (29, 9), (29, 27), (19, 27)], 0)
    scroll = blank()
    scroll.paste(1, (0, 0, side, side))
    scroll.paste(0, (stroke, stroke, side-stroke, side-stroke))
    poly(scroll, [(21, 10), (27, 10), (27, 22), (38, 22),
                  (24, 33), (10, 22), (21, 22)])
    scroll.paste(1, (snap(9), snap(36), snap(39), snap(40)))
    pause = ring()
    poly(pause, [(3, 21), (17, 21), (24, 30), (31, 21), (45, 21),
                 (45, 26), (34, 26), (24, 39), (14, 26), (3, 26)])

    plus = blank()
    bar(plus, 2, 46, 24)
    minus = plus.copy()
    stem(plus, 24, 2, 46)
    divide = minus.copy()
    for y in (10, 38):
        divide.paste(1, (snap(20), snap(y-4), snap(28), snap(y+4)))
    return {
        "ESC": esc, "TAB": tab, "CAPS": flip(shift), "SHIFT": shift,
        "BSPC": arrow, "ENTER": enter, "CTRL": ctrl, "GUI": gui,
        "ALT": alt, "MENU": menu, "LEFT": arrow, "RIGHT": arrow.rotate(180),
        "UP": arrow.rotate(-90), "DOWN": arrow.rotate(90),
        "HOME": home, "END": home.rotate(180), "PGUP": page, "PGDN": flip(page),
        "INS": flip(ctrl), "DEL": delete, "PSCR": printer, "SCRL": scroll,
        "PAUS": pause, "NUM": flip(shift), "KP_ENTER": kp_enter,
        "DIVIDE": divide, "MULTIPLY": cross(24, 18, 4), "MINUS": minus, "PLUS": plus,
    }


def glyph(font, c):
    mask = Image.new("L", (400, 400))
    ImageDraw.Draw(mask).text((64, 250), c, font=font, anchor="ls", fill=255)
    return mask.point(lambda p: 255 if p >= 128 else 0, "1")


def function_keys(path, size):
    # One font size and baseline per panel, including the three-character keys.
    px, gap = (35, 2) if size == 60 else (77, 4)
    font = ImageFont.truetype(path, px)
    parts = {}
    for c in "F0123456789":
        mask = glyph(font, c)
        parts[c] = mask.crop(mask.getbbox())
    height = parts["F"].height
    for number in range(1, 13):
        label = f"F{number}"
        width = sum(parts[c].width for c in label) + gap * (len(label)-1)
        line = Image.new("1", (width, height))
        x = 0
        for c in label:
            part = parts[c]
            if part.height != height:
                raise ValueError(f"Inconsistent Furore cap height for {c}")
            line.paste(part, (x, 0))
            x += part.width + gap
        yield line


def generate(path, size, output):
    font = ImageFont.truetype(path, 58 if size == 60 else 124)
    if font.getname()[0].lower() != "furore":
        raise ValueError("Expected Furore Regular")
    ref = glyph(font, "H").getbbox()
    shift = size // 2 - (ref[1] + ref[3] - 1) // 2
    bits = bytearray()
    rows = []

    def add(label, im, y=None):
        w, h = im.size
        if y is None:
            y = (size - h) // 2
        if w > size or y < 0 or y+h > size or not im.getbbox():
            raise ValueError(f"Glyph does not fit: {label}")
        rows.append(f"    [{label}] = {{{len(bits)}, {w}, {h}, {y}}},")
        bits.extend(im.tobytes())

    for code in range(33, 127):
        if not chr(code).islower():
            mask = glyph(font, chr(code))
            add(code, mask.crop(mask.getbbox()), mask.getbbox()[1] + shift)
    for index, im in enumerate(function_keys(path, size)):
        add(f"PREVIEW_F1 + {index}", im)
    art = icons(size)
    for name, im in art.items():
        add("PREVIEW_" + name, im.crop(im.getbbox()))
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="ascii") as out:
        print("enum { PREVIEW_F1 = 127, PREVIEW_ESC = 139,", file=out)
        for name in list(art)[1:]:
            print(f"    PREVIEW_{name},", file=out)
        print("};", file=out)
        print("static const struct { uint32_t offset; uint8_t w, h, y; } preview_table[] = {", file=out)
        print(*rows, sep="\n", file=out)
        print("};\nstatic const uint8_t preview_data[] = {", file=out)
        for start in range(0, len(bits), 24):
            print("    " + ",".join(map(str, bits[start:start+24])) + ",", file=out)
        print("};", file=out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("font")
    parser.add_argument("size", type=int, choices=(60, 128))
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    generate(args.font, args.size, args.output)
