#!/usr/bin/env python3
"""Sum up 4 December 2026 world news in one image.

Standard library only. Draws a 1024x1024 newspaper front page with a
5x7 bitmap font, encodes it as PNG, and writes it to
$MAKEFUN_OUTPUT_DIR/entry.png (default /output/entry.png).
No network. Same input gives the same bytes on every run.
"""

import binascii
import os
import struct
import zlib

W = 1024
H = 1024

NAVY = (11, 31, 58)
RED = (192, 57, 43)
TEAL = (14, 124, 123)
AMBER = (217, 142, 0)
DARK = (20, 20, 20)
GREY = (90, 90, 90)
LIGHT = (235, 238, 242)
WHITE = (255, 255, 255)
SEA = (38, 92, 140)
SKY = (190, 220, 240)

# 5x7 bitmap font: each glyph is 7 rows, each row a 5-bit mask.
FONT = {
    'A': (0x0E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11),
    'B': (0x1E, 0x11, 0x11, 0x1E, 0x11, 0x11, 0x1E),
    'C': (0x0E, 0x11, 0x10, 0x10, 0x10, 0x11, 0x0E),
    'D': (0x1E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x1E),
    'E': (0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x1F),
    'F': (0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x10),
    'G': (0x0E, 0x11, 0x10, 0x17, 0x11, 0x11, 0x0F),
    'H': (0x11, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11),
    'I': (0x0E, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E),
    'J': (0x07, 0x02, 0x02, 0x02, 0x02, 0x12, 0x0C),
    'K': (0x11, 0x12, 0x14, 0x18, 0x14, 0x12, 0x11),
    'L': (0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x1F),
    'M': (0x11, 0x1B, 0x15, 0x15, 0x11, 0x11, 0x11),
    'N': (0x11, 0x19, 0x15, 0x13, 0x11, 0x11, 0x11),
    'O': (0x0E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E),
    'P': (0x1E, 0x11, 0x11, 0x1E, 0x10, 0x10, 0x10),
    'Q': (0x0E, 0x11, 0x11, 0x11, 0x15, 0x12, 0x0D),
    'R': (0x1E, 0x11, 0x11, 0x1E, 0x14, 0x12, 0x11),
    'S': (0x0F, 0x10, 0x10, 0x0E, 0x01, 0x01, 0x1E),
    'T': (0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04),
    'U': (0x11, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E),
    'V': (0x11, 0x11, 0x11, 0x11, 0x11, 0x0A, 0x04),
    'W': (0x11, 0x11, 0x11, 0x15, 0x15, 0x1B, 0x11),
    'X': (0x11, 0x11, 0x0A, 0x04, 0x0A, 0x11, 0x11),
    'Y': (0x11, 0x11, 0x0A, 0x04, 0x04, 0x04, 0x04),
    'Z': (0x1F, 0x01, 0x02, 0x04, 0x08, 0x10, 0x1F),
    '0': (0x0E, 0x11, 0x13, 0x15, 0x19, 0x11, 0x0E),
    '1': (0x04, 0x0C, 0x04, 0x04, 0x04, 0x04, 0x0E),
    '2': (0x0E, 0x11, 0x01, 0x06, 0x08, 0x10, 0x1F),
    '3': (0x1F, 0x02, 0x04, 0x02, 0x01, 0x11, 0x0E),
    '4': (0x02, 0x06, 0x0A, 0x12, 0x1F, 0x02, 0x02),
    '5': (0x1F, 0x10, 0x1E, 0x01, 0x01, 0x11, 0x0E),
    '6': (0x06, 0x08, 0x10, 0x1E, 0x11, 0x11, 0x0E),
    '7': (0x1F, 0x01, 0x02, 0x04, 0x08, 0x08, 0x08),
    '8': (0x0E, 0x11, 0x11, 0x0E, 0x11, 0x11, 0x0E),
    '9': (0x0E, 0x11, 0x11, 0x0F, 0x01, 0x02, 0x0C),
    ' ': (0, 0, 0, 0, 0, 0, 0),
    '.': (0, 0, 0, 0, 0, 0x0C, 0x0C),
    ',': (0, 0, 0, 0, 0x0C, 0x04, 0x08),
    '-': (0, 0, 0, 0x0E, 0, 0, 0),
    "'": (0x04, 0x04, 0x08, 0, 0, 0, 0),
    '"': (0x0A, 0x0A, 0, 0, 0, 0, 0),
    '/': (0x01, 0x01, 0x02, 0x04, 0x08, 0x10, 0x10),
    '(': (0x02, 0x04, 0x08, 0x08, 0x08, 0x04, 0x02),
    ')': (0x08, 0x04, 0x02, 0x02, 0x02, 0x04, 0x08),
    '$': (0x04, 0x0F, 0x14, 0x0E, 0x05, 0x1E, 0x04),
    '%': (0x19, 0x19, 0x02, 0x04, 0x08, 0x13, 0x13),
    '&': (0x0C, 0x12, 0x14, 0x08, 0x15, 0x12, 0x0D),
    '?': (0x0E, 0x11, 0x01, 0x02, 0x04, 0x00, 0x04),
    '!': (0x04, 0x04, 0x04, 0x04, 0x04, 0x00, 0x04),
    ':': (0, 0x0C, 0x0C, 0, 0x0C, 0x0C, 0),
    ';': (0, 0x0C, 0x0C, 0, 0x0C, 0x04, 0x08),
    '+': (0, 0x04, 0x04, 0x0E, 0x04, 0x04, 0),
    '=': (0, 0, 0x1F, 0, 0x1F, 0, 0),
    '*': (0, 0x04, 0x15, 0x0E, 0x15, 0x04, 0),
}


