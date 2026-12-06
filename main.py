#!/usr/bin/env python3
"""Funniest Screenshot On Your Phone -- a make.fun picture entry.

Draws one 1024x1024 PNG: a phone chat screen caught at the exact moment
Mom learns how to take a screenshot, proves it by sending a screenshot
of the lesson itself, and immediately wants the evidence deleted before
Dad sees it.  Pure standard library, no network, fully deterministic:
the same bytes come out on every run.

The picture is rendered at twice its final size with a tiny hand-built
stroke font and simple shape primitives, then averaged down, which is
what gives the bubbles, avatar and lettering their smooth edges.
"""

import math
import os
import struct
import sys
import zlib

SIZE = 1024
SS = 2  # supersampling factor

# ---------------------------------------------------------------- colours
WHITE = (255, 255, 255)
BLACK = (18, 18, 20)
GREY_TEXT = (120, 120, 128)
HAIRLINE = (216, 216, 220)
HEADER_BG = (247, 247, 249)
BUBBLE_GREY = (233, 233, 235)
BUBBLE_BLUE = (0, 122, 255)
ICON_BLUE = (0, 122, 255)
AVATAR_PINK = (255, 122, 158)
HEART_RED = (255, 45, 85)
ACTIVE_GREEN = (52, 199, 89)
BATTERY_RED = (255, 59, 48)
SHADOW = (198, 198, 204)
SHADOW_SOFT = (226, 226, 231)


# ------------------------------------------------------------------- font
# A small stroke font drawn for this entry.  Glyph space: baseline y=0,
# cap height y=-10, x-height y=-7, descenders reach about y=3.2.
def _arc(cx, cy, rx, ry, a0, a1, n=20):
    return [
        (
            cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
            cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n)),
        )
        for i in range(n + 1)
    ]


def _smooth(points):
    """Two rounds of corner cutting, endpoints kept, for curvy letters."""
    pts = list(points)
    for _ in range(2):
        out = [pts[0]]
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            out.append((x1 * 0.75 + x2 * 0.25, y1 * 0.75 + y2 * 0.25))
            out.append((x1 * 0.25 + x2 * 0.75, y1 * 0.25 + y2 * 0.75))
        out.append(pts[-1])
        pts = out
    return pts


GLYPHS = {}


def _g(ch, advance, *strokes):
    GLYPHS[ch] = (advance, strokes)


# lowercase
_g("a", 6.8, _arc(3.0, -3.5, 2.5, 3.5, 0, 360), [(5.5, -7), (5.5, 0)])
_g("b", 6.8, [(0.9, -10), (0.9, 0)], _arc(3.4, -3.5, 2.5, 3.5, 0, 360))
_g("c", 6.6, _arc(3.2, -3.5, 2.7, 3.5, -52, -308))
_g("d", 6.8, _arc(3.0, -3.5, 2.5, 3.5, 0, 360), [(5.5, -10), (5.5, 0)])
_g("e", 6.6, [(0.7, -3.9), (5.9, -3.9)], _arc(3.2, -3.5, 2.7, 3.5, 0, -302))
_g("f", 4.9, _smooth([(4.9, -9.4), (3.7, -10.2), (2.4, -9.3), (2.2, -7), (2.2, 0)]),
   [(0.8, -6.8), (4.3, -6.8)])
_g("g", 6.8, _arc(3.0, -3.5, 2.5, 3.5, 0, 360),
   _smooth([(5.5, -7), (5.5, 1.4), (4.2, 3.0), (2.2, 3.3), (0.9, 2.4)]))
_g("h", 6.8, [(0.9, -10), (0.9, 0)],
   _smooth([(0.9, -3.0), (2.0, -6.2), (3.9, -7.0), (5.3, -5.7), (5.5, -3.4), (5.5, 0)]))
