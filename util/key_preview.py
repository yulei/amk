"""Generate monochrome key legends from a local Furore font and original line art."""
import argparse
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def icons(size):
    # One stroke for every icon, including borders, stems and diagonals.
    # Odd-sized grids put the symmetry axes through pixel centres.
    stroke = round(size / 12)
    half = stroke / 2
    mid = round(size * .375)
    side = 2 * mid + 1

    def blank():
        return Image.new("1", (side, side))

    def point(x, y):
        return round(x * mid / 24), round(y * mid / 24)

    def polygon(im, vertices, ink=1):
        edges = list(zip(vertices, vertices[1:] + vertices[:1]))
        for y in range(side):
            cuts = sorted(x1 + (y-y1)*(x2-x1)/(y2-y1)
                          for (x1, y1), (x2, y2) in edges
                          if min(y1, y2) <= y < max(y1, y2))
            for a, b in zip(cuts[::2], cuts[1::2]):
                # Resolve floating-point ties identically on mirrored edges.
                start, end = math.ceil(round(a, 8)), math.floor(round(b, 8))
                im.paste(ink, (start, y, end+1, y+1))

    def path(im, *points, closed=False):
        # Offset each edge along its unit normal. Intersect adjacent
        # offsets for mitered corners without changing the stroke width.
        points = [point(*p) for p in points]
        edges = zip(points, points[1:] + (points[:1] if closed else []))
        normals = []
        for (x, y), (u, v) in edges:
            length = math.hypot(u-x, v-y)
            normals.append(((y-v)/length, (u-x)/length))
        if not closed:
            normals = [normals[0], *normals, normals[-1]]
        left, right = [], []
        for i, (x, y) in enumerate(points):
            a, b = normals[i-1 if closed else i]
            c, d = normals[i if closed else i+1]
            scale = half / (1 + a*c + b*d)
            dx, dy = (a+c)*scale, (b+d)*scale
            left.append((x+dx, y+dy))
            right.append((x-dx, y-dy))
        if closed:
            left.append(left[0])
            right.append(right[0])
        polygon(im, left + right[::-1])
        return im

    def flip(im):
        return im.transpose(Image.Transpose.FLIP_TOP_BOTTOM)

    def ring():
        im = blank()
        for y in range(side):
            for x in range(side):
                r = math.hypot(x-mid, y-mid)
                im.putpixel((x, y), mid+.5-stroke <= r < mid+.5)
        return im

    def cross(im, x, radius):
        for sign in (-1, 1):
            path(im, (x-radius, 24-sign*radius), (x+radius, 24+sign*radius))
        return im

    # Keep a common base angle while allowing shorter heads inside frames.
    # A 5:4 rise/run repeats the same step every five pixel rows.
    wing = 4 / 5

    def head(im, tip, tail, length=16):
        x, y = point(*tip)
        u, v = point(*tail)
        # Include both corners when the base falls on pixel centres.
        scale = (length * mid / 24 + 1e-6) / math.hypot(u-x, v-y)
        dx, dy = (u-x)*scale, (v-y)*scale
        polygon(im, [(x, y), (x+dx-wing*dy, y+dy+wing*dx),
                     (x+dx+wing*dy, y+dy-wing*dx)])

        # Join a diagonal tip to the body along both pixel axes.
        if dx and dy:
            im.putpixel((x + (1 if dx > 0 else -1), y), 1)
            im.putpixel((x, y + (1 if dy > 0 else -1)), 1)

    def arrow(im, tip, tail, length=16):
        # Start the shaft inside the triangle so the tip stays sharp.
        t = length * .6 / math.dist(tip, tail)
        start = tuple(a+(b-a)*t for a, b in zip(tip, tail))
        path(im, start, tail)
        head(im, tip, tail, length)
        return im

    esc = ring()
    esc.paste(0, (0, 0, mid, mid))
    arrow(esc, (0, 0), (26, 26), 12)
    shoulder = 5 + 16 / wing
    shift = path(blank(), (24, 5), (40, shoulder), (33, shoulder), (33, 45),
                 (15, 45), (15, shoulder), (8, shoulder), closed=True)
    ctrl = path(blank(), (3, 36), (24, 15), (45, 36))
    gui = path(blank(), (24, 5), (38, 24), (24, 43), (10, 24), closed=True)
    alt = path(blank(), (0, 36), (15, 36), (33, 12), (48, 12))
    path(alt, (33, 36), (48, 36))
    menu = blank()
    for y in (10, 24, 38):
        path(menu, (4, y), (44, y))

    arrow_left = arrow(blank(), (0, 24), (48, 24))
    enter = path(blank(), (12, 33), (45, 33), (45, 10))
    head(enter, (0, 33), (45, 33))
    kp_enter = path(blank(), (12, 35), (33, 35), (33, 0))
    head(kp_enter, (0, 35), (33, 35))
    tab = arrow(blank(), (10, 12), (48, 12), 13)
    path(tab, (3, 1), (3, 23))
    lower = tab.rotate(180)
    tab.paste(lower, mask=lower)
    home = arrow(blank(), (4, 4), (44, 44))
    page = arrow(blank(), (24, 0), (24, 48), 15)
    left, _, right, _ = page.getbbox()
    for y in (26, 38):
        top = point(0, y)[1] - stroke//2
        page.paste(1, (left, top, right, top+stroke))
    delete = path(blank(), (3, 8), (29, 8), (45, 24),
                  (29, 40), (3, 40), closed=True)
    cross(delete, 19, 6)

    printer = path(blank(), (14, 20), (3, 20), (3, 43), (45, 43),
                   (45, 20), (34, 20))
    path(printer, (14, 30), (14, 12), (21, 5), (34, 5), (34, 30), closed=True)
    scroll = path(blank(), (3, 3), (45, 3), (45, 45), (3, 45), closed=True)
    arrow(scroll, (24, 30), (24, 9), 10)
    path(scroll, (10, 36), (38, 36))
    pause = ring()
    path(pause, (3, 23), (16, 23), (24, 34), (32, 23), (45, 23))

    minus = path(blank(), (8, 24), (40, 24))
    plus = path(minus.copy(), (24, 8), (24, 40))
    divide = minus.copy()
    for y in (11, 37):
        top = point(0, y)[1] - stroke//2
        x = mid - stroke//2
        divide.paste(1, (x, top, x+stroke, top+stroke))
    return {
        "ESC": esc, "TAB": tab, "CAPS": flip(shift), "SHIFT": shift,
        "BSPC": arrow_left, "ENTER": enter, "CTRL": ctrl, "GUI": gui,
        "ALT": alt, "MENU": menu, "LEFT": arrow_left, "RIGHT": arrow_left.rotate(180),
        "UP": arrow_left.rotate(-90), "DOWN": arrow_left.rotate(90),
        "HOME": home, "END": home.rotate(180), "PGUP": page, "PGDN": flip(page),
        "INS": flip(ctrl), "DEL": delete, "PSCR": printer, "SCRL": scroll,
        "PAUS": pause, "NUM": flip(shift), "KP_ENTER": kp_enter,
        "DIVIDE": divide, "MULTIPLY": cross(blank(), 24, 13), "MINUS": minus, "PLUS": plus,
        "SPACE": path(blank(), (4, 17), (4, 30), (44, 30), (44, 17)),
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


# Corrections in native 60 px pixels, relative to the cropped ink box.
# Odd widths round left when centred. Keep opposing tips mirrored about 29.5.
OPTICAL_60 = {
    "ESC": (2, 2), "SHIFT": (0, -1), "CAPS": (0, 1), "NUM": (0, 1),
    "BSPC": (2, 0), "LEFT": (2, 0), "RIGHT": (-1, 0),
    "UP": (0, 2), "DOWN": (0, -1), "HOME": (2, 2), "END": (-2, -2),
    "ENTER": (-1, -1), "KP_ENTER": (-2, -2), "ALT": (-1, -1),
    "CTRL": (0, -1), "INS": (0, 1), "DEL": (2, 0), "PSCR": (0, -1),
    "PGUP": (0, -1), "PGDN": (0, 1), "SPACE": (0, 9),
}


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
            y = mask.getbbox()[1] + shift
            if size == 60:
                # Lift the underscore off the bezel and put the tilde above midline.
                y += {"_": -6, "~": -6, "`": 3}.get(chr(code), 0)
            add(code, mask.crop(mask.getbbox()), y)
    for index, im in enumerate(function_keys(path, size)):
        add(f"PREVIEW_F1 + {index}", im)
    art = icons(size)
    for name, im in art.items():
        im = im.crop(im.getbbox())
        dx, dy = OPTICAL_60.get(name, (0, 0)) if size == 60 else (0, 0)
        if dx:
            # Asymmetric padding moves ink without changing the embedded renderer.
            padded = Image.new("1", (im.width + 2 * abs(dx), im.height))
            padded.paste(im, (2 * max(dx, 0), 0))
            im = padded
        add("PREVIEW_" + name, im, (size - im.height) // 2 + dy)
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