class Canvas:
    def __init__(self):
        self.px = bytearray(b'\xff' * (W * H * 3))

    def set(self, x, y, color):
        if 0 <= x < W and 0 <= y < H:
            i = (y * W + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = color

    def rect(self, x, y, w, h, color):
        for yy in range(max(0, y), min(H, y + h)):
            base = (yy * W + max(0, x)) * 3
            for xx in range(max(0, x), min(W, x + w)):
                i = (yy * W + xx) * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = color

    def circle(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.set(xx, yy, color)

    def line(self, x0, y0, x1, y1, color, thick=1):
        dx = x1 - x0
        dy = y1 - y0
        steps = max(abs(dx), abs(dy), 1)
        for s in range(steps + 1):
            x = x0 + dx * s // steps
            y = y0 + dy * s // steps
            for a in range(thick):
                for b in range(thick):
                    self.set(x + a, y + b, color)

    def text(self, x, y, s, scale, color):
        s = s.upper()
        cx = x
        for ch in s:
            glyph = FONT.get(ch, FONT[' '])
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits & (1 << (4 - col)):
                        self.rect(cx + col * scale, y + row * scale,
                                  scale, scale, color)
            cx += 6 * scale
        return cx

    def text_width(self, s, scale):
        return len(s.upper()) * 6 * scale - scale

    def wrap(self, x, y, text, scale, color, max_w, line_gap=4):
        words = text.upper().split(' ')
        lines = []
        cur = ''
        for word in words:
            trial = (cur + ' ' + word).strip()
            if self.text_width(trial, scale) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        yy = y
        for ln in lines:
            self.text(x, yy, ln, scale, color)
            yy += 7 * scale + line_gap
        return yy


def png_bytes(canvas):
    def chunk(kind, data):
        out = struct.pack('>I', len(data)) + kind + data
        return out + struct.pack('>I', binascii.crc32(kind + data) & 0xFFFFFFFF)

    ihdr = struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0)
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += canvas.px[y * W * 3:(y + 1) * W * 3]
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr)
            + chunk(b'IDAT', zlib.compress(bytes(raw), 6))
            + chunk(b'IEND', b''))


def draw_ship(c, x, y, w, h):
    # Sea, hull, containers, smoke and a burst of fire.
    c.rect(x, y + h - 40, w, 40, SEA)
    c.rect(x + 20, y + h - 90, w - 40, 50, (60, 60, 60))
    c.rect(x + 30, y + h - 130, 70, 40, RED)
    c.rect(x + 110, y + h - 130, 70, 40, TEAL)
    c.rect(x + 190, y + h - 130, 70, 40, AMBER)
    c.rect(x + 60, y + h - 170, 30, 40, WHITE)
    c.line(x + 75, y + h - 170, x + 75, y + h - 200, DARK, 4)
    cx, cy = x + w - 70, y + 60
    for dx, dy in ((-40, -20), (40, -30), (-10, -45), (30, 25), (-35, 30)):
        c.line(cx, cy, cx + dx, cy + dy, (255, 160, 0), 6)
    c.circle(cx, cy, 26, (255, 200, 0))
    c.circle(cx, cy, 14, RED)
    c.circle(x + 70, y + 30, 18, GREY)
    c.circle(x + 100, y + 18, 14, GREY)


def draw_skyline(c, x, y, w, h):
    # Small skyline icon that stays inside its w x h box.
    c.rect(x, y, w, h, SKY)
    c.rect(x + 6, y + h - 45, 22, 45, NAVY)
    c.rect(x + 32, y + h - 60, 26, 60, (70, 70, 90))
    c.rect(x + 62, y + h - 35, 20, 35, NAVY)
    c.rect(x + 38, y + 6, 14, 8, RED)
    for bx, by in ((6, h - 35), (32, h - 45), (62, h - 25)):
        c.rect(x + bx + 5, y + by, 6, 6, (255, 220, 120))


