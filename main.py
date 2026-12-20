#!/usr/bin/env python3
"""Caught Red-Handed: The Guilty Cat (v4).

A grey tabby caught next to a spilled coffee, mopping the puddle with its
own tail while whistling and looking the other way: "I'M HELPING."
Pure-stdlib PNG rendering (zlib/struct), drawn at 2x and box-downsampled
for smooth edges. Output: $MAKEFUN_OUTPUT_DIR/entry.png, else
/output/entry.png when writable, else ./entry.png.
"""
import math
import os
import struct
import zlib

SS = 2                 # supersampling factor
W = H = 1024 * SS      # internal canvas

# Palette
WALL = (196, 222, 205)
WALL_D = (172, 204, 186)
FLOOR = (196, 141, 92)
FLOOR_D = (170, 116, 70)
FLOOR_L = (214, 162, 112)
CREAM = (250, 243, 226)
INK = (43, 38, 48)
COFFEE = (94, 52, 28)
COFFEE_L = (140, 86, 46)
CUP = (214, 69, 58)
CUP_D = (168, 44, 40)
CAT = (138, 152, 168)
CAT_D = (96, 110, 130)
CAT_L = (196, 206, 218)
PINK = (240, 150, 160)
YELLOW = (250, 199, 84)
WHITE = (255, 255, 255)

px = bytearray(W * H * 3)


def set_px(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i:i + 3] = bytes(c)


def rect(x0, y0, x1, y1, c):
    x0, y0 = max(0, int(x0)), max(0, int(y0))
    x1, y1 = min(W - 1, int(x1)), min(H - 1, int(y1))
    row = bytes(c) * (x1 - x0 + 1)
    for y in range(y0, y1 + 1):
        i = (y * W + x0) * 3
        px[i:i + len(row)] = row


def ellipse(cx, cy, rx, ry, c):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        rect(cx - dx, y, cx + dx, y, c)


def circle(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def poly(points, c):
    ys = [p[1] for p in points]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            rect(xs[i], y, xs[i + 1], y, c)


def thick_line(x1, y1, x2, y2, w, c):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1)))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, c)


def polyline(points, w, c):
    for a, b in zip(points, points[1:]):
        thick_line(a[0], a[1], b[0], b[1], w, c)


def bezier(p0, p1, p2, p3, w, c, taper=1.0):
    steps = 90
    for i in range(steps + 1):
        t = i / steps
        mt = 1 - t
        x = mt**3 * p0[0] + 3 * mt * mt * t * p1[0] + 3 * mt * t * t * p2[0] + t**3 * p3[0]
        y = mt**3 * p0[1] + 3 * mt * mt * t * p1[1] + 3 * mt * t * t * p2[1] + t**3 * p3[1]
        circle(x, y, (w / 2) * (1 - t + t * taper), c)


def rrect(x0, y0, x1, y1, r, c):
    rect(x0 + r, y0, x1 - r, y1, c)
    rect(x0, y0 + r, x1, y1 - r, c)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, c)


def S(v):
    """Scale a 1024-space value to internal canvas."""
    return v * SS


