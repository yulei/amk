"""Generate monochrome key legends from a local Furore font and original line art."""
import argparse
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def icons():
    # Coordinates in a 100-unit square. Mirror related legends rather than
    # approximating their proportions separately at the two panel sizes.
    def draw(*paths):
        im = Image.new("L", (400, 400))
        pen = ImageDraw.Draw(im)
        for path in paths:
            pen.line([(4*x, 4*y) for x, y in path], 255, 32, joint="curve")
        return im

    def flip(im):
        return im.transpose(Image.Transpose.FLIP_TOP_BOTTOM)

    left = [(40, 24), (14, 50), (40, 76)]
    shaft = [(14, 50), (90, 50)]
    up = draw([(49, 10), (10, 50), (33, 50), (33, 86), (67, 86),
               (67, 50), (90, 50), (50, 10), (46, 14)])
    arrow = draw(left, shaft)
    tab = draw([(8, 12), (8, 45)], [(39, 12), (22, 29), (39, 46)],
               [(22, 29), (92, 29)], [(8, 71), (78, 71)],
               [(61, 54), (78, 71), (61, 88)], [(92, 55), (92, 88)])
    enter = draw([(36, 37), (12, 61), (36, 85)], [(12, 61), (87, 61), (87, 15)])
    bend = [(61 + 27*math.cos(i*math.pi/48), 55 + 27*math.sin(i*math.pi/48))
            for i in range(-24, 25)]
    esc = draw([(35, 6), (12, 28), (35, 50)], [(11, 28), *bend, (25, 82)])
    page = draw([(13, 13), (87, 13)], [(50, 91), (50, 30)],
                [(22, 57), (50, 29), (78, 57)])
    home = draw([(14, 14), (14, 83)], [(15, 15), (84, 84)], [(12, 14), (84, 14)])
    box = [(15, 21), (85, 21), (85, 79), (15, 79), (15, 17)]
    return {
        "ESC": esc, "TAB": tab, "CAPS": flip(up), "SHIFT": up,
        "BSPC": arrow, "ENTER": enter,
        "CTRL": draw([(10, 68), (50, 28), (90, 68)]),
        "GUI": draw([(47, 10), (90, 50), (50, 90), (10, 50), (53, 10)]),
        "ALT": draw([(9, 25), (34, 25), (64, 75), (92, 75)], [(54, 25), (92, 25)]),
        "MENU": draw(*[[(12, y), (88, y)] for y in (24, 50, 76)]),
        "LEFT": arrow, "RIGHT": arrow.rotate(180), "UP": arrow.rotate(-90),
        "DOWN": arrow.rotate(90), "HOME": home, "END": flip(home),
        "PGUP": page, "PGDN": flip(page),
        "INS": draw([(12, 50), (88, 50)], [(50, 12), (50, 88)]),
        "DEL": draw([(17, 17), (83, 83)], [(17, 83), (83, 17)]),
        "PSCR": draw(box, [(30, 92), (70, 92)], [(50, 78), (50, 93)]),
        "SCRL": draw([(16, 10), (84, 10)], [(16, 90), (84, 90)],
                     [(50, 22), (50, 76)], [(28, 54), (50, 76), (72, 54)]),
        "PAUS": draw([(35, 12), (35, 88)], [(65, 12), (65, 88)]),
        "NUM": draw([(18, 43), (82, 43), (82, 88), (18, 88), (18, 39)],
                    [(31, 43), (31, 23), (39, 12), (61, 12), (69, 23), (69, 43)],
                    [(50, 56), (50, 74)]),
    }


def glyph(font, c):
    mask = Image.new("L", (400, 400))
    ImageDraw.Draw(mask).text((64, 250), c, font=font, anchor="ls", fill=255)
    return mask.point(lambda p: 255 if p >= 128 else 0, "1")


def function_key(font_path, number, size):
    # Fit individual ink boxes, ignoring side bearings. Keep a common baseline.
    gap = round(size * .04)
    for px in range(round(size * .68), 1, -1):
        font = ImageFont.truetype(font_path, px)
        parts = [glyph(font, c) for c in f"F{number}"]
        widths = [im.getbbox()[2] - im.getbbox()[0] for im in parts]
        if sum(widths) + gap * (len(parts)-1) <= size - 4:
            line = Image.new("1", (size, 400))
            x = 0
            for im, width in zip(parts, widths):
                l, _, r, _ = im.getbbox()
                line.paste(im.crop((l, 0, r, 400)), (x, 0))
                x += width + gap
            return line.crop(line.getbbox())
    raise ValueError("Could not fit function key")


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
    for n in range(1, 13):
        add(f"PREVIEW_F1 + {n-1}", function_key(path, n, size))
    art = icons()
    side = round(size * .88)
    for name, im in art.items():
        im = im.resize((side, side), Image.Resampling.LANCZOS)
        im = im.point(lambda p: 255 if p >= 128 else 0, "1")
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
