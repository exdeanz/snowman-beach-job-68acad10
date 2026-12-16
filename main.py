#!/usr/bin/env python3
"""Snowman on His First Beach Job: The Melting Ice Cream Seller.

A single original square picture, drawn procedurally with the Python
standard library only (zlib + struct for the PNG writer). No third-party
imports, no external files, no system fonts: the lettering is a built-in
5x7 bitmap font.

The gag, in one glance: a snowman in a striped apron and a little paper
hat sells ice cream from a beach cart under a blazing sun. He is melting
-- a puddle spreads at his base, his carrot nose wilts, one stick arm
sags, drips slide off his hat and his chest -- while he grins bravely,
chin up, holding a cone out with pride. A small DAY 1 badge on the
apron sharpens the first-day joke.

Run:  python3 main.py
Writes MAKEFUN_OUTPUT_DIR/entry.png (default "."), exactly 1024x1024,
deterministic: two runs are byte-identical.
"""

import math
import os
import struct
import zlib

SIZE = 1024

COLOURS = {
    "sky_hi": (142, 208, 232),
    "sky_lo": (217, 242, 247),
    "sun": (255, 217, 61),
    "ray": (255, 205, 40),
    "sea_hi": (55, 182, 206),
    "sea_lo": (30, 143, 168),
    "sand_hi": (244, 216, 154),
    "sand_lo": (235, 203, 133),
    "sand_dot": (222, 186, 112),
    "snow": (255, 255, 255),
    "shade": (214, 234, 248),
    "ink": (43, 43, 43),
    "carrot": (249, 122, 31),
    "carrot_dark": (214, 92, 18),
    "cheek": (255, 150, 150),
    "red": (230, 57, 70),
    "teal": (42, 157, 143),
    "teal_dark": (31, 120, 110),
    "teal_light": (90, 190, 178),
    "water": (191, 227, 242),
    "water_edge": (143, 200, 224),
    "stick": (122, 74, 33),
    "tan": (232, 190, 130),
    "pink": (255, 170, 205),
    "mint": (150, 230, 200),
    "choc": (150, 100, 70),
    "blue": (60, 140, 220),
    "orange": (255, 140, 90),
    "grey": (200, 200, 200),
}

GLYPHS = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
}


class Pic:
    """A 1024x1024 RGB canvas with small vector-ish drawing helpers."""

    def __init__(self):
        self.buf = bytearray(SIZE * SIZE * 3)

    def dot(self, x, y, name):
        if 0 <= x < SIZE and 0 <= y < SIZE:
            i = (y * SIZE + x) * 3
            c = COLOURS[name]
            self.buf[i], self.buf[i + 1], self.buf[i + 2] = c

    def bar(self, x0, x1, y, name):
        if y < 0 or y >= SIZE:
            return
        x0 = max(0, x0)
        x1 = min(SIZE - 1, x1)
        c = COLOURS[name]
        i = (y * SIZE + x0) * 3
        for _ in range(x0, x1 + 1):
            self.buf[i], self.buf[i + 1], self.buf[i + 2] = c
            i += 3

    def box(self, x0, y0, x1, y1, name):
        for y in range(max(0, y0), min(SIZE - 1, y1) + 1):
            self.bar(x0, x1, y, name)

    def ball(self, cx, cy, r, name):
        r2 = r * r
        for y in range(cy - r, cy + r + 1):
            dy = y - cy
            dx = int(math.sqrt(max(0, r2 - dy * dy)))
            self.bar(cx - dx, cx + dx, y, name)

    def oval(self, cx, cy, rx, ry, name):
        for y in range(cy - ry, cy + ry + 1):
            dy = (y - cy) / ry
            dx = int(rx * math.sqrt(max(0.0, 1.0 - dy * dy)))
            self.bar(cx - dx, cx + dx, y, name)

    def gon(self, pts, name):
        ys = [p[1] for p in pts]
        for y in range(max(0, min(ys)), min(SIZE - 1, max(ys)) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) / (y1 - y0) * (x1 - x0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.bar(int(math.ceil(xs[i])), int(math.floor(xs[i + 1])), y, name)

    def stroke(self, x0, y0, x1, y1, w, name):
        steps = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        r = max(1, w // 2)
        for i in range(steps + 1):
            t = i / steps
            self.ball(int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t), r, name)

    def bend(self, cx, cy, r, a0, a1, w, name):
        steps = max(8, int(abs(a1 - a0) * r / 6))
        prev = None
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            p = (int(cx + r * math.cos(a)), int(cy + r * math.sin(a)))
            if prev is not None:
                self.stroke(prev[0], prev[1], p[0], p[1], w, name)
            prev = p

    def label(self, s, x, y, scale, name):
        cx = x
        for ch in s:
            g = GLYPHS.get(ch, GLYPHS[" "])
            for row in range(7):
                for col in range(5):
                    if g[row][col] == "1":
                        self.box(cx + col * scale, y + row * scale,
                                 cx + col * scale + scale - 1,
                                 y + row * scale + scale - 1, name)
            cx += 6 * scale

    def label_w(self, s, scale):
        return len(s) * 6 * scale - scale

    def png_bytes(self):
        raw = bytearray()
        for y in range(SIZE):
            raw.append(0)
            raw.extend(self.buf[y * SIZE * 3:(y + 1) * SIZE * 3])

        def chunk(typ, data):
            out = struct.pack(">I", len(data)) + typ + data
            return out + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)

        data = b"\x89PNG\r\n\x1a\n"
        data += chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
        data += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        data += chunk(b"IEND", b"")
        return data


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