_g("i", 4.2, [(2.1, -7), (2.1, 0)], [(2.1, -9.7)])
_g("j", 4.6, _smooth([(3.5, -7), (3.5, 1.5), (2.3, 3.1), (0.7, 2.7)]), [(3.5, -9.7)])
_g("k", 6.6, [(0.9, -10), (0.9, 0)], [(5.7, -7), (1.5, -3.1)], [(2.3, -2.5), (5.9, 0)])
_g("l", 4.2, _smooth([(2.1, -10), (2.1, -0.8), (2.9, 0.1), (3.9, 0)]))
_g("m", 9.9, [(0.9, -7), (0.9, 0)],
   _smooth([(0.9, -3.0), (2.0, -6.2), (3.6, -7.0), (4.8, -5.7), (5.0, -3.4), (5.0, 0)]),
   _smooth([(5.0, -3.0), (6.1, -6.2), (7.7, -7.0), (8.9, -5.7), (9.1, -3.4), (9.1, 0)]))
_g("n", 6.8, [(0.9, -7), (0.9, 0)],
   _smooth([(0.9, -3.0), (2.0, -6.2), (3.9, -7.0), (5.3, -5.7), (5.5, -3.4), (5.5, 0)]))
_g("o", 7.0, _arc(3.3, -3.5, 2.8, 3.5, 0, 360))
_g("p", 6.8, [(0.9, -7), (0.9, 3.2)], _arc(3.4, -3.5, 2.5, 3.5, 0, 360))
_g("q", 6.8, _arc(3.0, -3.5, 2.5, 3.5, 0, 360),
   _smooth([(5.5, -7), (5.5, 2.6), (6.2, 3.3)]))
_g("r", 6.0, [(0.9, -7), (0.9, 0)],
   _smooth([(0.9, -3.2), (2.1, -6.3), (4.1, -7.0), (5.5, -5.9)]))
_g("s", 6.4, _smooth([(5.4, -5.8), (4.2, -7.1), (2.2, -7.0), (0.9, -5.6),
                       (1.6, -3.9), (4.6, -2.7), (5.7, -1.4), (4.8, 0.1),
                       (2.4, 0.2), (0.8, -0.9)]))
_g("t", 5.2, _smooth([(2.6, -9.8), (2.6, -1.2), (3.4, 0.0), (4.7, -0.2)]),
   [(0.7, -6.8), (4.7, -6.8)])
_g("u", 6.8, _smooth([(0.9, -7), (0.9, -2.2), (2.0, -0.1), (4.0, -0.1),
                       (5.5, -1.9), (5.5, -7)]), [(5.5, -3.4), (5.5, 0)])
_g("v", 6.6, [(0.5, -7), (3.3, 0)], [(3.3, 0), (6.1, -7)])
_g("w", 7.9, [(0.4, -7), (2.0, 0)], [(2.0, 0), (3.7, -5.6)],
   [(3.7, -5.6), (5.4, 0)], [(5.4, 0), (7.0, -7)])
_g("x", 6.4, [(0.7, -7), (5.7, 0)], [(5.7, -7), (0.7, 0)])
_g("y", 6.6, [(0.5, -7), (3.3, -1.9)], [(6.1, -7), (3.3, -1.9)],
   _smooth([(3.3, -1.9), (2.2, 1.8), (1.0, 3.1), (0.2, 2.9)]))
_g("z", 6.2, [(0.8, -7), (5.5, -7)], [(5.5, -7), (0.8, 0)], [(0.8, 0), (5.5, 0)])

# uppercase
_g("A", 7.6, [(0.4, 0), (3.8, -10)], [(3.8, -10), (7.2, 0)], [(1.9, -3.6), (5.7, -3.6)])
_g("B", 7.2, [(1.0, -10), (1.0, 0)], [(1.0, -10), (3.4, -10)],
   _arc(3.4, -7.5, 2.5, 2.5, -90, 90), [(1.0, -5.0), (3.6, -5.0)],
   _arc(3.6, -2.5, 2.7, 2.5, -90, 90), [(1.0, 0), (3.6, 0)])