# 5x7 bitmap font for the letters we need
FONT = {
    "I": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
    "'": ["..#..", "..#..", ".#...", ".....", ".....", ".....", "....."],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "G": [".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."],
    ".": [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
    " ": ["....."] * 7,
}


def text_width(s, scale):
    return len(s) * 6 * scale - scale


def draw_text(s, cx, cy, scale, c):
    x = cx - text_width(s, scale) / 2
    y = cy - 7 * scale / 2
    for ch in s:
        glyph = FONT[ch]
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "#":
                    rect(x + gx * scale, y + gy * scale,
                         x + (gx + 1) * scale - 1, y + (gy + 1) * scale - 1, c)
        x += 6 * scale


def paw_print(cx, cy, size, angle, c):
    ca, sa = math.cos(angle), math.sin(angle)
    def rot(dx, dy):
        return cx + dx * ca - dy * sa, cy + dx * sa + dy * ca
    x, y = rot(0, size * 0.25)
    ellipse(x, y, size * 0.62, size * 0.5, c)
    for dx, dy in ((-0.62, -0.45), (-0.22, -0.72), (0.22, -0.72), (0.62, -0.45)):
        x, y = rot(dx * size, dy * size)
        ellipse(x, y, size * 0.24, size * 0.32, c)


def draw():
    # --- room: wall + floor ---
    rect(0, 0, W - 1, S(640), WALL)
    for i in range(6):  # soft wall stripes
        rect(S(i * 190), 0, S(i * 190 + 70), S(640), WALL_D)
    rect(0, S(640), W - 1, H - 1, FLOOR)
    rect(0, S(628), W - 1, S(652), CREAM)  # baseboard
    for i, y in enumerate((700, 770, 850, 945)):  # floor planks
        rect(0, S(y), W - 1, S(y + 6), FLOOR_D)
        rect(0, S(y + 6), W - 1, S(y + 12), FLOOR_L)
    for x, y in ((180, 700), (620, 770), (330, 850), (800, 945), (90, 945)):
        rect(S(x), S(y), S(x + 6), S(y + 70), FLOOR_D)

    # framed picture on the wall (a fish, obviously innocent)
    rrect(S(96), S(210), S(300), S(380), S(14), INK)
    rrect(S(112), S(226), S(284), S(364), S(8), CREAM)
    ellipse(S(190), S(295), S(52), S(30), YELLOW)
    poly([(S(232), S(295)), (S(268), S(268)), (S(268), S(322))], YELLOW)
    circle(S(168), S(286), S(6), INK)

    # --- coffee puddle (foreground) ---
    for cx, cy, rx, ry in ((430, 880, 300, 78), (300, 905, 190, 58),
                            (580, 905, 200, 55), (450, 845, 210, 52),
                            (700, 862, 110, 34), (215, 862, 95, 30)):
        ellipse(S(cx), S(cy), S(rx), S(ry), COFFEE)
    for cx, cy, rx, ry in ((400, 872, 170, 40), (560, 898, 120, 28)):
        ellipse(S(cx), S(cy), S(rx), S(ry), COFFEE_L)
    ellipse(S(330), S(862), S(46), S(10), (196, 140, 92))  # shine

    # paw prints: the evidence trail, puddle -> cat
    paw_print(S(660), S(820), S(26), -0.5, COFFEE)
    paw_print(S(725), S(858), S(24), -0.2, COFFEE)

    # --- tipped red cup, still dripping ---
    # body lying on its side, mouth facing right toward the puddle
    poly([(S(120), S(760)), (S(285), S(800)), (S(285), S(905)), (S(120), S(930))], CUP)
    poly([(S(120), S(760)), (S(285), S(800)), (S(285), S(838)), (S(120), S(812))], CUP_D)
    ellipse(S(285), S(852), S(26), S(54), CUP_D)          # rim
    ellipse(S(285), S(852), S(16), S(42), COFFEE)         # coffee inside rim
    ellipse(S(120), S(845), S(20), S(86), CUP_D)          # base
    poly([(S(168), S(782)), (S(202), S(790)), (S(202), S(918)), (S(168), S(924))],
         CREAM)                                            # mug stripe
    # handle: mug loop at the base end, sticking out sideways as it lies
    bezier((S(152), S(792)), (S(48), S(798)), (S(48), S(888)), (S(152), S(902)),
           S(24), CUP)
    bezier((S(152), S(792)), (S(48), S(798)), (S(48), S(888)), (S(152), S(902)),
           S(9), CUP_D)
    ellipse(S(120), S(845), S(20), S(86), CUP_D)          # base over the joins
    # drip from rim into puddle
    thick_line(S(300), S(880), S(330), S(918), S(10), COFFEE)
    circle(S(338), S(928), S(9), COFFEE)
    # steam curls rising off the fresh spill
    for x0 in (395, 470):
        bezier((S(x0), S(812)), (S(x0 - 24), S(768)), (S(x0 + 24), S(736)),
               (S(x0), S(690)), S(9), (255, 255, 255))

    # --- the cat: grey tabby, sitting right of the puddle ---
    # (the mopping tail is drawn last, in front, so the gag reads clearly)
    # body
    ellipse(S(715), S(720), S(150), S(185), CAT)
    ellipse(S(700), S(770), S(95), S(125), CAT_L)          # belly
    # haunch + back paw
    ellipse(S(825), S(845), S(78), S(58), CAT)
    ellipse(S(862), S(888), S(52), S(26), CAT_L)
    for dx in (-18, 4, 26):
        thick_line(S(862 + dx), S(872), S(862 + dx), S(892), S(5), CAT_D)
    # front legs
    rrect(S(625), S(760), S(678), S(905), S(26), CAT)
    ellipse(S(650), S(908), S(38), S(20), CAT_L)
    # raised "who, me?" paw (left, waving innocence)
    bezier((S(610), S(640)), (S(520), S(610)), (S(492), S(545)), (S(505), S(478)),
           S(52), CAT, taper=0.8)
    circle(S(508), S(468), S(40), CAT_L)
    for dx, dy in ((-24, -34), (0, -42), (24, -34)):
        circle(S(508 + dx), S(468 + dy), S(13), PINK)
    ellipse(S(508), S(474), S(18), S(14), PINK)

    # head
    # ears
    poly([(S(600), S(430)), (S(575), S(300)), (S(680), S(368))], CAT)
    poly([(S(828), S(430)), (S(855), S(300)), (S(750), S(368))], CAT)
    poly([(S(608), S(405)), (S(596), S(332)), (S(656), S(374))], PINK)
    poly([(S(820), S(405)), (S(834), S(332)), (S(774), S(374))], PINK)
    circle(S(715), S(470), S(152), CAT)
    # forehead stripes
    for dx, ln in ((-52, 44), (0, 56), (52, 44)):
        thick_line(S(715 + dx), S(330), S(715 + dx), S(330 + ln), S(15), CAT_D)
    # cheek stripes
    for sgn in (-1, 1):
        thick_line(S(715 + sgn * 128), S(500), S(715 + sgn * 92), S(512), S(12), CAT_D)
        thick_line(S(715 + sgn * 122), S(545), S(715 + sgn * 90), S(550), S(12), CAT_D)
    # muzzle
    ellipse(S(715), S(545), S(82), S(56), CAT_L)
    # eyes: looking FAR away to the left (not at the coffee, never at the coffee)
    for ex in (655, 775):
        ellipse(S(ex), S(465), S(34), S(40), WHITE)
        circle(S(ex - 17), S(458), S(15), INK)             # pupils darted left-up
        circle(S(ex - 22), S(452), S(5), WHITE)
        # raised innocent brows
        bezier((S(ex - 36), S(408)), (S(ex - 12), S(392)), (S(ex + 16), S(392)),
               (S(ex + 36), S(406)), S(10), CAT_D)
    # nose + whistling mouth (small "o", mid-tune)
    poly([(S(700), S(522)), (S(730), S(522)), (S(715), S(540))], PINK)
    circle(S(748), S(566), S(17), INK)
    circle(S(748), S(566), S(9), (120, 60, 66))
    # whiskers
    for sgn in (-1, 1):
        for dy, tilt in ((-8, -14), (8, 2), (24, 18)):
            thick_line(S(715 + sgn * 62), S(538 + dy),
                       S(715 + sgn * 168), S(538 + dy + tilt), S(5), WHITE)
    # musical notes drifting from the whistle
    for nx, ny, sc in ((832, 538, 1.0), (892, 476, 0.8), (916, 402, 0.62)):
        ellipse(S(nx), S(ny), S(17 * sc), S(13 * sc), INK)
        rect(S(nx + 13 * sc), S(ny - 52 * sc), S(nx + 19 * sc), S(ny), INK)
        poly([(S(nx + 13 * sc), S(ny - 52 * sc)), (S(nx + 42 * sc), S(ny - 40 * sc)),
              (S(nx + 42 * sc), S(ny - 18 * sc)), (S(nx + 13 * sc), S(ny - 30 * sc))], INK)

    # coffee splash dots on the cat's belly (evidence!)
    for cx, cy, r in ((668, 800, 9), (706, 838, 7), (640, 852, 6), (730, 782, 5)):
        circle(S(cx), S(cy), S(r), COFFEE)

    # --- the tail, hard at work: sweeps across the floor, tip mopping ---
    tail = ((838, 792), (962, 852), (918, 972), (556, 944))

    def tail_pt(t):
        mt = 1 - t
        return (mt**3 * tail[0][0] + 3 * mt * mt * t * tail[1][0]
                + 3 * mt * t * t * tail[2][0] + t**3 * tail[3][0],
                mt**3 * tail[0][1] + 3 * mt * mt * t * tail[1][1]
                + 3 * mt * t * t * tail[2][1] + t**3 * tail[3][1])

    bezier((S(tail[0][0]), S(tail[0][1])), (S(tail[1][0]), S(tail[1][1])),
           (S(tail[2][0]), S(tail[2][1])), (S(tail[3][0]), S(tail[3][1])),
           S(58), CAT, taper=0.8)
    for t in (0.30, 0.48, 0.66, 0.82):  # bands across the tail
        x, y = tail_pt(t)
        x2, y2 = tail_pt(t + 0.01)
        dx, dy = x2 - x, y2 - y
        ln = math.hypot(dx, dy) or 1
        nx, ny = -dy / ln, dx / ln
        half = 29 * (1 - t + t * 0.8) - 3
        thick_line(S(x - nx * half), S(y - ny * half),
                   S(x + nx * half), S(y + ny * half), S(13), CAT_D)
    # mop end: soaked tip, strands splayed in the puddle, little splashes
    for dx, dy in ((-64, 0), (-38, 16), (-10, 24), (20, 20), (48, 6)):
        thick_line(S(556), S(940), S(556 + dx), S(940 + dy), S(19), COFFEE)
    circle(S(556), S(938), S(34), COFFEE)
    circle(S(550), S(928), S(21), COFFEE_L)
    for cx, cy, r in ((486, 906, 7), (520, 886, 5), (612, 898, 6), (642, 920, 5)):
        circle(S(cx), S(cy), S(r), COFFEE)

    # --- banner ---
    rrect(S(58), S(44), S(966), S(182), S(36), INK)
    draw_text("I'M HELPING.", S(512), S(116), S(11), YELLOW)


def downsample():
    out = bytearray(1024 * 1024 * 3)
    for y in range(1024):
        for x in range(1024):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * W + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += px[i]; g += px[i + 1]; b += px[i + 2]
            o = (y * 1024 + x) * 3
            n = SS * SS
            out[o] = r // n; out[o + 1] = g // n; out[o + 2] = b // n
    return bytes(out)


def write_png(path, rgb):
    raw = b"".join(b"\x00" + rgb[y * 3072:(y + 1) * 3072] for y in range(1024))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    draw()
    rgb = downsample()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    candidates = []
    if out_dir:
        candidates.append(os.path.join(out_dir, "entry.png"))
    candidates += ["/output/entry.png", "entry.png"]
    for path in candidates:
        try:
            parent = os.path.dirname(path)
            if parent:
                os.makedirs(parent, exist_ok=True)
            write_png(path, rgb)
            print(f"wrote {path}")
            return
        except OSError:
            continue
    raise SystemExit("no writable output path")


if __name__ == "__main__":
    main()
