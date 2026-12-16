#!/usr/bin/env python3
"""Sofa Fluff Denial - a deterministic editorial-cartoon picture.

Pure standard library: a small supersampling rasterizer (scanline polygon /
ellipse fills on a bytearray canvas, 2x then box-downsampled for antialiasing)
plus a zlib PNG encoder. No fonts, no assets, no randomness, no network.
Writes one 1024x1024 PNG to /output/entry.png (falls back to ./entry.png
when /output is not writable, e.g. a local preview run).
"""
import math
import os
import struct
import zlib

SS = 2                 # supersample factor
W = H = 1024 * SS      # internal canvas

OUT = (51, 36, 28)     # warm near-black outline


def C(hexs):
    return tuple(int(hexs[i:i + 2], 16) for i in (0, 2, 4))


class Canvas:
    def __init__(self):
        self.buf = bytearray(W * H * 3)

    def span(self, y, x1, x2, col):
        if y < 0 or y >= H:
            return
        x1 = max(0, int(x1)); x2 = min(W - 1, int(x2))
        if x2 < x1:
            return
        i = (y * W + x1) * 3
        self.buf[i:i + (x2 - x1 + 1) * 3] = bytes(col) * (x2 - x1 + 1)

    def rect(self, x1, y1, x2, y2, col):
        for y in range(int(y1 * SS), int(y2 * SS) + 1):
            self.span(y, x1 * SS, x2 * SS, col)

    def ellipse(self, cx, cy, rx, ry, col, outline=None, ow=5):
        if outline:
            self.ellipse(cx, cy, rx + ow / 2, ry + ow / 2, outline)
        for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
            dy = (yy / SS - cy) / ry
            if abs(dy) > 1:
                continue
            dx = rx * math.sqrt(1 - dy * dy)
            self.span(yy, (cx - dx) * SS, (cx + dx) * SS, col)

    def poly(self, pts, col, outline=None, ow=5):
        pts = [(x * SS, y * SS) for x, y in pts]
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % n]
                if (y1 <= yy < y2) or (y2 <= yy < y1):
                    xs.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(yy, xs[i], xs[i + 1], col)
        if outline:
            self.polyline([(x / SS, y / SS) for x, y in pts] +
                          [(pts[0][0] / SS, pts[0][1] / SS)], outline, ow)

    def line(self, x1, y1, x2, y2, col, w=5):
        steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * SS / 2))
        for i in range(steps + 1):
            t = i / steps
            self.ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                          w / 2, w / 2, col)

    def polyline(self, pts, col, w=5):
        for a, b in zip(pts, pts[1:]):
            self.line(a[0], a[1], b[0], b[1], col, w)

    def curve(self, p0, p1, p2, col, w=5):
        pts = []
        for i in range(41):
            t = i / 40
            x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
            y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
            pts.append((x, y))
        self.polyline(pts, col, w)

    def rrect(self, x1, y1, x2, y2, r, col, outline=None, ow=5):
        pts = []
        for cx, cy, a0 in ((x2 - r, y1 + r, -90), (x2 - r, y2 - r, 0),
                           (x1 + r, y2 - r, 90), (x1 + r, y1 + r, 180)):
            for a in range(a0, a0 + 91, 10):
                pts.append((cx + r * math.cos(math.radians(a)),
                            cy + r * math.sin(math.radians(a))))
        self.poly(pts, col, outline, ow)

    def cloud(self, cx, cy, s, col=C("fffdf5"), shade=C("e9dcc4")):
        """A puff of cushion stuffing: merged circles, shaded underside."""
        blobs = [(-0.55, 0.12, 0.42), (-0.22, -0.18, 0.5), (0.18, -0.22, 0.55),
                 (0.55, 0.08, 0.44), (0.0, 0.18, 0.52), (-0.35, 0.3, 0.36),
                 (0.38, 0.3, 0.38)]
        for dx, dy, r in blobs:
            self.ellipse(cx + dx * s, cy + dy * s + 3, r * s + 3, r * s * 0.82 + 3, OUT)
        for dx, dy, r in blobs:
            self.ellipse(cx + dx * s, cy + dy * s + 5, r * s, r * s * 0.82, shade)
        for dx, dy, r in blobs:
            self.ellipse(cx + dx * s, cy + dy * s - 4, r * s * 0.94,
                         r * s * 0.76, col)
        self.curve((cx - 0.3 * s, cy + 0.05 * s), (cx, cy - 0.18 * s),
                   (cx + 0.32 * s, cy + 0.02 * s), shade, 4)

    def star(self, cx, cy, r, col):
        pts = []
        for i in range(8):
            a = math.radians(i * 45 - 90)
            rr = r if i % 2 == 0 else r * 0.32
            pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
        self.poly(pts, col)