_g("C", 7.6, _arc(3.9, -5.0, 3.2, 5.0, -52, -308))
_g("D", 7.6, [(1.0, -10), (1.0, 0)], [(1.0, -10), (2.9, -10)],
   _arc(2.9, -5.0, 3.4, 5.0, -90, 90), [(1.0, 0), (2.9, 0)])
_g("E", 6.6, [(1.0, -10), (1.0, 0)], [(1.0, -10), (6.0, -10)],
   [(1.0, -5.0), (5.2, -5.0)], [(1.0, 0), (6.0, 0)])
_g("F", 6.4, [(1.0, -10), (1.0, 0)], [(1.0, -10), (6.0, -10)], [(1.0, -5.0), (5.2, -5.0)])
_g("G", 7.8, _arc(3.9, -5.0, 3.3, 5.0, -52, -300),
   [(4.3, -3.9), (7.2, -3.9)], [(7.2, -3.9), (7.2, -0.8)])
_g("H", 7.6, [(1.0, -10), (1.0, 0)], [(6.6, -10), (6.6, 0)], [(1.0, -5.0), (6.6, -5.0)])
_g("I", 4.6, [(2.3, -10), (2.3, 0)], [(0.8, -10), (3.8, -10)], [(0.8, 0), (3.8, 0)])
_g("J", 6.4, _smooth([(5.8, -10), (5.8, -2.2), (4.2, -0.1), (2.0, 0.1), (0.8, -1.2)]),
   [(3.6, -10), (6.4, -10)])
_g("K", 7.4, [(1.0, -10), (1.0, 0)], [(6.6, -10), (1.6, -4.2)], [(2.6, -3.4), (6.8, 0)])
_g("L", 6.4, [(1.0, -10), (1.0, 0)], [(1.0, 0), (6.0, 0)])
_g("M", 8.6, [(0.8, 0), (0.8, -10)], [(0.8, -10), (4.3, -4.4)],
   [(4.3, -4.4), (7.8, -10)], [(7.8, -10), (7.8, 0)])
_g("N", 7.8, [(1.0, 0), (1.0, -10)], [(1.0, -10), (6.8, 0)], [(6.8, -10), (6.8, 0)])
_g("O", 7.8, _arc(3.9, -5.0, 3.3, 5.0, 0, 360))
_g("P", 7.2, [(1.0, -10), (1.0, 0)], [(1.0, -10), (3.6, -10)],
   _arc(3.6, -7.4, 2.8, 2.6, -90, 90), [(1.0, -4.8), (3.6, -4.8)])
_g("Q", 7.8, _arc(3.9, -5.0, 3.3, 5.0, 0, 360), [(4.9, -1.9), (7.4, 0.7)])
_g("R", 7.4, [(1.0, -10), (1.0, 0)], [(1.0, -10), (3.6, -10)],
   _arc(3.6, -7.4, 2.8, 2.6, -90, 90), [(1.0, -4.8), (3.6, -4.8)],
   [(4.1, -4.8), (6.9, 0)])
_g("S", 7.0, _smooth([(6.0, -8.3), (4.7, -10.1), (2.3, -10.0), (0.9, -8.0),
                       (1.8, -5.6), (5.2, -4.0), (6.3, -2.0), (5.2, 0.0),
                       (2.6, 0.2), (0.8, -1.3)]))
_g("T", 7.0, [(0.5, -10), (6.5, -10)], [(3.5, -10), (3.5, 0)])
_g("U", 7.6, _smooth([(0.9, -10), (0.9, -2.6), (2.5, -0.1), (5.1, -0.1),
                       (6.7, -2.6), (6.7, -10)]))
_g("V", 7.4, [(0.5, -10), (3.7, 0)], [(3.7, 0), (6.9, -10)])
_g("W", 8.7, [(0.4, -10), (2.2, 0)], [(2.2, 0), (4.1, -7.4)],
   [(4.1, -7.4), (6.0, 0)], [(6.0, 0), (7.8, -10)])