def draw_chip(c, x, y, w, h):
    # Small chip icon that stays inside its w x h box.
    c.rect(x, y, w, h, LIGHT)
    c.rect(x + 14, y + 14, w - 28, h - 28, DARK)
    for i in range(4):
        c.rect(x + 20 + i * 14, y + 6, 6, 8, GREY)
        c.rect(x + 20 + i * 14, y + h - 14, 6, 8, GREY)
    c.rect(x + 14, y + h // 2 - 6, 14, 12, TEAL)
    c.text(x + 32, y + h // 2 - 12, 'NV', 3, WHITE)


def main():
    c = Canvas()
    # Masthead.
    c.rect(0, 0, W, 140, NAVY)
    c.text(32, 22, 'THE WORLD IN ONE DAY', 5, WHITE)
    c.text(32, 92, 'FRIDAY 4 DECEMBER 2026', 3, (255, 220, 120))
    c.rect(0, 140, W, 8, RED)

    # Main story: Hormuz.
    c.rect(32, 164, 960, 340, LIGHT)
    c.rect(32, 164, 960, 6, RED)
    c.text(56, 188, 'MIDDLE EAST  -  STRAIT OF HORMUZ', 2, RED)
    c.wrap(56, 222, 'THREE TANKERS HIT MINES IN HORMUZ', 4, DARK, 580, 8)
    c.wrap(56, 340,
           "IRAN SAYS VESSELS CAUGHT FIRE AFTER STRIKING MINES. "
           "CLAIMS UNVERIFIED. OIL NEAR $93.", 2, GREY, 580, 6)
    c.wrap(56, 410,
           "TEHRAN, DEC 4 - IRAN'S GUARDS SAY THREE OIL TANKERS "
           "EXPLODED AFTER HITTING MINES IN THE STRAIT SINCE "
           "THURSDAY NIGHT. TWO OTHER TANKERS TURNED BACK. "
           "REUTERS COULD NOT VERIFY THE REPORT.", 2, DARK, 580, 6)
    draw_ship(c, 660, 200, 300, 260)

    # Middle row: short headlines, small icon top-right, body below.
    for x0, kicker, head, body, art in (
        (32, 'UKRAINE', 'KYIV MOURNS MALL STRIKE',
         "RUSSIAN STRIKE HIT OBOLON SHOPPING CENTRE ON DEC 3. "
         "FIVE KILLED IN KYIV THAT MORNING. CITY HOLDS DAY OF "
         "MOURNING ON DEC 4.", 'sky'),
        (528, 'TECHNOLOGY', 'NVIDIA CHIEF FACES SENATE',
         "JENSEN HUANG ACKNOWLEDGES NVIDIA CHIPS REACHED CHINA "
         "IMPROPERLY IN A SENATE HEARING ON THURSDAY.", 'chip'),
    ):
        c.rect(x0, 524, 464, 272, WHITE)
        c.rect(x0, 524, 464, 4, NAVY)
        c.text(x0 + 20, 542, kicker, 2, RED)
        c.wrap(x0 + 20, 570, head, 3, DARK, 300, 6)
        if art == 'sky':
            draw_skyline(c, x0 + 344, 560, 100, 80)
        else:
            draw_chip(c, x0 + 344, 560, 100, 80)
        c.wrap(x0 + 20, 660, body, 2, DARK, 424, 5)

    # Bottom row.
    for x0, kicker, head, body in (
        (32, 'UNITED STATES', 'TRUMP SIGNS PERMITTING BILL',
         "PRESIDENT SIGNS BIPARTISAN BILL ON THURSDAY "
         "AND PROMOTES KEYSTONE XL."),
        (528, 'MIDDLE EAST', 'GAZA FORCE PLAN OUTLINED',
         "US GENERAL OUTLINES PLAN FOR ABOUT 500 "
         "INTERNATIONAL TROOPS WITHIN 60 DAYS."),
    ):
        c.rect(x0, 816, 464, 160, WHITE)
        c.rect(x0, 816, 464, 4, TEAL)
        c.text(x0 + 20, 834, kicker, 2, RED)
        c.wrap(x0 + 20, 862, head, 3, DARK, 424, 6)
        c.wrap(x0 + 20, 922, body, 2, DARK, 424, 5)

    c.text(32, 994, 'REPORTED ON 4 DEC 2026. SOURCES: REUTERS, XINHUA, AP.',
           2, GREY)

    out_dir = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    os.makedirs(out_dir, exist_ok=True)
    data = png_bytes(c)
    with open(os.path.join(out_dir, 'entry.png'), 'wb') as f:
        f.write(data)


if __name__ == '__main__':
    main()