# Tiny stroke font for the one speech-bubble gag (grid 0..4 x 0..6).
GLYPHS = {
    "N": [[(0, 6), (0, 0), (4, 6), (4, 0)]],
    "O": [[(1, 0), (3, 0), (4, 1.5), (4, 4.5), (3, 6), (1, 6), (0, 4.5), (0, 1.5), (1, 0)]],
    "T": [[(0, 0), (4, 0)], [(2, 0), (2, 6)]],
    "M": [[(0, 6), (0, 0), (2, 3.4), (4, 0), (4, 6)]],
    "E": [[(4, 0), (0, 0), (0, 6), (4, 6)], [(0, 3), (3.2, 3)]],
    ".": [[(2, 5.6), (2, 6)]],
    " ": [],
}


def draw_text(cv, text, cx, cy, size, col):
    unit = size / 6.0
    width = len(text) * 5.4 * unit - 1.4 * unit
    x = cx - width / 2
    for ch in text:
        for stroke in GLYPHS[ch]:
            cv.polyline([(x + gx * unit, cy - size / 2 + gy * unit)
                         for gx, gy in stroke], col, max(5, size * 0.16))
        x += 5.4 * unit


def scene():
    cv = Canvas()
    wall, wall2 = C("f4e3c2"), C("ecd3a8")
    floor, floor2 = C("b57e52"), C("a26c42")
    sofa, sofa_l, sofa_d = C("2e6f73"), C("3d8a8f"), C("22555a")
    gold, gold_d, gold_l = C("eda83e"), C("c97e22"), C("f7c46a")
    cream = C("fff1d6")

    # ---- room: wall, wainscot, floor planks, rug
    for y in range(0, 700):
        t = y / 700
        cv.rect(0, y, 1024, y + 1, tuple(
            int(wall[i] + (wall2[i] - wall[i]) * t) for i in range(3)))
    cv.rect(0, 668, 1024, 700, C("e2c491"))
    cv.rect(0, 668, 1024, 674, C("c9a468"))
    for y in range(700, 1024):
        t = (y - 700) / 324
        cv.rect(0, y, 1024, y + 1, tuple(
            int(floor[i] + (floor2[i] - floor[i]) * t) for i in range(3)))
    for x in range(-200, 1200, 170):          # plank seams in perspective
        cv.line(512 + (x - 512) * 0.55, 700, x, 1024, C("8f5c36"), 4)
    for y, wdt in ((760, 3), (845, 4), (950, 5)):
        cv.rect(0, y, 1024, y + wdt, C("96653c"))
    cv.ellipse(512, 905, 470, 118, C("c65d3b"), OUT, 6)      # rug
    cv.ellipse(512, 905, 415, 96, C("d4734c"))
    cv.ellipse(512, 905, 330, 72, C("c65d3b"))
    for a in range(0, 360, 24):               # rug dashes
        x = 512 + 372 * math.cos(math.radians(a))
        y = 905 + 84 * math.sin(math.radians(a))
        cv.ellipse(x, y, 9, 5, cream)

    # ---- crooked picture of a bone, knocked askew by the "accident"
    cv.poly([(78, 96), (268, 66), (292, 238), (102, 268)], C("8a5a33"), OUT, 6)
    cv.poly([(98, 110), (254, 84), (274, 224), (118, 250)], C("fdf6e3"))
    cv.line(148, 198, 220, 136, OUT, 34)
    cv.line(148, 198, 220, 136, cream, 24)
    for bx, by in ((134, 188), (156, 212), (208, 122), (232, 146)):
        cv.ellipse(bx, by, 18, 18, cream, OUT, 4)
    cv.line(156, 190, 212, 144, cream, 20)    # tidy the bone shaft

    # ---- sofa shadow + body
    cv.ellipse(512, 748, 455, 52, C("8f5c36"))
    cv.rrect(96, 318, 928, 640, 56, sofa, OUT, 7)            # back
    cv.rrect(120, 342, 904, 616, 44, sofa_l)
    # intact right back cushion, slumped
    cv.poly([(545, 360), (880, 345), (892, 585), (552, 600)], sofa_l, OUT, 6)
    cv.poly([(575, 390), (850, 378), (858, 555), (580, 568)], C("47979c"))
    for bx, by in ((650, 460), (790, 452)):
        cv.ellipse(bx, by, 11, 11, sofa_d, OUT, 4)
    # left back cushion: the crime scene
    cv.poly([(138, 350), (520, 362), (512, 602), (146, 590)], sofa_l, OUT, 6)
    cv.poly([(168, 380), (488, 390), (482, 572), (174, 562)], C("47979c"))
    # jagged exploded tear, kept clear of the dog so the damage reads
    tear = [(238, 392), (282, 430), (340, 412), (330, 468), (380, 500),
            (322, 522), (330, 566), (272, 538), (230, 572), (222, 510),
            (168, 518), (202, 464), (162, 428), (216, 434)]
    cv.poly(tear, C("17393d"), OUT, 6)
    cv.poly([(238, 426), (294, 446), (348, 478), (306, 518), (238, 530),
             (204, 484)], C("0f2b2f"))
    # springs bursting out of the tear
    for sx, sy, ex, ey, amp in ((262, 462, 176, 368, 20), (300, 492, 262, 362, 24),
                                (272, 512, 160, 478, 18), (330, 468, 404, 384, 20)):
        pts = []
        for i in range(61):
            t = i / 60
            px = sx + (ex - sx) * t
            py = sy + (ey - sy) * t
            off = amp * (1 - t * 0.4) * math.sin(t * math.pi * 7)
            dx, dy = ex - sx, ey - sy
            ln = math.hypot(dx, dy)
            pts.append((px - dy / ln * off, py + dx / ln * off))
        cv.polyline(pts, C("9aa7ad"), 9)
        cv.polyline(pts, C("e8eef0"), 4)
    # stuffing erupting from the tear, and a torn flap hanging
    cv.cloud(282, 430, 62)
    cv.cloud(186, 556, 58)
    cv.cloud(392, 424, 58)
    cv.poly([(212, 522), (278, 548), (254, 640), (198, 612)], sofa_d, OUT, 6)
    cv.poly([(222, 538), (264, 554), (248, 616), (214, 596)], C("47979c"))
    # seat cushions + front rail
    cv.rrect(150, 578, 520, 682, 34, sofa_l, OUT, 6)
    cv.rrect(512, 578, 882, 682, 34, sofa_l, OUT, 6)
    cv.cloud(700, 596, 66)
    cv.rrect(128, 660, 896, 736, 26, sofa, OUT, 7)
    cv.rect(150, 684, 874, 690, sofa_d)
    # armrests
    for x1, x2 in ((58, 196), (828, 966)):
        cv.rrect(x1, 452, x2, 726, 52, sofa, OUT, 7)
        cv.ellipse((x1 + x2) / 2, 478, (x2 - x1) / 2 - 14, 40, sofa_l)
        cv.rrect(x1 + 22, 540, x2 - 22, 700, 34, sofa_d)
    cv.cloud(128, 452, 62)
    cv.cloud(900, 446, 70)
    for lx in (150, 852):                     # little wooden legs
        cv.poly([(lx, 730), (lx + 34, 730), (lx + 28, 776), (lx + 6, 776)],
                C("6e4525"), OUT, 5)

    # ---- fluff everywhere: airborne, on the seat, drifting down
    for cx, cy, s in ((150, 330, 44), (470, 300, 38), (640, 282, 46),
                      (872, 318, 40), (92, 590, 52), (940, 600, 56),
                      (262, 676, 58), (782, 690, 62), (520, 252, 30)):
        cv.cloud(cx, cy, s)
    for cx, cy in ((210, 250), (590, 200), (820, 240), (120, 420), (930, 430)):
        cv.cloud(cx, cy, 24)

    # ---- the accused: golden retriever, sitting proudly, chin up
    cv.ellipse(512, 918, 268, 44, C("a34a2c"))                # dog shadow
    # tail curled round the right side, tip buried in fluff
    cv.curve((668, 820), (862, 856), (884, 706), gold_d, 78)
    cv.curve((668, 820), (862, 856), (884, 706), gold, 60)
    cv.curve((706, 832), (840, 842), (862, 748), gold_l, 20)
    # haunches
    cv.ellipse(372, 812, 118, 108, gold, OUT, 7)
    cv.ellipse(652, 812, 118, 108, gold, OUT, 7)
    cv.ellipse(360, 852, 86, 62, gold_l)
    cv.ellipse(664, 852, 86, 62, gold_l)
    # hind paws splayed at the base
    for px in (322, 702):
        cv.ellipse(px, 912, 74, 36, gold_l, OUT, 6)
        for tx in (-38, 0, 38):
            cv.line(px + tx, 892, px + tx, 916, gold_d, 5)
    # body, chest out: a round sitting barrel, not a trapezoid
    cv.ellipse(512, 736, 192, 204, gold, OUT, 7)
    cv.ellipse(512, 700, 168, 168, gold)
    cv.ellipse(512, 772, 108, 150, cream)                     # cream chest
    for yy in (664, 712, 760):                                # soft chest tufts
        cv.polyline([(468, yy), (512, yy + 20), (556, yy)], C("ecd9b4"), 7)
    # straight front leg (viewer right), paw planted on a fluff pile
    cv.rrect(548, 648, 612, 892, 30, gold, OUT, 7)
    cv.ellipse(580, 902, 52, 32, gold_l, OUT, 6)
    for tx in (-26, 0, 26):
        cv.line(580 + tx, 884, 580 + tx, 906, gold_d, 5)
    # ears first (behind head), long and feathery
    for sgn in (-1, 1):
        ex = 512 + sgn * 138
        cv.poly([(ex - sgn * 30, 300), (ex + sgn * 66, 340),
                 (ex + sgn * 58, 520), (ex + sgn * 6, 586),
                 (ex - sgn * 44, 520), (ex - sgn * 52, 380)],
                gold_d, OUT, 7)
        for i in range(4):
            cv.curve((ex + sgn * (38 - i * 14), 380 + i * 8),
                     (ex + sgn * (44 - i * 14), 470),
                     (ex + sgn * (22 - i * 12), 548), C("a8641a"), 6)
    # head, held high
    cv.ellipse(512, 398, 152, 140, gold, OUT, 7)
    cv.ellipse(512, 348, 128, 96, gold_l)                     # forehead light
    cv.ellipse(424, 452, 52, 62, gold_l)                      # cheeks
    cv.ellipse(600, 452, 52, 62, gold_l)
    # muzzle pointing proudly up-left, away from the sofa
    cv.ellipse(492, 462, 86, 62, cream, OUT, 6)
    cv.ellipse(452, 428, 44, 32, C("3a2a24"), OUT, 5)         # nose
    cv.ellipse(438, 418, 14, 9, C("8a7468"))                  # nose shine
    cv.curve((452, 460), (470, 492), (512, 494), OUT, 6)      # smug mouth
    cv.curve((512, 494), (540, 492), (552, 474), OUT, 6)
    cv.ellipse(540, 506, 16, 10, C("e58a8a"))                  # cheek blush
    cv.ellipse(420, 506, 16, 10, C("e58a8a"))
    # eyes: heavy-lidded, pupils slid hard sideways (away from the tear)
    for ex in (448, 568):
        cv.ellipse(ex, 384, 34, 30, C("ffffff"), OUT, 6)
        cv.ellipse(ex + 16, 380, 15, 17, C("2b1d16"))         # side-eye pupil
        cv.ellipse(ex + 21, 373, 5, 6, C("ffffff"))
        cv.poly([(ex - 36, 356), (ex + 36, 356), (ex + 34, 378),
                 (ex - 34, 378)], gold)                       # proud eyelid
        cv.curve((ex - 36, 372), (ex, 358), (ex + 36, 372), OUT, 6)
    # raised innocent brows
    cv.curve((406, 330), (448, 312), (490, 328), gold_d, 11)
    cv.curve((534, 328), (576, 312), (618, 330), gold_d, 11)
    # forehead fur tuft
    cv.poly([(472, 272), (496, 238), (512, 268), (532, 236), (552, 272),
             (512, 288)], gold, OUT, 5)

    # raised front leg (viewer left), drawn over the ear: the "whoa, not me" paw
    cv.line(446, 652, 330, 566, OUT, 88)
    cv.line(446, 652, 330, 566, gold, 72)
    cv.ellipse(312, 536, 60, 68, gold_l, OUT, 7)              # raised paw
    cv.ellipse(312, 554, 27, 31, C("d98a7a"), OUT, 4)         # main pad
    for tx, ty in ((272, 496), (312, 482), (352, 496)):
        cv.ellipse(tx, ty, 18, 22, C("d98a7a"), OUT, 4)       # toe beans

    # ---- evidence all over the innocent party
    cv.cloud(560, 268, 58)                                    # fluff wig
    cv.cloud(392, 330, 40)                                    # on the ear
    cv.cloud(640, 470, 42)                                    # on the other ear
    cv.cloud(466, 410, 20)                                    # on the nose tip
    cv.cloud(596, 884, 44)                                    # under planted paw
    cv.cloud(262, 470, 28)                                    # on raised paw
    cv.cloud(884, 700, 52)                                    # on the tail tip

    # ---- tilted halo of total innocence
    for r_off, col, wdt in ((0, OUT, 30), (0, C("f6c945"), 20)):
        pts = []
        for a in range(0, 361, 6):
            t = math.radians(a)
            x = 486 + 100 * math.cos(t)
            y = 202 + 29 * math.sin(t) + (x - 486) * -0.16    # jaunty tilt
            pts.append((x, y))
        cv.polyline(pts, col, wdt)
    for sx, sy, r in ((368, 196, 20), (664, 168, 16), (700, 300, 14),
                      (330, 470, 13)):
        cv.star(sx, sy, r, C("f6c945"))

    # ---- speech bubble: the whole defence, in two words
    cv.poly([(712, 188), (656, 262), (756, 204)], C("ffffff"), OUT, 6)
    cv.rrect(636, 48, 986, 196, 44, C("ffffff"), OUT, 7)
    draw_text(cv, "NOT ME.", 811, 122, 50, OUT)

    # ---- foreground: fluff drifts, paw-print trail from the sofa
    for cx, cy, s in ((118, 916, 86), (906, 922, 92), (196, 800, 56),
                      (838, 806, 58), (452, 958, 64), (640, 962, 58)):
        cv.cloud(cx, cy, s)
    for px, py, ang in ((196, 752, -20), (238, 812, 15), (188, 872, -15)):
        cv.ellipse(px, py, 20, 15, C("d9c8a8"))
        for dx in (-20, 0, 20):
            cv.ellipse(px + dx, py - 20, 8, 10, C("d9c8a8"))
    return cv


def encode_png(cv):
    raw = bytearray()
    buf = cv.buf
    for y in range(1024):
        raw.append(0)
        r0 = (2 * y) * W * 3
        r1 = (2 * y + 1) * W * 3
        row = bytearray(1024 * 3)
        for x in range(1024):
            i = x * 6
            o = x * 3
            for ch in range(3):
                row[o + ch] = (buf[r0 + i + ch] + buf[r0 + i + 3 + ch] +
                               buf[r1 + i + ch] + buf[r1 + i + 3 + ch] + 2) >> 2
        raw += row

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


def main():
    png = encode_png(scene())
    out = "/output/entry.png"
    try:
        os.makedirs("/output", exist_ok=True)
        with open(out, "wb") as f:
            f.write(png)
    except OSError:
        out = "entry.png"
        with open(out, "wb") as f:
            f.write(png)
    print(out, len(png))


if __name__ == "__main__":
    main()