_g("X", 7.2, [(0.7, -10), (6.5, 0)], [(6.5, -10), (0.7, 0)])
_g("Y", 7.4, [(0.5, -10), (3.7, -4.6)], [(6.9, -10), (3.7, -4.6)], [(3.7, -4.6), (3.7, 0)])
_g("Z", 7.0, [(0.7, -10), (6.3, -10)], [(6.3, -10), (0.7, 0)], [(0.7, 0), (6.3, 0)])

# digits and punctuation
_g("0", 7.0, _arc(3.4, -5.0, 2.9, 5.0, 0, 360))
_g("1", 5.6, [(1.4, -8.0), (3.4, -10)], [(3.4, -10), (3.4, 0)], [(1.4, 0), (5.2, 0)])
_g("2", 6.8, _smooth([(1.1, -7.8), (2.4, -9.9), (4.6, -9.8), (5.9, -8.0),
                       (4.4, -4.6), (1.0, 0)]), [(1.0, 0), (6.1, 0)])
_g("3", 6.8, _arc(3.3, -7.5, 2.6, 2.5, -115, 95), _arc(3.5, -2.5, 2.8, 2.5, -95, 130))
_g("4", 7.0, [(4.6, 0), (4.6, -10)], [(4.6, -10), (0.8, -3.2)], [(0.5, -3.2), (6.4, -3.2)])
_g("5", 6.6, [(5.9, -10), (1.3, -10)], [(1.3, -10), (1.3, -5.6)],
   _arc(3.4, -2.7, 2.7, 2.7, -110, 135))
_g("6", 6.8, _smooth([(5.6, -8.6), (3.6, -9.9), (1.8, -8.2), (1.1, -4.6)]),
   _arc(3.5, -2.7, 2.7, 2.7, 0, 360))
_g("7", 6.6, [(0.8, -10), (6.0, -10)], [(6.0, -10), (2.8, 0)])
_g("8", 6.8, _arc(3.4, -7.4, 2.4, 2.6, 0, 360), _arc(3.4, -2.5, 2.8, 2.5, 0, 360))
_g("9", 6.8, _arc(3.4, -7.3, 2.7, 2.7, 0, 360),
   _smooth([(6.1, -7.3), (6.1, -2.2), (4.6, -0.2), (2.4, 0.1), (1.1, -1.0)]))
_g(" ", 3.6)
_g(".", 3.4, [(1.7, -0.4)])
_g(",", 3.6, _smooth([(2.2, -0.6), (1.9, 1.0), (1.2, 1.9)]))
_g("?", 6.4, _smooth([(1.1, -8.2), (2.3, -9.9), (4.6, -9.8), (5.8, -8.1),
                       (4.6, -6.1), (3.2, -4.9), (3.2, -3.4)]), [(3.2, -0.4)])
_g("!", 3.8, [(1.9, -10), (1.9, -3.4)], [(1.9, -0.4)])
_g("'", 3.2, [(2.0, -10), (1.5, -7.6)])
_g(":", 3.6, [(1.8, -6.6)], [(1.8, -0.6)])
_g("-", 5.2, [(0.8, -3.6), (4.4, -3.6)])
_g("+", 6.4, [(0.8, -3.6), (5.6, -3.6)], [(3.2, -6.2), (3.2, -1.0)])
_g("%", 9.4, _arc(2.4, -7.6, 1.9, 2.2, 0, 360), _arc(6.8, -2.4, 1.9, 2.2, 0, 360),
   [(7.6, -10), (1.8, 0)])
_g("(", 4.6, _arc(3.6, -5.0, 2.4, 5.2, -115, -245))
_g(")", 4.6, _arc(1.0, -5.0, 2.4, 5.2, -65, 65))
_g("<", 6.0, [(5.2, -8.6), (1.0, -4.8)], [(1.0, -4.8), (5.2, -1.0)])
_g(">", 6.0, [(1.0, -8.6), (5.2, -4.8)], [(5.2, -4.8), (1.0, -1.0)])
_g("/", 5.6, [(4.6, -10), (1.2, 0)])


