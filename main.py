#!/usr/bin/env python3
"""World's Worst Alarm Clock: Wake the Cat.

A caption-free procedural cartoon drawn with the Python standard library
only. A tiny, exhausted alarm clock deploys a megaphone, a feather and
cymbals against an impossibly sleepy orange cat. No text is drawn.
Deterministic: identical bytes on every run.
"""
import math
import os
import struct
import zlib

W, H = 1024, 768
S = 2  # supersampling factor for smooth edges
RW, RH = W * S, H * S

# palette (r, g, b)
INK = (74, 44, 32)
WALL = (250, 231, 199)
WALL2 = (244, 214, 170)
FLOOR = (205, 150, 96)
FLOOR_D = (178, 124, 74)
RUG = (72, 164, 160)
RUG_D = (52, 132, 130)
CUSH = (126, 96, 184)
CUSH_D = (100, 72, 152)
CAT = (242, 140, 40)
CAT_D = (205, 102, 22)
CAT_L = (255, 178, 92)
CREAM = (255, 240, 214)
PINK = (244, 138, 152)
PINK_D = (222, 102, 122)
RED = (214, 62, 58)
RED_D = (168, 42, 44)
BRASS = (240, 184, 64)
BRASS_D = (198, 140, 34)
BLUE = (62, 120, 200)
BLUE_D = (44, 90, 158)
YELLOW = (252, 210, 84)
WHITE = (255, 252, 244)
GREY = (120, 118, 128)
SWEAT = (110, 190, 235)
GREEN = (96, 184, 110)