# ------------------------------------------------------------------ backdrop
def paint_backdrop(p):
    for y in range(0, 331):
        t = y / 330.0
        c = mix(COLOURS["sky_hi"], COLOURS["sky_lo"], t)
        i = (y * SIZE) * 3
        for x in range(SIZE):
            p.buf[i], p.buf[i + 1], p.buf[i + 2] = c
            i += 3
    for y in range(330, 471):
        t = (y - 330) / 140.0
        c = mix(COLOURS["sea_hi"], COLOURS["sea_lo"], t)
        i = (y * SIZE) * 3
        for x in range(SIZE):
            p.buf[i], p.buf[i + 1], p.buf[i + 2] = c
            i += 3
    for y in range(470, SIZE):
        t = (y - 470) / 554.0
        c = mix(COLOURS["sand_hi"], COLOURS["sand_lo"], t)
        i = (y * SIZE) * 3
        for x in range(SIZE):
            p.buf[i], p.buf[i + 1], p.buf[i + 2] = c
            i += 3


def paint_sun(p):
    for k in range(12):
        a = math.radians(k * 30)
        p.stroke(int(140 + 96 * math.cos(a)), int(125 + 96 * math.sin(a)),
                 int(140 + 128 * math.cos(a)), int(125 + 128 * math.sin(a)),
                 9, "ray")
    p.ball(140, 125, 80, "sun")
    p.ball(118, 112, 6, "ink")
    p.ball(162, 112, 6, "ink")
    p.bend(140, 118, 34, 25, 155, 6, "ink")


def paint_cloud(p, cx, cy, s):
    p.ball(cx, cy, int(34 * s), "snow")
    p.ball(cx - int(34 * s), cy + int(8 * s), int(24 * s), "snow")
    p.ball(cx + int(34 * s), cy + int(8 * s), int(26 * s), "snow")
    p.ball(cx, cy + int(10 * s), int(28 * s), "snow")


def paint_gull(p, cx, cy, s):
    p.bend(cx - int(14 * s), cy, int(14 * s), 200, 340, 5, "ink")
    p.bend(cx + int(14 * s), cy, int(14 * s), 200, 340, 5, "ink")


def paint_waves(p):
    # small flat wave caps, kept inside the sea band
    for (wx, wy, wr) in ((170, 372, 42), (430, 398, 36), (700, 368, 46),
                         (880, 402, 34), (300, 438, 40), (620, 442, 44),
                         (920, 444, 30)):
        p.bend(wx, wy, wr, 205, 335, 6, "snow")
    p.bar(0, SIZE - 1, 330, "snow")
    p.bar(0, SIZE - 1, 331, "snow")


def paint_speckles(p):
    seed = 987654321
    for _ in range(700):
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        x = seed % SIZE
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        y = 480 + seed % 530
        p.ball(x, y, 2, "sand_dot")