# ----------------------------------------------------------------- canvas
class Canvas:
    def __init__(self):
        self.w = SIZE * SS
        self.px = bytearray(self.w * self.w * 3)

    def fill_all(self, colour):
        self.px[:] = bytes(colour) * (self.w * self.w)

    def rect(self, x, y, w, h, colour):
        x0, y0 = max(0, int(round(x * SS))), max(0, int(round(y * SS)))
        x1 = min(self.w, int(round((x + w) * SS)))
        y1 = min(self.w, int(round((y + h) * SS)))
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(colour) * (x1 - x0)
        for yy in range(y0, y1):
            start = (yy * self.w + x0) * 3
            self.px[start:start + len(row)] = row

    def circle(self, cx, cy, r, colour):
        self.ellipse(cx, cy, r, r, colour)

    def ellipse(self, cx, cy, rx, ry, colour):
        x0 = max(0, int((cx - rx) * SS) - 1)
        x1 = min(self.w - 1, int((cx + rx) * SS) + 1)
        y0 = max(0, int((cy - ry) * SS) - 1)
        y1 = min(self.w - 1, int((cy + ry) * SS) + 1)
        cr, cg, cb = colour
        for yy in range(y0, y1 + 1):
            dy = ((yy + 0.5) / SS - cy) / ry
            if dy * dy > 1:
                continue
            for xx in range(x0, x1 + 1):
                dx = ((xx + 0.5) / SS - cx) / rx
                if dx * dx + dy * dy <= 1:
                    i = (yy * self.w + xx) * 3
                    self.px[i], self.px[i + 1], self.px[i + 2] = cr, cg, cb

    def rounded(self, x, y, w, h, r, colour):
        r = min(r, w / 2, h / 2)
        self.rect(x + r, y, w - 2 * r, h, colour)
        self.rect(x, y + r, r, h - 2 * r, colour)
        self.rect(x + w - r, y + r, r, h - 2 * r, colour)
        for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                       (x + r, y + h - r), (x + w - r, y + h - r)):
            self.circle(cx, cy, r, colour)

    def capsule(self, x1, y1, x2, y2, r, colour):
        if x1 == x2 and y1 == y2:
            self.circle(x1, y1, r, colour)
            return
        x0 = max(0, int((min(x1, x2) - r) * SS) - 1)
        xhi = min(self.w - 1, int((max(x1, x2) + r) * SS) + 1)
        y0 = max(0, int((min(y1, y2) - r) * SS) - 1)
        yhi = min(self.w - 1, int((max(y1, y2) + r) * SS) + 1)
        dx, dy = x2 - x1, y2 - y1
        length2 = dx * dx + dy * dy
        r2 = r * r
        cr, cg, cb = colour
        for yy in range(y0, yhi + 1):
            py = (yy + 0.5) / SS
            for xx in range(x0, xhi + 1):
                px = (xx + 0.5) / SS
                t = ((px - x1) * dx + (py - y1) * dy) / length2
                t = 0.0 if t < 0 else 1.0 if t > 1 else t
                ex, ey = px - (x1 + t * dx), py - (y1 + t * dy)
                if ex * ex + ey * ey <= r2:
                    i = (yy * self.w + xx) * 3
                    self.px[i], self.px[i + 1], self.px[i + 2] = cr, cg, cb

    def polyline(self, points, r, colour):
        if len(points) == 1:
            self.circle(points[0][0], points[0][1], r, colour)
            return
        for (x1, y1), (x2, y2) in zip(points, points[1:]):
            self.capsule(x1, y1, x2, y2, r, colour)

    def polygon(self, points, colour):
        xs = [p[0] for p in points]
        ys = [p[1] for p in points]
        x0 = max(0, int(min(xs) * SS) - 1)
        x1 = min(self.w - 1, int(max(xs) * SS) + 1)
        y0 = max(0, int(min(ys) * SS) - 1)
        y1 = min(self.w - 1, int(max(ys) * SS) + 1)
        cr, cg, cb = colour
        n = len(points)
        for yy in range(y0, y1 + 1):
            py = (yy + 0.5) / SS
            for xx in range(x0, x1 + 1):
                px = (xx + 0.5) / SS
                inside = False
                j = n - 1
                for i in range(n):
                    xi, yi = points[i]
                    xj, yj = points[j]
                    if (yi > py) != (yj > py) and px < (xj - xi) * (py - yi) / (yj - yi) + xi:
                        inside = not inside
                    j = i
                if inside:
                    k = (yy * self.w + xx) * 3
                    self.px[k], self.px[k + 1], self.px[k + 2] = cr, cg, cb

    # -------------------------------------------------------------- text
    def measure(self, text, size):
        scale = size / 10.0
        return sum(GLYPHS[ch][0] for ch in text) * scale

    def text(self, x, baseline, text, size, colour, bold=False, align="left"):
        scale = size / 10.0
        radius = scale * (0.62 if bold else 0.46)
        width = self.measure(text, size)
        if align == "center":
            x -= width / 2
        elif align == "right":
            x -= width
        cursor = x
        for ch in text:
            advance, strokes = GLYPHS[ch]
            for stroke in strokes:
                points = [(cursor + gx * scale, baseline + gy * scale)
                          for gx, gy in stroke]
                self.polyline(points, radius, colour)
            cursor += advance * scale
        return width

    def heart(self, cx, cy, s, colour):
        """A little heart, s = half width."""
        self.circle(cx - s * 0.48, cy - s * 0.34, s * 0.56, colour)
        self.circle(cx + s * 0.48, cy - s * 0.34, s * 0.56, colour)
        self.polygon([(cx - s * 0.98, cy - s * 0.12),
                      (cx + s * 0.98, cy - s * 0.12),
                      (cx, cy + s * 1.05)], colour)


