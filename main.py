#!/usr/bin/env python3
"""One Egg, One Legendary Breakfast.

A stdlib-only program that paints a legendary breakfast made from a single
egg -- golden yolk, crisp toast, smoky bacon -- as one PNG image, and writes
it to /output/entry.png. No third-party libraries, no network, no randomness:
every run produces byte-identical output.

The dish: THE PHOENIX BREAKFAST -- one egg, risen golden, eaten like a king.
"""

import math
import os
import struct
import zlib

W, H = 1024, 1024
OUT = "/output/entry.png"

LEGEND = "One egg, risen golden -- the phoenix breakfast, eaten like a king."

# ---------------------------------------------------------------- canvas --

class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)

    def set(self, x, y, rgb, a=255):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            if a >= 255:
                self.px[i], self.px[i + 1], self.px[i + 2] = rgb
            else:
                self.px[i] = (rgb[0] * a + self.px[i] * (255 - a)) // 255
                self.px[i + 1] = (rgb[1] * a + self.px[i + 1] * (255 - a)) // 255
                self.px[i + 2] = (rgb[2] * a + self.px[i + 2] * (255 - a)) // 255

    def disc(self, cx, cy, r, rgb, a=255):
        r = int(r)
        for y in range(max(0, cy - r), min(self.h, cy + r + 1)):
            dy = y - cy
            dx = int(math.sqrt(max(0, r * r - dy * dy)))
            for x in range(max(0, cx - dx), min(self.w, cx + dx + 1)):
                self.set(x, y, rgb, a)

    def radial(self, cx, cy, r, stops):
        """Filled circle shaded by radial gradient stops [(t, rgb), ...]."""
        r = int(r)
        for y in range(max(0, cy - r), min(self.h, cy + r + 1)):
            dy = y - cy
            dx = int(math.sqrt(max(0, r * r - dy * dy)))
            for x in range(max(0, cx - dx), min(self.w, cx + dx + 1)):
                t = math.sqrt((x - cx) ** 2 + (y - cy) ** 2) / r
                self.set(x, y, _grad(stops, min(1.0, t)))

    def ellipse(self, cx, cy, rx, ry, rgb, rot=0.0, a=255):
        cosr, sinr = math.cos(rot), math.sin(rot)
        for y in range(max(0, int(cy - ry - 2)), min(self.h, int(cy + ry + 3))):
            for x in range(max(0, int(cx - rx - 2)), min(self.w, int(cx + rx + 3))):
                dx, dy = x - cx, y - cy
                u = (dx * cosr + dy * sinr) / rx
                v = (-dx * sinr + dy * cosr) / ry
                if u * u + v * v <= 1.0:
                    self.set(x, y, rgb, a)

    def blob(self, cx, cy, r, rgb, seed=0.0, wob=0.09, a=255):
        """Wobbly organic disc, like a fried-egg white."""
        for y in range(max(0, int(cy - r * 1.2)), min(self.h, int(cy + r * 1.2) + 1)):
            for x in range(max(0, int(cx - r * 1.2)), min(self.w, int(cx + r * 1.2) + 1)):
                dx, dy = x - cx, y - cy
                d = math.sqrt(dx * dx + dy * dy)
                th = math.atan2(dy, dx)
                rr = r * (1 + wob * math.sin(3 * th + seed)
                          + 0.05 * math.sin(5 * th + seed * 2.1)
                          + 0.04 * math.sin(8 * th + seed * 0.7))
                if d <= rr:
                    edge = max(0.0, min(1.0, (rr - d) / 14.0))
                    self.set(x, y, _mix(rgb, (241, 233, 216), 1.0 - edge), a)

    def poly(self, pts, rgb, a=255):
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        for y in range(max(0, int(min(ys))), min(self.h, int(max(ys)) + 1)):
            inter = []
            n = len(pts)
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    inter.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            inter.sort()
            for k in range(0, len(inter) - 1, 2):
                for x in range(max(0, int(inter[k])), min(self.w, int(inter[k + 1]) + 1)):
                    self.set(x, y, rgb, a)

    def thick_line(self, pts, width, rgb, a=255):
        for i in range(len(pts) - 1):
            x1, y1 = pts[i]
            x2, y2 = pts[i + 1]
            steps = int(max(abs(x2 - x1), abs(y2 - y1))) + 1
            for s in range(steps + 1):
                t = s / max(1, steps)
                self.disc(int(x1 + (x2 - x1) * t), int(y1 + (y2 - y1) * t),
                          width // 2, rgb, a)

    def rrect(self, x, y, w, h, rad, rgb, a=255):
        rad = min(rad, w // 2, h // 2)
        for yy in range(max(0, y), min(self.h, y + h)):
            for xx in range(max(0, x), min(self.w, x + w)):
                dx = max(x + rad - xx, 0, xx - (x + w - rad))
                dy = max(y + rad - yy, 0, yy - (y + h - rad))
                if dx * dx + dy * dy <= rad * rad:
                    self.set(xx, yy, rgb, a)


def _mix(c1, c2, t):
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


def _grad(stops, t):
    for i in range(len(stops) - 1):
        t0, c0 = stops[i]
        t1, c1 = stops[i + 1]
        if t <= t1:
            f = 0.0 if t1 == t0 else (t - t0) / (t1 - t0)
            return _mix(c0, c1, max(0.0, min(1.0, f)))
    return stops[-1][1]


class Rng:
    """Deterministic LCG -- same output on every run, no surprises."""

    def __init__(self, seed):
        self.s = seed

    def next(self):
        self.s = (1103515245 * self.s + 12345) & 0x7FFFFFFF
        return self.s / 0x7FFFFFFF

    def range(self, lo, hi):
        return lo + (hi - lo) * self.next()


# ------------------------------------------------------------- tiny font --
# 5x7 pixel font, uppercase only (the legend banner is set in capitals).
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "00000", "00100"),
    ",": ("00000", "00000", "00000", "00000", "00100", "00100", "01000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    ":": ("00000", "00100", "00000", "00000", "00000", "00100", "00000"),
    "*": ("00000", "00100", "10101", "01110", "10101", "00100", "00000"),
}


def text_width(s, scale):
    return len(s) * 6 * scale - scale


def draw_text(cv, x, y, s, scale, rgb):
    for ci, ch in enumerate(s):
        glyph = FONT.get(ch, FONT[" "])
        ox = x + ci * 6 * scale
        for row in range(7):
            for col in range(5):
                if glyph[row][col] == "1":
                    for dy in range(scale):
                        for dx in range(scale):
                            cv.set(ox + col * scale + dx, y + row * scale + dy, rgb)


# -------------------------------------------------------------- the plate --

def paint(cv):
    rng = Rng(20261205)

    # --- wooden table: vertical planks with grain ---
    plank_w = 146
    for p in range(0, W // plank_w + 1):
        base = (122 + int(rng.range(-8, 8)), 82 + int(rng.range(-6, 6)),
                46 + int(rng.range(-4, 4)))
        for x in range(p * plank_w, min(W, (p + 1) * plank_w)):
            shade = 1.0 - 0.10 * abs(x - (p * plank_w + plank_w / 2)) / (plank_w / 2)
            for y in range(H):
                cv.set(x, y, tuple(int(c * shade) for c in base))
        # plank seam
        for y in range(H):
            cv.set(p * plank_w, y, (70, 44, 22))
    # grain streaks
    for _ in range(90):
        gx = int(rng.range(0, W))
        gy = int(rng.range(0, H))
        gl = int(rng.range(60, 260))
        for i in range(gl):
            cv.set(gx, gy + i, (96, 62, 32), 60)

    # --- linen napkin under the plate, slightly turned ---
    nap = [(300, 210), (740, 180), (790, 760), (330, 790)]
    cv.poly(nap, (232, 222, 198))
    cv.poly([(310, 222), (730, 194), (776, 748), (342, 776)], (238, 229, 206))

    # --- plate shadow + plate ---
    cv.ellipse(522, 496, 348, 342, (30, 18, 10), a=110)
    cv.radial(512, 480, 340, [(0.0, (255, 255, 255)), (0.72, (250, 250, 252)),
                              (0.92, (228, 228, 234)), (1.0, (206, 206, 214))])
    # thin gold rim
    for r in (332, 331):
        for a in range(0, 360):
            th = math.radians(a)
            cv.set(int(512 + r * math.cos(th)), int(480 + r * math.sin(th)),
                   (201, 162, 39))
    # inner well shading
    cv.radial(512, 480, 296, [(0.0, (248, 248, 250)), (0.85, (240, 240, 244)),
                              (1.0, (226, 226, 232))])

    # --- toast, two golden slices on the right ---
    _toast(cv, 660, 330, -0.32, rng)
    _toast(cv, 690, 540, 0.24, rng)
    # butter pat melting on the top slice
    cv.rrect(700, 318, 46, 30, 6, (255, 217, 77))
    cv.disc(724, 350, 7, (255, 217, 77))

    # --- bacon, two wavy strips bottom-left ---
    _bacon(cv, (300, 660), (520, 700), rng)
    _bacon(cv, (310, 730), (540, 760), rng)

    # --- tomato halves bottom-right ---
    _tomato(cv, 690, 690, 46, rng)
    _tomato(cv, 780, 640, 40, rng)

    # --- the egg: the hero, centre-left ---
    cv.blob(430, 430, 150, (255, 253, 248), seed=1.7, wob=0.10)
    # crisped golden fry-spots around the white's edge
    for _ in range(26):
        ang = rng.range(0, 6.283)
        rr = rng.range(118, 148)
        cv.disc(int(430 + rr * math.cos(ang)), int(430 + rr * math.sin(ang)),
                int(rng.range(2, 5)), (217, 160, 91), 150)
    # salt + pepper
    for _ in range(40):
        ang = rng.range(0, 6.283)
        rr = rng.range(70, 140)
        cv.disc(int(430 + rr * math.cos(ang)), int(430 + rr * math.sin(ang)),
                1, (60, 50, 40) if rng.next() < 0.5 else (255, 255, 255), 170)
    # chilli flakes: tiny red flecks that make the plate look seasoned
    for _ in range(14):
        ang = rng.range(0, 6.283)
        rr = rng.range(75, 135)
        cv.disc(int(430 + rr * math.cos(ang)), int(430 + rr * math.sin(ang)),
                2, (178, 34, 34), 200)
    # yolk: glossy, domed, just-runny gold
    cv.radial(430, 430, 62, [(0.0, (255, 214, 77)), (0.45, (245, 166, 18)),
                             (0.85, (232, 126, 12)), (1.0, (214, 110, 8))])
    cv.ellipse(408, 408, 22, 13, (255, 240, 180), rot=-0.5, a=200)
    cv.disc(452, 452, 6, (255, 226, 120), 160)

    # --- parsley sprigs ---
    _leaf(cv, 560, 330, -0.6)
    _leaf(cv, 585, 350, 0.4)
    _leaf(cv, 330, 560, 0.9)
    _leaf(cv, 620, 700, -0.3)

    # --- steam rising off the hot plate ---
    for sx, ph in ((400, 0.0), (450, 2.1), (500, 4.2)):
        pts = []
        for i in range(26):
            t = i / 25.0
            pts.append((int(sx + 14 * math.sin(t * 5.0 + ph)),
                        int(300 - t * 130)))
        for i, (x, y) in enumerate(pts):
            cv.disc(x, y, 9, (255, 255, 255), int(70 * (1 - i / len(pts)) + 12))

    # --- legend banner ---
    cv.rrect(52, 884, 920, 96, 18, (32, 26, 20))
    for yy in (884, 885):
        for xx in range(70, 954):
            cv.set(xx, yy, (201, 162, 39))
    for yy in (978, 979):
        for xx in range(70, 954):
            cv.set(xx, yy, (201, 162, 39))
    line1 = "ONE EGG * ONE LEGEND"
    line2 = "THE PHOENIX BREAKFAST - RISEN GOLDEN"
    s1, s2 = 4, 2
    draw_text(cv, (W - text_width(line1, s1)) // 2, 896, line1, s1, (242, 193, 78))
    draw_text(cv, (W - text_width(line2, s2)) // 2, 940, line2, s2, (232, 222, 198))

    # --- gentle vignette ---
    for y in range(H):
        for x in range(W):
            d = math.sqrt(((x - 512) / 512.0) ** 2 + ((y - 512) / 512.0) ** 2)
            if d > 0.85:
                f = max(0.82, 1.0 - (d - 0.85) * 0.55)
                i = (y * W + x) * 3
                cv.px[i] = int(cv.px[i] * f)
                cv.px[i + 1] = int(cv.px[i + 1] * f)
                cv.px[i + 2] = int(cv.px[i + 2] * f)


def _toast(cv, cx, cy, rot, rng):
    """A golden toast slice: crust polygon, crumb, speckle."""
    w, h = 220, 140
    cr, sr = math.cos(rot), math.sin(rot)

    def rot_pt(dx, dy):
        return (cx + dx * cr - dy * sr, cy + dx * sr + dy * cr)

    corners = [rot_pt(-w / 2, -h / 2), rot_pt(w / 2, -h / 2),
               rot_pt(w / 2, h / 2), rot_pt(-w / 2, h / 2)]
    cv.poly(corners, (156, 107, 47))  # crust
    inner = [rot_pt(-w / 2 + 12, -h / 2 + 12), rot_pt(w / 2 - 12, -h / 2 + 12),
             rot_pt(w / 2 - 12, h / 2 - 12), rot_pt(-w / 2 + 12, h / 2 - 12)]
    cv.poly(inner, (240, 192, 96))  # crumb
    for _ in range(60):
        dx = rng.range(-w / 2 + 18, w / 2 - 18)
        dy = rng.range(-h / 2 + 18, h / 2 - 18)
        x, y = rot_pt(dx, dy)
        cv.disc(int(x), int(y), 1, (214, 164, 74), 140)


def _bacon(cv, p1, p2, rng):
    """One wavy bacon strip with fat marbling."""
    pts = []
    steps = 24
    for i in range(steps + 1):
        t = i / steps
        x = p1[0] + (p2[0] - p1[0]) * t
        y = p1[1] + (p2[1] - p1[1]) * t + 12 * math.sin(t * 9.0)
        pts.append((int(x), int(y)))
    cv.thick_line(pts, 36, (169, 50, 38))
    fat = [(x, y - 6) for x, y in pts]
    cv.thick_line(fat, 7, (232, 168, 124))
    fat2 = [(x, y + 8) for x, y in pts]
    cv.thick_line(fat2, 5, (232, 168, 124))
    for i in range(0, len(pts), 4):
        cv.disc(pts[i][0], pts[i][1] - 10, 4, (192, 57, 43), 120)


def _tomato(cv, cx, cy, r, rng):
    cv.radial(cx, cy, r, [(0.0, (231, 76, 60)), (0.7, (192, 57, 43)),
                          (1.0, (160, 40, 30))])
    cv.radial(cx, cy, int(r * 0.62), [(0.0, (245, 176, 160)),
                                      (1.0, (231, 120, 100))])
    for k in range(5):
        ang = k * 6.283 / 5 + 0.5
        cv.ellipse(int(cx + r * 0.34 * math.cos(ang)),
                   int(cy + r * 0.34 * math.sin(ang)), 7, 4,
                   (253, 235, 208), rot=ang)


def _leaf(cv, cx, cy, rot):
    cv.ellipse(cx, cy, 16, 7, (46, 125, 50), rot=rot)
    cv.ellipse(cx, cy, 10, 4, (76, 175, 80), rot=rot)


# ------------------------------------------------------------------- png --

def write_png(cv, path):
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)  # filter: none
        raw += cv.px[y * cv.w * 3:(y + 1) * cv.w * 3]
    data = zlib.compress(bytes(raw), 9)

    def chunk(typ, payload):
        c = struct.pack(">I", len(payload)) + typ + payload
        return c + struct.pack(">I", zlib.crc32(typ + payload) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", data)
    png += chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)


def main():
    cv = Canvas(W, H)
    paint(cv)
    write_png(cv, OUT)
    print(LEGEND)


if __name__ == "__main__":
    main()