class Canvas:
    def __init__(self):
        self.px = bytearray(RW * RH * 3)

    def _span(self, y, x0, x1, color):
        if y < 0 or y >= RH:
            return
        x0 = max(0, x0)
        x1 = min(RW - 1, x1)
        if x1 < x0:
            return
        i = (y * RW + x0) * 3
        n = x1 - x0 + 1
        self.px[i:i + n * 3] = bytes(color) * n

    def rect(self, x, y, w, h, color):
        x0, y0 = int(x * S), int(y * S)
        x1, y1 = int((x + w) * S) - 1, int((y + h) * S) - 1
        for yy in range(max(0, y0), min(RH, y1 + 1)):
            self._span(yy, x0, x1, color)

    def ellipse(self, cx, cy, rx, ry, color):
        cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
        y0, y1 = int(cy - ry), int(cy + ry)
        for yy in range(max(0, y0), min(RH, y1 + 1)):
            t = (yy + 0.5 - cy) / ry
            if abs(t) >= 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._span(yy, int(cx - dx), int(cx + dx), color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def poly(self, pts, color):
        pts = [(x * S, y * S) for x, y in pts]
        ys = [p[1] for p in pts]
        y0, y1 = int(min(ys)), int(max(ys))
        n = len(pts)
        for yy in range(max(0, y0), min(RH, y1 + 1)):
            yc = yy + 0.5
            xs = []
            for i in range(n):
                x1, y1p = pts[i]
                x2, y2p = pts[(i + 1) % n]
                if (y1p <= yc < y2p) or (y2p <= yc < y1p):
                    xs.append(x1 + (yc - y1p) * (x2 - x1) / (y2p - y1p))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._span(yy, int(xs[i]), int(xs[i + 1]), color)

    def rellipse(self, cx, cy, rx, ry, deg, color):
        a = math.radians(deg)
        ca, sa = math.cos(a), math.sin(a)
        pts = []
        for i in range(48):
            t = 2 * math.pi * i / 48
            ex, ey = rx * math.cos(t), ry * math.sin(t)
            pts.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
        self.poly(pts, color)

    def line(self, x1, y1, x2, y2, width, color):
        dx, dy = x2 - x1, y2 - y1
        ln = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / ln * width / 2, dx / ln * width / 2
        self.poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
                   (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], color)
        self.circle(x1, y1, width / 2, color)
        self.circle(x2, y2, width / 2, color)

    def arc(self, cx, cy, r, a0, a1, width, color):
        steps = max(8, int(abs(a1 - a0) / 4))
        prev = None
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            p = (cx + r * math.cos(a), cy + r * math.sin(a))
            if prev:
                self.line(prev[0], prev[1], p[0], p[1], width, color)
            prev = p

    def curve(self, pts, width, color):
        # quadratic-ish smoothing through control points (Catmull-Rom)
        pts = [pts[0]] + list(pts) + [pts[-1]]
        prev = None
        for i in range(len(pts) - 3):
            p0, p1, p2, p3 = pts[i:i + 4]
            for j in range(17):
                t = j / 16
                t2, t3 = t * t, t * t * t
                x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t +
                           (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 +
                           (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
                y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t +
                           (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 +
                           (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
                if prev:
                    self.line(prev[0], prev[1], x, y, width, color)
                prev = (x, y)

    def tri(self, a, b, c, color):
        self.poly([a, b, c], color)

    def out_ellipse(self, cx, cy, rx, ry, color, ow=5):
        self.ellipse(cx, cy, rx + ow, ry + ow, INK)
        self.ellipse(cx, cy, rx, ry, color)

    def out_rellipse(self, cx, cy, rx, ry, deg, color, ow=5):
        self.rellipse(cx, cy, rx + ow, ry + ow, deg, INK)
        self.rellipse(cx, cy, rx, ry, deg, color)

    def out_circle(self, cx, cy, r, color, ow=5):
        self.out_ellipse(cx, cy, r, r, color, ow)


def draw(c):
    # ---- room ----
    c.rect(0, 0, W, 560, WALL)
    c.rect(0, 560, W, H - 560, FLOOR)
    for i, y in enumerate(range(592, H, 44)):
        c.rect(0, y, W, 4, FLOOR_D)
    for x in range(80, W, 210):
        c.rect(x, 560, 4, H - 560, FLOOR_D)
    c.rect(0, 548, W, 14, WALL2)
    # round window with moon (it is still night, obviously)
    c.out_circle(896, 118, 74, (52, 64, 110), 7)
    c.circle(924, 96, 30, YELLOW)
    c.circle(940, 88, 26, (52, 64, 110))
    for sx, sy in ((852, 84), (872, 150), (838, 132), (900, 168)):
        c.circle(sx, sy, 4, WHITE)
    c.line(896, 44, 896, 192, 7, INK)
    c.line(822, 118, 970, 118, 7, INK)
    # soft shadows ground the characters
    c.ellipse(650, 690, 360, 34, (186, 130, 80))
    c.ellipse(238, 648, 150, 24, (186, 130, 80))
    # rug
    c.ellipse(560, 668, 470, 88, INK)
    c.ellipse(560, 664, 462, 82, RUG)
    c.ellipse(560, 664, 392, 62, RUG_D)
    c.ellipse(560, 664, 322, 44, RUG)

    # ---- giant cushion ----
    c.out_rellipse(650, 592, 330, 92, -3, CUSH, 6)
    c.rellipse(650, 578, 300, 72, -3, (146, 116, 200))
    for bx in (420, 560, 700, 840):
        c.circle(bx, 606, 7, CUSH_D)

    # ---- cat tail (behind body, curling off the cushion) ----
    c.curve([(920, 540), (985, 585), (972, 660), (905, 678)], 44, INK)
    c.curve([(920, 540), (985, 585), (972, 660), (905, 678)], 34, CAT)
    c.curve([(968, 622), (950, 656), (918, 670)], 34, CAT_D)
    c.circle(905, 678, 18, CREAM)

    # ---- cat body: sprawled on its back, belly up ----
    c.out_rellipse(668, 500, 268, 128, -6, CAT, 6)
    c.rellipse(668, 512, 178, 88, -6, CREAM)          # belly
    c.rellipse(668, 522, 120, 58, -6, (255, 248, 232))
    # belly stripes peeking at the edges
    for sx, sy, a in ((500, 448, 24), (838, 452, -24), (872, 512, -40)):
        c.rellipse(sx, sy, 34, 11, a, CAT_D)
    # hind legs flopped open
    c.out_rellipse(452, 584, 86, 40, 28, CAT, 6)
    c.out_rellipse(884, 578, 88, 42, -24, CAT, 6)
    # hind paws with toe beans, soles to camera
    for px, py, a in ((398, 622, 28), (940, 612, -24)):
        c.out_rellipse(px, py, 46, 36, a, CAT_L, 5)
        c.ellipse(px, py + 8, 17, 13, PINK)
        for dx, dy in ((-24, -14), (0, -20), (24, -14)):
            c.circle(px + dx, py + dy, 8, PINK)

    # front paws: one limp in the air, one draped over the face
    c.curve([(560, 452), (520, 372), (538, 306)], 52, INK)
    c.curve([(560, 452), (520, 372), (538, 306)], 42, CAT)
    c.out_circle(542, 292, 34, CAT_L, 5)
    c.ellipse(542, 298, 14, 11, PINK)
    for dx, dy in ((-18, -16), (2, -22), (20, -14)):
        c.circle(542 + dx, 292 + dy, 7, PINK)
    for sx in (516, 528):
        c.line(sx, 398, sx + 22, 386, 9, CAT_D)

    # ---- cat head, tilted back, utterly serene ----
    hx, hy = 668, 330
    # ears (one flopped)
    c.poly([(hx - 108, hy - 62), (hx - 128, hy - 158), (hx - 34, hy - 104)], INK)
    c.poly([(hx - 102, hy - 70), (hx - 116, hy - 142), (hx - 44, hy - 100)], CAT)
    c.poly([(hx - 96, hy - 84), (hx - 104, hy - 126), (hx - 58, hy - 98)], PINK)
    c.poly([(hx + 108, hy - 58), (hx + 168, hy - 108), (hx + 122, hy - 6)], INK)
    c.poly([(hx + 102, hy - 56), (hx + 152, hy - 96), (hx + 114, hy - 14)], CAT)
    c.poly([(hx + 106, hy - 50), (hx + 136, hy - 80), (hx + 112, hy - 26)], PINK)
    c.out_ellipse(hx, hy, 138, 112, CAT, 6)
    # forehead stripes
    for dx, ln in ((-44, 30), (0, 38), (44, 30)):
        c.line(hx + dx, hy - 104, hx + dx, hy - 104 + ln, 11, CAT_D)
    # muzzle
    c.ellipse(hx, hy + 52, 74, 48, CREAM)
    c.ellipse(hx - 38, hy + 40, 36, 28, CREAM)
    c.ellipse(hx + 38, hy + 40, 36, 28, CREAM)
    # closed, blissful eyes (downward curves)
    c.arc(hx - 62, hy - 6, 30, 18, 162, 9, INK)
    c.arc(hx + 62, hy - 6, 30, 18, 162, 9, INK)
    # nose + tiny contented mouth, tongue tip out
    c.poly([(hx - 15, hy + 26), (hx + 15, hy + 26), (hx, hy + 44)], PINK_D)
    c.arc(hx - 17, hy + 40, 18, 12, 150, 6, INK)
    c.arc(hx + 17, hy + 40, 18, 30, 168, 6, INK)
    c.rellipse(hx + 30, hy + 74, 15, 22, 18, PINK)
    c.line(hx + 30, hy + 58, hx + 34, hy + 88, 4, PINK_D)
    # whiskers, drooping with sleep
    for sgn in (-1, 1):
        for dy, droop in ((-6, 6), (12, 22), (30, 40)):
            c.curve([(hx + sgn * 66, hy + 34 + dy * 0),
                     (hx + sgn * 128, hy + 30 + dy),
                     (hx + sgn * 176, hy + 34 + dy + droop)], 5, (146, 96, 62))
    # cheek blush
    c.ellipse(hx - 104, hy + 34, 22, 12, (248, 168, 140))
    c.ellipse(hx + 104, hy + 34, 22, 12, (248, 168, 140))
    # earmuffs: the cat came prepared
    c.arc(hx, hy - 18, 142, 196, 344, 17, INK)
    c.arc(hx, hy - 18, 142, 196, 344, 11, BLUE)
    c.out_ellipse(hx - 140, hy + 6, 30, 44, BLUE, 5)
    c.out_ellipse(hx + 140, hy + 6, 30, 44, BLUE, 5)
    c.ellipse(hx - 140, hy + 6, 15, 27, BLUE_D)
    c.ellipse(hx + 140, hy + 6, 15, 27, BLUE_D)
    # paw draped over one earmuff
    c.curve([(782, 470), (824, 420), (812, 362)], 50, INK)
    c.curve([(782, 470), (824, 420), (812, 362)], 40, CAT)
    c.out_circle(810, 348, 32, CAT_L, 5)
    c.ellipse(810, 354, 13, 10, PINK)
    # sleep bubbles + drool (no letters allowed)
    for bx, by, br in ((560, 238, 13), (528, 196, 19), (486, 146, 27)):
        c.circle(bx, by, br, INK)
        c.circle(bx, by, br - 4, (214, 238, 250))
        c.circle(bx - br // 3, by - br // 3, max(3, br // 4), WHITE)
    c.curve([(640, 404), (634, 438), (642, 462)], 10, SWEAT)
    c.circle(643, 470, 9, SWEAT)

    # ---- the hopeless alarm clock ----
    kx, ky = 238, 452   # clock centre, leaning toward the cat
    # legs: one braced, one kicking a cymbal
    c.line(kx - 34, ky + 96, kx - 78, ky + 168, 17, INK)
    c.line(kx + 40, ky + 92, kx + 118, ky + 128, 17, INK)
    c.out_rellipse(kx - 88, ky + 176, 34, 15, -8, RED_D, 5)   # shoe
    c.out_rellipse(kx + 136, ky + 132, 32, 14, 22, RED_D, 5)
    # cymbal being kicked + its twin on the floor
    c.out_rellipse(kx + 196, ky + 108, 52, 17, -26, BRASS, 5)
    c.circle(kx + 196, ky + 102, 10, BRASS_D)
    c.out_rellipse(150, 686, 56, 16, 6, BRASS, 5)
    c.circle(150, 680, 10, BRASS_D)
    for a in (-50, -18, 14):
        c.arc(kx + 196, ky + 108, 74, a - 16, a + 16, 6, BRASS_D)
    # body
    c.out_circle(kx, ky, 104, RED, 7)
    c.circle(kx, ky, 84, CREAM)
    c.circle(kx, ky, 84, CREAM)
    # hour dots only (no numerals)
    for i in range(12):
        a = math.radians(i * 30)
        r = 68
        c.circle(kx + r * math.cos(a), ky + r * math.sin(a),
                 7 if i % 3 == 0 else 4, INK)
    # hands pointing at an unreasonable hour, drooping
    c.line(kx, ky, kx - 30, ky - 52, 11, INK)
    c.line(kx, ky, kx + 58, ky + 26, 8, RED_D)
    c.circle(kx, ky, 10, INK)
    # exhausted face on the dial: squeezed eyes, wailing mouth
    c.line(kx - 48, ky - 34, kx - 24, ky - 22, 8, INK)
    c.line(kx - 48, ky - 12, kx - 24, ky - 24, 8, INK)
    c.line(kx + 48, ky - 34, kx + 24, ky - 22, 8, INK)
    c.line(kx + 48, ky - 12, kx + 24, ky - 24, 8, INK)
    c.ellipse(kx, ky + 46, 20, 25, INK)
    c.ellipse(kx, ky + 58, 13, 12, PINK_D)
    c.ellipse(kx - 58, ky + 22, 14, 8, (248, 168, 140))
    c.ellipse(kx + 58, ky + 22, 14, 8, (248, 168, 140))
    # bells on top, one drooping off its stalk, hammer mid-flail
    c.line(kx - 58, ky - 88, kx - 92, ky - 128, 13, INK)
    c.line(kx + 58, ky - 88, kx + 96, ky - 116, 13, INK)
    c.out_rellipse(kx - 108, ky - 142, 44, 30, -32, BRASS, 6)
    c.out_rellipse(kx + 116, ky - 128, 44, 30, 38, BRASS, 6)
    c.line(kx - 20, ky - 100, kx + 26, ky - 146, 11, INK)
    c.out_circle(kx + 34, ky - 152, 15, RED_D, 4)
    for a in (200, 232, 264):
        c.arc(kx, ky - 128, 108, a, a + 18, 6, BRASS_D)
    # wind-up key on its back, spinning
    c.line(kx - 100, ky + 6, kx - 140, ky - 4, 13, GREY)
    c.out_rellipse(kx - 162, ky - 26, 26, 17, -38, GREY, 5)
    c.out_rellipse(kx - 162, ky + 22, 26, 17, 38, GREY, 5)
    c.arc(kx - 158, ky - 2, 62, 128, 196, 6, GREY)
    # sweat flying off
    for sx, sy, a in ((kx - 128, ky - 74, -30), (kx + 132, ky - 62, 30),
                      (kx - 140, ky + 30, -60)):
        c.rellipse(sx, sy, 10, 17, a, SWEAT)
        c.circle(sx - 3, sy - 5, 3, WHITE)

    # arm 1: megaphone aimed straight at the earmuff
    c.curve([(kx + 92, ky - 28), (392, 392), (428, 356)], 20, INK)
    c.circle(432, 354, 15, WHITE)
    c.circle(432, 354, 15, INK)
    c.circle(432, 354, 11, WHITE)
    # megaphone cone
    c.poly([(436, 322), (522, 272), (540, 384), (452, 382)], INK)
    c.poly([(442, 328), (516, 284), (532, 374), (454, 374)], BLUE)
    c.rellipse(526, 329, 17, 52, -9, INK)
    c.rellipse(526, 329, 12, 46, -9, YELLOW)
    c.rellipse(526, 329, 6, 30, -9, BLUE_D)
    c.line(452, 382, 470, 414, 11, INK)      # handle
    # sound arcs bouncing off the earmuff (and going nowhere)
    for r in (26, 46, 66):
        c.arc(520, 336, r, -38, 38, 8, BLUE_D)
    c.arc(560, 268, 30, 210, 300, 7, BLUE_D)
    c.arc(560, 404, 30, 60, 150, 7, BLUE_D)
    # arm 2: feather tickling the cat's raised paw
    c.curve([(kx + 84, ky + 52), (420, 486), (492, 430)], 20, INK)
    c.circle(496, 428, 14, INK)
    c.circle(496, 428, 10, WHITE)
    c.line(500, 424, 506, 336, 7, (150, 110, 70))
    c.rellipse(510, 292, 22, 56, 14, INK)
    c.rellipse(510, 292, 17, 50, 14, WHITE)
    for i in range(5):
        yy = 256 + i * 19
        c.line(498 + i * 2, yy + 22, 528 - i * 2, yy, 4, (196, 216, 235))
    # the raised paw twitches, just barely
    for r in (46, 64):
        c.arc(542, 292, r, 196, 252, 6, CAT_D)
    # tickle sparkles at the paw (cat does not care)
    for sx, sy in ((500, 262), (586, 252), (596, 330)):
        c.line(sx - 12, sy, sx + 12, sy, 6, YELLOW)
        c.line(sx, sy - 12, sx, sy + 12, 6, YELLOW)

    # ---- props of failed attempts ----
    # tipped bucket, one heroic drop left
    c.poly([(58, 596), (128, 584), (142, 656), (66, 664)], INK)
    c.poly([(66, 602), (122, 592), (134, 650), (72, 656)], GREY)
    c.ellipse(96, 594, 34, 10, (170, 172, 182))
    c.ellipse(196, 684, 52, 12, SWEAT)
    c.ellipse(196, 682, 34, 8, (170, 222, 248))
    # spilled coffee mug (the clock's, presumably)
    c.out_rellipse(316, 694, 30, 20, 78, GREEN, 5)
    c.ellipse(352, 700, 34, 9, (120, 76, 44))
    # motion / strain marks around the clock
    for a in (150, 180, 210):
        c.arc(kx, ky, 138, a, a + 16, 7, RED_D)


def encode_png(c):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        row = bytearray(W * 3)
        base = (y * S) * RW * 3
        for x in range(W):
            i0 = base + x * S * 3
            i1 = i0 + RW * 3
            for ch in range(3):
                row[x * 3 + ch] = (c.px[i0 + ch] + c.px[i0 + 3 + ch] +
                                   c.px[i1 + ch] + c.px[i1 + 3 + ch] + 2) // 4
        raw += row

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    canvas = Canvas()
    draw(canvas)
    data = encode_png(canvas)
    path = os.path.join(out_dir, "entry.png")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
    try:
        os.write(fd, data)
    finally:
        os.close(fd)
    try:
        os.chmod(path, 0o644)
    except OSError:
        pass


if __name__ == "__main__":
    main()