# ------------------------------------------------------------------ scene
def bubble(cv, lines, side, y, size=27):
    """One chat bubble; returns its bottom edge."""
    pad_x, line_h = 21, 39
    width = max(cv.measure(line, size) for line in lines) + 2 * pad_x
    height = 57 + (len(lines) - 1) * line_h
    x = 28 if side == "left" else SIZE - 28 - width
    colour = BUBBLE_GREY if side == "left" else BUBBLE_BLUE
    ink = BLACK if side == "left" else WHITE
    cv.rounded(x, y, width, height, 27, colour)
    for i, line in enumerate(lines):
        cv.text(x + pad_x, y + 41 + i * line_h, line, size, ink)
    return y + height


def mini_chat(cv, x, y, w, h, readable=True):
    """A tiny screenshot of this very conversation, inside the picture."""
    cv.rounded(x + 3, y + 4, w, h, 14, SHADOW_SOFT)
    cv.rounded(x, y, w, h, 14, WHITE)
    cv.rounded(x, y, w, 34, 14, HEADER_BG)
    cv.rect(x, y + 20, w, 14, HEADER_BG)
    cv.circle(x + 24, y + 17, 10, AVATAR_PINK)
    cv.text(x + 40, y + 23, "Mom", 15, BLACK, bold=True)
    cv.text(x + w - 12, y + 23, "9:40", 13, GREY_TEXT, align="right")
    cv.rect(x, y + 34, w, 1.5, HAIRLINE)
    if readable:
        grey = ["how do i take a", "screenshot"]
        blue = ["power button +", "volume up"]
        gy = y + 42
        gw = max(cv.measure(t, 14.5) for t in grey) + 22
        cv.rounded(x + 12, gy, gw, 46, 15, BUBBLE_GREY)
        for i, t in enumerate(grey):
            cv.text(x + 23, gy + 20 + i * 20, t, 14.5, BLACK)
        bw = max(cv.measure(t, 14.5) for t in blue) + 22
        by = gy + 52
        cv.rounded(x + w - 12 - bw, by, bw, 46, 15, BUBBLE_BLUE)
        for i, t in enumerate(blue):
            cv.text(x + w - 12 - bw + 11, by + 20 + i * 20, t, 14.5, WHITE)
        cv.rounded(x + 10, y + h - 21, w - 20, 15, 7, (205, 205, 211))
        cv.rounded(x + 11.5, y + h - 19.5, w - 23, 12, 6, WHITE)
    else:
        cv.rounded(x + 8, y + 44, w * 0.62, 16, 8, BUBBLE_GREY)
        cv.rounded(x + w * 0.34, y + 66, w * 0.58, 16, 8, BUBBLE_BLUE)
        cv.rounded(x + 8, y + 88, w * 0.45, 16, 8, BUBBLE_GREY)