# ------------------------------------------------------------------ snowman
def paint_snowman(p):
    # three snowballs, cool shade crescents on their right sides
    p.ball(512, 735, 178, "snow")
    p.ball(512, 505, 142, "snow")
    p.ball(512, 318, 108, "snow")
    p.bend(512, 735, 172, 300, 60, 10, "shade")
    p.bend(512, 505, 136, 300, 60, 9, "shade")
    p.bend(512, 318, 102, 300, 60, 8, "shade")
    p.bend(512, 735, 178, 0, 360, 6, "ink")
    p.bend(512, 505, 142, 0, 360, 6, "ink")
    p.bend(512, 318, 108, 0, 360, 6, "ink")


def paint_apron(p):
    top_y, bot_y = 430, 690
    lt, rt, lb, rb = 400, 624, 368, 656
    p.gon([(lt, top_y), (rt, top_y), (rb, bot_y), (lb, bot_y)], "snow")
    for c in (452, 512, 572):
        x0, x1 = c - 14, c + 14
        span = (rb - lb) / (rt - lt)
        b0 = int(512 + (x0 - 512) * span)
        b1 = int(512 + (x1 - 512) * span)
        p.gon([(x0, top_y), (x1, top_y), (b1, bot_y), (b0, bot_y)], "red")
    p.stroke(lt, top_y, lb, bot_y, 5, "red")
    p.stroke(rt, top_y, rb, bot_y, 5, "red")
    p.stroke(lt, top_y, rt, top_y, 5, "red")
    p.stroke(lb, bot_y, rb, bot_y, 5, "red")
    p.stroke(430, 432, 478, 414, 7, "red")
    p.stroke(594, 432, 546, 414, 7, "red")
    # melt drips sliding down the apron
    p.ball(452, 640, 6, "water_edge")
    p.ball(452, 654, 4, "water_edge")
    p.ball(590, 620, 5, "water_edge")
    # DAY 1 badge
    p.ball(512, 580, 37, "red")
    p.ball(512, 580, 30, "snow")
    s = "DAY 1"
    p.label(s, 512 - p.label_w(s, 2) // 2, 580 - 7, 2, "red")


def paint_arms_and_cone(p):
    # left arm raised high, proudly holding a big cone
    p.stroke(380, 500, 306, 402, 13, "stick")
    p.stroke(306, 402, 288, 382, 9, "stick")
    p.stroke(306, 402, 322, 380, 9, "stick")
    p.gon([(280, 384), (320, 384), (300, 424)], "tan")
    p.stroke(280, 384, 320, 384, 4, "choc")
    p.ball(300, 372, 22, "pink")
    p.ball(300, 348, 6, "red")
    p.ball(314, 392, 6, "pink")
    p.ball(314, 406, 4, "pink")
    # right arm sagging, melting -- droops down with a drip at its tip
    p.stroke(646, 505, 700, 580, 13, "stick")
    p.stroke(700, 580, 716, 648, 11, "stick")
    p.ball(716, 662, 7, "water_edge")
    p.ball(716, 676, 4, "water_edge")


def paint_face(p):
    p.ball(474, 300, 11, "ink")
    p.ball(550, 300, 11, "ink")
    p.ball(471, 297, 3, "snow")
    p.ball(547, 297, 3, "snow")
    p.bend(474, 288, 20, 200, 330, 6, "ink")
    p.bend(550, 288, 20, 210, 340, 6, "ink")
    # big brave grin, chin up
    p.bend(512, 338, 58, 20, 160, 8, "ink")
    p.ball(458, 356, 5, "ink")
    p.ball(566, 356, 5, "ink")
    p.ball(438, 348, 16, "cheek")
    p.ball(586, 348, 16, "cheek")
    # wilting carrot nose, bent down like a tired flower
    p.stroke(512, 332, 546, 362, 18, "carrot")
    p.stroke(546, 362, 570, 392, 13, "carrot")
    p.stroke(570, 392, 576, 410, 9, "carrot")
    p.stroke(528, 344, 552, 368, 3, "carrot_dark")
    p.stroke(552, 372, 568, 392, 3, "carrot_dark")


def paint_hat(p):
    # little folded paper hat, perched high and tilted, dripping
    p.gon([(442, 218), (548, 184), (598, 202), (584, 238), (458, 258)],
          "snow")
    p.gon([(456, 234), (556, 206), (572, 220), (468, 246)], "red")
    p.stroke(442, 218, 548, 184, 5, "ink")
    p.stroke(548, 184, 598, 202, 5, "ink")
    p.stroke(598, 202, 584, 238, 5, "ink")
    p.stroke(584, 238, 458, 258, 5, "ink")
    p.stroke(458, 258, 442, 218, 5, "ink")
    p.ball(596, 254, 7, "water_edge")
    p.ball(596, 268, 4, "water_edge")
    p.ball(596, 280, 3, "water_edge")


# ------------------------------------------------------------------ cart
def paint_cart(p):
    ax0, ax1, ay0, ay1 = 150, 875, 690, 748
    stripe = 36
    x = ax0
    red = True
    while x < ax1:
        x2 = min(ax1, x + stripe)
        p.box(x, ay0, x2, ay1, "red" if red else "snow")
        p.ball((x + x2) // 2, ay1, (x2 - x) // 2, "red" if red else "snow")
        x = x2
        red = not red
    p.stroke(ax0, ay0, ax1, ay0, 5, "ink")
    # body
    p.box(175, 772, 850, 905, "teal")
    p.box(175, 772, 850, 782, "teal_dark")
    p.box(165, 762, 860, 772, "teal_light")
    # three display cones on the counter, in front of the body
    for cx, scoop in ((235, "pink"), (290, "mint"), (345, "choc")):
        p.gon([(cx - 13, 812), (cx + 13, 812), (cx, 786)], "tan")
        p.ball(cx, 774, 14, scoop)
    # white menu panel with the sign
    p.box(380, 800, 645, 862, "snow")
    s = "ICE CREAM"
    p.label(s, 512 - p.label_w(s, 4) // 2, 818, 4, "red")
    # wheels
    p.ball(285, 912, 30, "ink")
    p.ball(285, 912, 12, "grey")
    p.ball(740, 912, 30, "ink")
    p.ball(740, 912, 12, "grey")


def paint_puddle(p):
    p.oval(512, 958, 312, 46, "water_edge")
    p.oval(512, 956, 300, 40, "water")
    # flat shine strokes, low and wide so they read as light on water
    p.bend(430, 956, 42, 205, 335, 5, "snow")
    p.bend(610, 962, 34, 205, 335, 5, "snow")
    p.ball(238, 946, 8, "water")
    p.ball(786, 940, 6, "water")
    p.ball(812, 956, 4, "water")


def paint_props(p):
    # beach ball
    p.ball(115, 945, 42, "snow")
    p.gon([(115, 945), (80, 918), (150, 918)], "red")
    p.gon([(115, 945), (150, 918), (152, 972)], "sun")
    p.gon([(115, 945), (152, 972), (78, 972)], "blue")
    p.bend(115, 945, 42, 0, 360, 5, "ink")
    # starfish
    star = [(880, 928), (888, 946), (906, 946), (892, 958), (898, 976),
            (880, 966), (862, 976), (868, 958), (854, 946), (872, 946)]
    p.gon(star, "orange")
    # little bucket
    p.gon([(905, 880), (945, 880), (938, 920), (912, 920)], "red")
    p.bend(925, 880, 20, 180, 360, 5, "ink")
    # shells
    p.ball(700, 990, 10, "pink")
    p.ball(330, 992, 8, "snow")


def render():
    p = Pic()
    paint_backdrop(p)
    paint_sun(p)
    paint_cloud(p, 700, 105, 1.0)
    paint_cloud(p, 860, 195, 0.8)
    paint_cloud(p, 420, 82, 0.7)
    paint_gull(p, 350, 150, 1.0)
    paint_gull(p, 620, 95, 0.8)
    paint_gull(p, 760, 140, 0.7)
    paint_waves(p)
    paint_speckles(p)
    paint_snowman(p)
    paint_apron(p)
    paint_arms_and_cone(p)
    paint_face(p)
    paint_hat(p)
    paint_cart(p)
    paint_puddle(p)
    paint_props(p)
    return p


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", ".")
    os.makedirs(out_dir, exist_ok=True)
    # clean only the children of the output dir, never the dir itself
    for name in os.listdir(out_dir):
        path = os.path.join(out_dir, name)
        if os.path.isfile(path) or os.path.islink(path):
            os.unlink(path)
    pic = render()
    with open(os.path.join(out_dir, "entry.png"), "wb") as f:
        f.write(pic.png_bytes())


if __name__ == "__main__":
    main()
