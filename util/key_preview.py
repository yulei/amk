"""Generate monochrome key legends from a local Furore font and original line art."""
import argparse
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def icons(size):
    # Work in pixel-edge coordinates. Snap vertices before filling spans at
    # pixel centres. Neither panel uses a resampled bitmap from the other.
    # Open strokes, multi-stroke details and enclosed outlines, in pixels.
    side, primary, stroke, border = (44, 8, 6, 4) if size == 60 else (96, 16, 12, 9)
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
                im.putpixel((x, y), mid-border <= radius < mid)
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

    # A filled triangular head, with a flat base perpendicular to the shaft.
    # The coordinates run from the tip towards the tail in local units.
    def arrow_shape(im, tip, direction, length, head=20, width=8):
        dx, dy = direction
        norm = math.hypot(dx, dy)
        dx, dy = dx/norm, dy/norm
        wing = round(head * .65)
        w = width / 2
        outline = [(0, 0), (head, -wing), (head, -w), (length, -w),
                   (length, w), (head, w), (head, wing)]
        return poly(im, [(tip[0]+x*dx-y*dy, tip[1]+x*dy+y*dx)
                         for x, y in outline])

    esc = ring()
    esc.paste(0, (0, 0, mid, mid))
    arrow_shape(esc, (0, 0), (1, 1), 35, head=17, width=6)
    # Match the cursor head's 2:3 half-width to height ratio. Offset the
    # parallel diagonals along their normal, then mirror each scanline.
    shift = blank()
    radius, shaft = (20, 9) if size == 60 else (44, 20)
    shoulder = 3 * radius // 2
    inset = round(border * math.hypot(3, 2) / 3)
    for y in range(shoulder):
        edge = (y+1) * 2 / 3
        outer = round(edge)
        shift.paste(1, (mid-outer, y, mid+outer, y+1))
        inner = outer - inset
        if inner > 0 and y < shoulder-border:
            shift.paste(0, (mid-inner, y, mid+inner, y+1))
    shift.paste(1, (mid-shaft, shoulder, mid+shaft, side))
    shift.paste(0, (mid-shaft+border, shoulder-border, mid+shaft-border, side-border))

    # Simple open strokes match cursor shafts. Dense marks and nested
    # outlines use lighter strokes to keep their counters open.
    diagonal = round(primary * math.sqrt(2))

    # Mirror the chevron about the gap between the centre pixels. At 45
    # degrees a vertical scan spans sqrt(2) times the perpendicular width.
    ctrl = blank()
    for x in range(mid):
        top = mid - 1 - x
        bottom = min(top + diagonal, mid + x + 1)
        for col in (x, side-1-x):
            ctrl.paste(1, (col, top, col+1, bottom))

    gui = blank()
    radius = snap(17)
    inset = round(stroke * math.hypot(radius, mid) / mid)
    for y in range(mid):
        reach = round((y+1) * radius / mid)
        for row in (y, side-1-y):
            gui.paste(1, (mid-reach, row, mid+reach, row+1))
            if reach > inset:
                gui.paste(0, (mid-reach+inset, row, mid+reach-inset, row+1))

    # Offset the ramp edges perpendicular to the slope, then join the flats.
    alt = blank()
    rise, run = snap(24), snap(18)
    low, high = mid+rise//2, mid-rise//2
    start = mid-run//2
    r = primary//2
    ramp_half = round(r * math.hypot(rise, run) / rise)
    for y in range(high-r, low+r):
        offset = round((low-y-.5)*run/rise)
        left = 0 if y >= low-r else start + offset - ramp_half
        right = side if y < high+r else start + offset + ramp_half
        alt.paste(1, (left, y, right, y+1))
    alt.paste(1, (snap(33), low-r, side, low+r))
    menu = blank()
    for y in (10, 24, 38):
        bar(menu, 4, 44, y)

    arrow = arrow_shape(blank(), (0, 24), (1, 0), 48)
    # Draw both legs with the same integer width, even when the bend
    # falls between grid points on the small panel.
    def return_key(y, end, top):
        im = arrow_shape(blank(), (0, y), (1, 0), end)
        bottom = snap(y)+primary//2
        im.paste(1, (snap(20), bottom-primary, snap(end), bottom))
        im.paste(1, (snap(end)-primary, snap(top), snap(end), bottom))
        return im

    enter = return_key(33, 48, 10)
    kp_enter = return_key(35, 36, 0)
    tab = arrow_shape(blank(), (10, 12), (1, 0), 38, head=16, width=6)
    stem(tab, 3, 1, 23)
    tab.paste(tab.rotate(180).crop((0, mid, side, side)), (0, mid))

    home = arrow_shape(blank(), (4, 4), (1, 1), 53)
    page = arrow_shape(blank(), (24, 0), (0, 1), 48, head=18)
    # Match the actual rasterized head span, including pixel rounding.
    left, _, right, _ = page.getbbox()
    for y in (26, 38):
        page.paste(1, (left, snap(y)-half, right, snap(y)+half))
    delete = poly(blank(), [(0, 8), (32, 8), (48, 24), (32, 40), (0, 40)])
    poly(delete, [(5, 13), (30, 13), (41, 24), (30, 35), (5, 35)], 0)
    mark = cross(19, 6, 3)
    delete.paste(1, mask=mark)

    printer = blank()
    y, foot = snap(18), snap(45)
    printer.paste(1, (0, y, side, foot))
    printer.paste(0, (border, y+border, side-border, foot-border))
    poly(printer, [(13, 32), (13, 10), (20, 3), (35, 3), (35, 32)])
    poly(printer, [(18, 27), (18, 12), (22, 8), (30, 8), (30, 27)], 0)
    scroll = blank()
    scroll.paste(1, (0, 0, side, side))
    scroll.paste(0, (border, border, side-border, side-border))
    arrow_shape(scroll, (24, 30), (0, -1), 20, head=14, width=6)
    scroll.paste(1, (snap(10), snap(35), snap(38), snap(35)+border))
    pause = ring()
    poly(pause, [(3, 21), (17, 21), (24, 30), (31, 21), (45, 21),
                 (45, 26), (34, 26), (24, 39), (14, 26), (3, 26)])

    # Isolated math symbols need more stroke weight and less overall span.
    reach, weight = (15, 4) if size == 60 else (33, 9)
    minus = blank()
    minus.paste(1, (mid-reach, mid-weight, mid+reach, mid+weight))
    plus = minus.copy()
    plus.paste(1, (mid-weight, mid-reach, mid+weight, mid+reach))
    divide = minus.copy()
    for y in (mid-reach, mid+reach-2*weight):
        divide.paste(1, (mid-weight, y, mid+weight, y+2*weight))
    return {
        "ESC": esc, "TAB": tab, "CAPS": flip(shift), "SHIFT": shift,
        "BSPC": arrow, "ENTER": enter, "CTRL": ctrl, "GUI": gui,
        "ALT": alt, "MENU": menu, "LEFT": arrow, "RIGHT": arrow.rotate(180),
        "UP": arrow.rotate(-90), "DOWN": arrow.rotate(90),
        "HOME": home, "END": home.rotate(180), "PGUP": page, "PGDN": flip(page),
        "INS": flip(ctrl), "DEL": delete, "PSCR": printer, "SCRL": scroll,
        "PAUS": pause, "NUM": flip(shift), "KP_ENTER": kp_enter,
        "DIVIDE": divide, "MULTIPLY": cross(24, 13, 6), "MINUS": minus, "PLUS": plus,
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