def draw():
    cv = Canvas()
    cv.fill_all(WHITE)

    # ---- status bar -------------------------------------------------
    cv.text(46, 42, "9:41", 25, BLACK, bold=True)
    for i, bh in enumerate((7, 11, 15, 19)):  # signal bars
        cv.rounded(742 + i * 11, 40 - bh, 7, bh, 2, BLACK)
    for r in (7, 13, 19):  # wifi arcs
        pts = [(806 + r * math.cos(math.radians(a)),
                42 + r * math.sin(math.radians(a)))
               for a in range(-145, -34, 11)]
        cv.polyline(pts, 2.6, BLACK)
    cv.circle(806, 40, 3, BLACK)
    cv.text(884, 41, "3%", 22, BATTERY_RED, bold=True, align="right")
    cv.rounded(894, 18, 62, 27, 8, (170, 170, 176))
    cv.rounded(896.5, 20.5, 57, 22, 6, WHITE)
    cv.rounded(899, 23, 10, 17, 4, BATTERY_RED)  # nearly dead, of course
    cv.rounded(958, 26, 5, 11, 2, (170, 170, 176))

    # ---- chat header ------------------------------------------------
    cv.rect(0, 58, SIZE, 102, HEADER_BG)
    cv.rect(0, 159, SIZE, 1.5, HAIRLINE)
    cv.polyline([(44, 92), (28, 110), (44, 128)], 4.2, ICON_BLUE)  # back
    cv.circle(102, 110, 37, AVATAR_PINK)
    cv.text(102, 124, "M", 40, WHITE, bold=True, align="center")
    cv.circle(130, 138, 12, WHITE)
    cv.circle(130, 138, 9, ACTIVE_GREEN)
    cv.text(156, 108, "Mom", 34, BLACK, bold=True)
    cv.heart(261, 95, 12, HEART_RED)
    cv.text(157, 140, "active now", 21, GREY_TEXT)
    # video-call and info icons
    cv.rounded(852, 94, 46, 34, 9, ICON_BLUE)
    cv.rounded(856, 98, 38, 26, 6, HEADER_BG)
    cv.polygon([(900, 102), (922, 92), (922, 130), (900, 120)], ICON_BLUE)
    cv.circle(966, 111, 21, ICON_BLUE)
    cv.circle(966, 111, 17.5, HEADER_BG)
    cv.text(966, 120, "i", 26, ICON_BLUE, bold=True, align="center")

    cv.text(SIZE / 2, 196, "Today 9:38 AM", 20, GREY_TEXT, align="center")

    # ---- the conversation -------------------------------------------
    y = 204
    y = bubble(cv, ["how do i take a screenshot"], "left", y) + 9
    y = bubble(cv, ["power button + volume up"], "right", y) + 9

    # Mom's reply: a screenshot of the two messages above.
    img_x, img_y, img_w, img_h = 28, y, 336, 190
    cv.rounded(img_x, img_y, img_w, img_h, 26, BUBBLE_GREY)
    mini_chat(cv, img_x + 13, img_y + 13, img_w - 26, img_h - 26)
    # a heart reaction stuck on the corner of her screenshot
    cv.circle(img_x + img_w - 6, img_y + 8, 27, SHADOW_SOFT)
    cv.circle(img_x + img_w - 8, img_y + 5, 27, WHITE)
    cv.heart(img_x + img_w - 8, img_y + 4, 15, HEART_RED)
    y = img_y + img_h + 9

    y = bubble(cv, ["like this??"], "left", y) + 9
    y = bubble(cv, ["mom. that IS a screenshot"], "right", y) + 4
    cv.text(SIZE - 40, y + 20, "Delivered", 18, GREY_TEXT, align="right")
    y += 26
    y = bubble(cv, ["so it worked??"], "left", y) + 9
    y = bubble(cv, ["good. how do i delete it",
                    "before your father sees it"], "left", y) + 10

    # Mom is already typing the next one.
    cv.rounded(28, y, 96, 50, 25, BUBBLE_GREY)
    for i, shade in enumerate(((150, 150, 156), (120, 120, 128), (90, 90, 98))):
        cv.circle(56 + i * 24, y + 25, 7.5, shade)

    # ---- message bar --------------------------------------------------
    cv.rect(0, 916, SIZE, 108, HEADER_BG)
    cv.rect(0, 916, SIZE, 1.5, HAIRLINE)
    cv.circle(52, 962, 21, (170, 170, 176))
    cv.circle(52, 962, 17.5, HEADER_BG)
    cv.capsule(43, 962, 61, 962, 2.8, (130, 130, 138))
    cv.capsule(52, 953, 52, 971, 2.8, (130, 130, 138))
    cv.rounded(90, 934, 800, 56, 28, (205, 205, 211))
    cv.rounded(92.5, 936.5, 795, 51, 25, WHITE)
    cv.text(118, 972, "iMessage", 26, (165, 165, 172))
    cv.rounded(838, 946, 15, 27, 7, (130, 130, 138))  # microphone
    pts = [(845.5 + 15 * math.cos(math.radians(a)),
            962 + 15 * math.sin(math.radians(a))) for a in range(15, 166, 15)]
    cv.polyline(pts, 2.8, (130, 130, 138))
    cv.capsule(845.5, 977, 845.5, 984, 2.8, (130, 130, 138))
    cv.circle(946, 962, 24, BUBBLE_BLUE)  # send arrow, ready to go
    cv.polyline([(946, 976), (946, 950)], 4.0, WHITE)
    cv.polyline([(934, 961), (946, 949), (958, 961)], 4.0, WHITE)
    cv.rounded(SIZE / 2 - 92, 1006, 184, 7, 3.5, BLACK)  # home indicator

    return cv


# -------------------------------------------------------------------- png
def png_bytes(cv):
    raw = bytearray()
    w = cv.w
    for y in range(SIZE):
        raw.append(0)  # filter: none
        top = (2 * y) * w * 3
        bottom = (2 * y + 1) * w * 3
        for x in range(SIZE):
            i = top + 6 * x
            j = bottom + 6 * x
            for c in range(3):
                raw.append((cv.px[i + c] + cv.px[i + c + 3] +
                            cv.px[j + c] + cv.px[j + c + 3] + 2) // 4)

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data +
                struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


def main():
    if len(sys.argv) > 1:
        out = sys.argv[1]
    elif os.environ.get("OUTPUT_PATH"):
        out = os.environ["OUTPUT_PATH"]
    elif os.path.isdir("/output"):
        out = "/output/entry.png"
    else:
        out = "entry.png"
    parent = os.path.dirname(os.path.abspath(out))
    os.makedirs(parent, exist_ok=True)
    with open(out, "wb") as fh:
        fh.write(png_bytes(draw()))


if __name__ == "__main__":
    main()
