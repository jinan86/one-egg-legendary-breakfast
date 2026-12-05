#!/usr/bin/env python3
"""One Egg, One Legendary Breakfast.

Procedurally renders a photorealistic-style photograph of one legendary
one-egg breakfast and writes it to /output/entry.png.

The dish: a single golden sunny-side-up egg with a glossy runny yolk,
crowning a crispy potato rosti nest on a rustic ceramic plate, with toast
soldiers, cherry tomato halves, wilted herbs and a drizzle -- everything
from plain kitchen ingredients, stretched into a generous, memorable plate.

Pure Python 3 standard library only (zlib/struct for PNG encoding).
Deterministic: fixed seeds, no randomness varying between runs, no time,
no network, no file reads outside this repository.

Run:  python3 main.py
Writes: /output/entry.png (1024x1024 PNG, <= 1 MiB)
"""

import math
import os
import random
import struct
import zlib

W = H = 1024

# ---------------------------------------------------------------------------
# Deterministic value noise
# ---------------------------------------------------------------------------


def _vhash(ix, iy):
    n = (ix * 374761393 + iy * 668265263) & 0xFFFFFFFF
    n ^= n >> 13
    n = (n * 1274126177) & 0xFFFFFFFF
    n ^= n >> 16
    return (n & 0xFFFF) / 65535.0


def fbm(x, y):
    """Smooth 2D value noise in [0, 1]."""
    xi = int(math.floor(x))
    yi = int(math.floor(y))
    xf = x - xi
    yf = y - yi
    u = xf * xf * (3.0 - 2.0 * xf)
    v = yf * yf * (3.0 - 2.0 * yf)
    a = _vhash(xi, yi)
    b = _vhash(xi + 1, yi)
    c = _vhash(xi, yi + 1)
    d = _vhash(xi + 1, yi + 1)
    return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v


# ---------------------------------------------------------------------------
# Canvas
# ---------------------------------------------------------------------------

buf = bytearray(W * H * 3)


def put(x, y, r, g, b):
    i = (y * W + x) * 3
    buf[i] = r
    buf[i + 1] = g
    buf[i + 2] = b


def blend(x, y, r, g, b, a):
    """Alpha-blend colour (r, g, b) over pixel (x, y); a in [0, 1]."""
    if a <= 0.0:
        return
    if a >= 1.0:
        put(x, y, r, g, b)
        return
    i = (y * W + x) * 3
    ia = 1.0 - a
    buf[i] = int(buf[i] * ia + r * a + 0.5)
    buf[i + 1] = int(buf[i + 1] * ia + g * a + 0.5)
    buf[i + 2] = int(buf[i + 2] * ia + b * a + 0.5)


def clamp255(v):
    if v < 0:
        return 0
    if v > 255:
        return 255
    return int(v)


# ---------------------------------------------------------------------------
# 1. Warm wooden table (horizontal planks, grain, morning light)
# ---------------------------------------------------------------------------

def draw_table():
    for y in range(H):
        plank = y // 168
        seam = (y % 168) < 3
        # warm light from the top-left window
        lx = 300.0
        ly = 150.0
        row = y * W * 3
        for x in range(W):
            d = math.sqrt((x - lx) * (x - lx) + (y - ly) * (y - ly))
            light = 1.0 + 0.30 * max(0.0, 1.0 - d / 1300.0)
            grain = fbm(x * 0.006, y * 0.045 + plank * 7.31)
            streak = fbm(x * 0.11, y * 0.004 + plank * 3.7)
            base = 104.0 + 26.0 * grain + 10.0 * streak
            if plank % 2 == 0:
                base *= 0.94
            r = base * 1.28 * light
            g = base * 0.82 * light
            b = base * 0.50 * light
            if seam:
                r *= 0.45
                g *= 0.45
                b *= 0.45
            i = row + x * 3
            buf[i] = clamp255(r)
            buf[i + 1] = clamp255(g)
            buf[i + 2] = clamp255(b)


# ---------------------------------------------------------------------------
# 2. Linen napkin, bottom-left, tucked under the plate
# ---------------------------------------------------------------------------

def draw_napkin():
    # Rotated cream cloth: quad corners, rotated about (255, 900) by -10 deg.
    cx, cy = 255.0, 905.0
    ang = math.radians(-10.0)
    ca, sa = math.cos(ang), math.sin(ang)
    hw, hh = 265.0, 185.0
    for y in range(740, H):
        for x in range(0, 560):
            dx = x - cx
            dy = y - cy
            rx = dx * ca + dy * sa
            ry = -dx * sa + dy * ca
            if -hw <= rx <= hw and -hh <= ry <= hh:
                edge = min(hw - abs(rx), hh - abs(ry))
                a = 0.92 if edge > 6 else 0.92 * max(0.0, edge / 6.0)
                weave = fbm(x * 0.09, y * 0.09)
                stripe = 1.0
                if int((rx + hw) // 26) % 2 == 0:
                    stripe = 0.965
                if int((ry + hh) // 26) % 2 == 0:
                    stripe *= 0.975
                r = 236.0 * stripe + 8.0 * weave
                g = 226.0 * stripe + 8.0 * weave
                b = 205.0 * stripe + 8.0 * weave
                blend(x, y, int(r), int(g), int(b), a)


# ---------------------------------------------------------------------------
# 3. Rustic ceramic plate with soft shadow
# ---------------------------------------------------------------------------

PCX, PCY, PR = 512, 530, 340

def draw_plate():
    # soft contact shadow, offset down-right
    for y in range(PCY - PR + 20, PCY + PR + 70):
        for x in range(PCX - PR + 14, PCX + PR + 70):
            dx = (x - 18 - PCX) / float(PR)
            dy = (y - 26 - PCY) / float(PR)
            d2 = dx * dx + dy * dy
            if d2 < 1.06:
                a = 0.30 * max(0.0, 1.0 - d2)
                blend(x, y, 20, 12, 8, a)
    for y in range(PCY - PR, PCY + PR + 1):
        for x in range(PCX - PR, PCX + PR + 1):
            dx = (x - PCX) / float(PR)
            dy = (y - PCY) / float(PR)
            d = math.sqrt(dx * dx + dy * dy)
            if d > 1.0:
                continue
            speck = fbm(x * 0.16, y * 0.16)
            if d > 0.88:
                # rim: warm cream, slightly darker at the very edge
                t = (d - 0.88) / 0.12
                r = 246 - 34 * t + 10 * speck
                g = 238 - 36 * t + 10 * speck
                b = 224 - 38 * t + 8 * speck
            else:
                # well: soft warm ivory, light pooling top-left
                shade = 1.0 - 0.10 * d + 0.05 * (1.0 - dx) * (1.0 - dy)
                r = 232 * shade + 8 * speck
                g = 220 * shade + 8 * speck
                b = 198 * shade + 6 * speck
            put(x, y, clamp255(r), clamp255(g), clamp255(b))
    # thin hand-painted ring on the rim
    for t in range(0, 720):
        ang = t * math.pi / 360.0
        rr = PR * 0.885
        x = int(PCX + rr * math.cos(ang))
        y = int(PCY + rr * math.sin(ang))
        blend(x, y, 176, 138, 96, 0.55)
        blend(x, y + 1, 176, 138, 96, 0.35)


# ---------------------------------------------------------------------------
# 4. Crispy potato rosti nest (the egg's golden throne)
# ---------------------------------------------------------------------------

def draw_rosti():
    cx, cy, R = 512, 565, 208
    rng = random.Random(777)
    # base: irregular golden-brown disc
    for y in range(cy - R - 12, cy + R + 12):
        for x in range(cx - R - 12, cx + R + 12):
            dx = (x - cx) / float(R)
            dy = (y - cy) / float(R)
            d = math.sqrt(dx * dx + dy * dy)
            if d > 1.0:
                continue
            wob = 0.06 * math.sin(7.0 * math.atan2(dy, dx) + 1.3)
            wob += 0.05 * (fbm(x * 0.03, y * 0.03) - 0.5)
            if d > 1.0 + wob:
                continue
            crisp = fbm(x * 0.05, y * 0.05)
            shred = fbm(x * 0.22, y * 0.22)
            edge = max(0.0, (d - 0.72) / 0.28)
            r = 196 - 62 * edge + 34 * crisp - 18 * shred
            g = 138 - 52 * edge + 26 * crisp - 14 * shred
            b = 62 - 34 * edge + 14 * crisp - 8 * shred
            # light from top-left
            r *= 1.0 + 0.10 * (1.0 - dx) * (1.0 - dy)
            g *= 1.0 + 0.10 * (1.0 - dx) * (1.0 - dy)
            put(x, y, clamp255(r), clamp255(g), clamp255(b))
    # crispy shred strokes: hundreds of short golden/dark slivers
    for _ in range(900):
        ang = rng.uniform(0, 2 * math.pi)
        rad = rng.uniform(0, R * 0.97)
        x0 = cx + rad * math.cos(ang)
        y0 = cy + rad * math.sin(ang) * 0.92
        ln = rng.uniform(6, 20)
        a2 = rng.uniform(0, math.pi)
        shade = rng.random()
        if shade < 0.45:
            col = (232, 178, 92)   # crisp golden highlight
        elif shade < 0.8:
            col = (158, 102, 40)   # toasted brown
        else:
            col = (120, 72, 26)    # deep crisp edge
        alpha = rng.uniform(0.35, 0.8)
        steps = int(ln)
        for s in range(steps + 1):
            x = int(x0 + math.cos(a2) * s)
            y = int(y0 + math.sin(a2) * s * 0.5)
            if 0 <= x < W and 0 <= y < H:
                blend(x, y, col[0], col[1], col[2], alpha)


# ---------------------------------------------------------------------------
# 5. The one egg: glossy white, runny golden yolk
# ---------------------------------------------------------------------------

def draw_egg():
    cx, cy = 512, 505
    # --- white: frilly irregular blob ---
    for y in range(cy - 165, cy + 165):
        for x in range(cx - 175, cx + 175):
            dx = (x - cx) / 168.0
            dy = (y - cy) / 150.0
            d = math.sqrt(dx * dx + dy * dy)
            if d > 1.0:
                continue
            wob = 0.10 * math.sin(5.0 * math.atan2(dy, dx) + 0.7)
            wob += 0.08 * (fbm(x * 0.04, y * 0.04) - 0.5)
            if d > 1.0 + wob:
                continue
            # set white: bright top-left, faintly warm shadow bottom-right
            sh = 1.0 - 0.10 * max(0.0, dx) * max(0.0, dy) - 0.05 * d
            edge = max(0.0, (d - 0.86) / 0.14)
            r = 252 * sh - 6 * edge
            g = 249 * sh - 8 * edge
            b = 240 * sh - 10 * edge
            # thin golden frill where the white meets the pan-hot rosti
            if edge > 0.55:
                r = r * (1 - edge * 0.35) + 214 * edge * 0.35
                g = g * (1 - edge * 0.35) + 168 * edge * 0.35
                b = b * (1 - edge * 0.35) + 92 * edge * 0.35
            put(x, y, clamp255(r), clamp255(g), clamp255(b))
    # --- yolk: glossy dome ---
    yx, yy, YR = 500, 498, 88
    for y in range(yy - YR - 4, yy + YR + 4):
        for x in range(yx - YR - 4, yx + YR + 4):
            dx = (x - yx) / float(YR)
            dy = (y - yy) / float(YR)
            d = math.sqrt(dx * dx + dy * dy)
            if d > 1.0:
                continue
            dome = math.sqrt(max(0.0, 1.0 - d * d))
            r = 250 - 34 * (1.0 - dome) + 10 * fbm(x * 0.08, y * 0.08)
            g = 158 - 52 * (1.0 - dome)
            b = 26 - 12 * (1.0 - dome)
            # warm light lifts the top-left of the dome
            lift = 1.0 + 0.12 * max(0.0, -dx) * max(0.0, -dy)
            put(x, y, clamp255(r * lift), clamp255(g * lift), clamp255(b * lift))
    # specular highlights on the yolk (wet, runny gloss)
    for (hx, hy, hr, al) in [(468, 462, 30, 0.85), (528, 532, 16, 0.5),
                             (486, 528, 10, 0.4)]:
        for y in range(hy - hr, hy + hr + 1):
            for x in range(hx - hr, hx + hr + 1):
                dx = (x - hx) / float(hr)
                dy = (y - hy) / float(hr)
                d2 = dx * dx + dy * dy
                if d2 < 1.0:
                    blend(x, y, 255, 236, 180, al * (1.0 - d2))
    # soft shadow the yolk casts on the white, bottom-right
    for y in range(yy, yy + YR + 26):
        for x in range(yx - YR, yx + YR + 26):
            dx = (x - yx) / float(YR)
            dy = (y - yy) / float(YR)
            d = math.sqrt(dx * dx + dy * dy)
            if 1.0 < d < 1.35 and dx > -0.2 and dy > -0.2:
                blend(x, y, 190, 160, 110, 0.16 * (1.35 - d) / 0.35)


# ---------------------------------------------------------------------------
# 6. Garnish: herbs, tomato halves, toast soldiers, drizzle, salt
# ---------------------------------------------------------------------------

def draw_garnish():
    rng = random.Random(4242)
    # --- chopped herbs on the egg white and rosti ---
    for _ in range(64):
        ang = rng.uniform(0, 2 * math.pi)
        rad = rng.uniform(95, 205)
        x = int(512 + rad * math.cos(ang))
        y = int(540 + rad * math.sin(ang) * 0.9)
        ln = rng.randint(4, 9)
        a2 = rng.uniform(0, math.pi)
        col = (58, 112, 52) if rng.random() < 0.6 else (104, 158, 72)
        for s in range(ln):
            xx = int(x + math.cos(a2) * s)
            yy = int(y + math.sin(a2) * s)
            if 0 <= xx < W and 0 <= yy < H:
                blend(xx, yy, col[0], col[1], col[2], 0.9)
    # --- cherry tomato halves ---
    for (tx, ty) in [(318, 648), (712, 652)]:
        for y in range(ty - 54, ty + 54):
            for x in range(tx - 54, tx + 54):
                dx = (x - tx) / 52.0
                dy = (y - ty) / 52.0
                d = math.sqrt(dx * dx + dy * dy)
                if d > 1.0:
                    continue
                if d < 0.62:
                    # juicy flesh
                    r = 226 + 12 * fbm(x * 0.2, y * 0.2)
                    g = 96 + 10 * fbm(x * 0.2 + 5, y * 0.2)
                    b = 58
                else:
                    # skin
                    r = 196 - 30 * (d - 0.62)
                    g = 52 - 12 * (d - 0.62)
                    b = 34
                put(x, y, clamp255(r), clamp255(g), clamp255(b))
        # seed pockets
        for (sx, sy) in [(tx - 16, ty - 6), (tx + 16, ty + 8)]:
            for y in range(sy - 9, sy + 9):
                for x in range(sx - 12, sx + 12):
                    dx = (x - sx) / 12.0
                    dy = (y - sy) / 9.0
                    if dx * dx + dy * dy < 1.0:
                        blend(x, y, 244, 168, 128, 0.85)
        blend(tx - 18, ty - 20, 255, 200, 170, 0.6)
    # --- toast soldiers (buttered, golden) ---
    for (bx, by, angdeg) in [(742, 408, 28), (788, 470, 28)]:
        ang = math.radians(angdeg)
        ca, sa = math.cos(ang), math.sin(ang)
        hw, hh = 78.0, 26.0
        for y in range(by - 90, by + 90):
            for x in range(bx - 100, bx + 100):
                dx = x - bx
                dy = y - by
                rx = dx * ca + dy * sa
                ry = -dx * sa + dy * ca
                if -hw <= rx <= hw and -hh <= ry <= hh:
                    edge = min(hw - abs(rx), hh - abs(ry))
                    if edge < 7:
                        col = (150, 96, 42)   # crust
                    else:
                        crumb = fbm(x * 0.14, y * 0.14)
                        col = (int(216 + 22 * crumb), int(168 + 18 * crumb),
                               int(96 + 12 * crumb))
                    blend(x, y, col[0], col[1], col[2], 0.97)
                    # butter sheen on top face
                    if edge >= 7 and ry < -4:
                        blend(x, y, 250, 226, 140, 0.25)
    # --- drizzle of golden sauce over the lower rosti (clear of the egg) ---
    for k in range(2):
        for t in range(0, 100):
            tt = t / 100.0
            x = int(420 + k * 60 + tt * 150 + 10 * math.sin(tt * 6.0 + k))
            y = int(712 + 18 * math.sin(tt * 4.0 + k * 2.0))
            for dy in range(-1, 2):
                for dx in range(-1, 2):
                    if dx * dx + dy * dy <= 2:
                        blend(x + dx, y + dy, 146, 84, 24, 0.7)
    # --- flaky salt + cracked pepper on the egg ---
    for _ in range(46):
        x = int(rng.gauss(505, 95))
        y = int(rng.gauss(500, 80))
        if 0 <= x < W and 0 <= y < H:
            if rng.random() < 0.55:
                blend(x, y, 255, 255, 255, 0.85)
            else:
                blend(x, y, 40, 30, 20, 0.8)


# ---------------------------------------------------------------------------
# 7. Steam wisps rising off the hot plate
# ---------------------------------------------------------------------------

def draw_steam():
    for k, (sx, amp, ph) in enumerate([(430, 16, 0.0), (500, 20, 1.9),
                                       (575, 15, 3.6), (545, 12, 5.1)]):
    # rises from just above the egg toward the top of the frame
        for y in range(150, 470):
            t = (470 - y) / 320.0
            x = sx + amp * math.sin(t * 7.0 + ph) * t
            width = 7 + 26 * t
            fade = math.sin(min(1.0, t) * math.pi) * 0.16
            for dx in range(int(-width), int(width) + 1):
                xx = int(x + dx)
                if 0 <= xx < W:
                    fall = 1.0 - abs(dx) / width
                    blend(xx, y, 255, 250, 244, fade * fall * fall)


# ---------------------------------------------------------------------------
# 8. Warm finish: light, vignette, caption
# ---------------------------------------------------------------------------

FONT = {
    'O': [0x0E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E],
    'n': [0x00, 0x00, 0x16, 0x19, 0x15, 0x15, 0x15],
    'e': [0x00, 0x00, 0x0E, 0x11, 0x1F, 0x10, 0x0E],
    ' ': [0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00],
    'g': [0x00, 0x0E, 0x11, 0x11, 0x0F, 0x01, 0x0E],
    '.': [0x00, 0x00, 0x00, 0x00, 0x00, 0x0C, 0x0C],
    'L': [0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x1F],
    'd': [0x00, 0x01, 0x01, 0x0D, 0x13, 0x11, 0x0F],
    'a': [0x00, 0x00, 0x0E, 0x01, 0x0F, 0x11, 0x0F],
    'r': [0x00, 0x00, 0x16, 0x19, 0x10, 0x10, 0x10],
    'y': [0x00, 0x00, 0x11, 0x11, 0x0F, 0x01, 0x0E],
    'b': [0x10, 0x10, 0x16, 0x19, 0x15, 0x15, 0x1E],
    'k': [0x10, 0x10, 0x12, 0x14, 0x18, 0x14, 0x12],
    'f': [0x06, 0x08, 0x1E, 0x08, 0x08, 0x08, 0x08],
    's': [0x00, 0x00, 0x0F, 0x10, 0x0E, 0x01, 0x1E],
    't': [0x08, 0x08, 0x1E, 0x08, 0x08, 0x09, 0x06],
    'l': [0x08, 0x08, 0x08, 0x08, 0x08, 0x08, 0x08],
}


def draw_text(text, x0, y0, scale, r, g, b):
    for ci, ch in enumerate(text):
        glyph = FONT.get(ch)
        if glyph is None:
            continue
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits & (1 << (4 - col)):
                    for dy in range(scale):
                        for dx in range(scale):
                            x = x0 + ci * 6 * scale + col * scale + dx
                            y = y0 + row * scale + dy
                            if 0 <= x < W and 0 <= y < H:
                                put(x, y, r, g, b)


def finish():
    # warm vignette: darken the corners, keep the plate glowing
    for y in range(H):
        for x in range(W):
            dx = (x - 512) / 512.0
            dy = (y - 512) / 512.0
            d2 = dx * dx + dy * dy
            v = 1.0 - 0.22 * max(0.0, d2 - 0.55)
            i = (y * W + x) * 3
            buf[i] = clamp255(buf[i] * v)
            buf[i + 1] = clamp255(buf[i + 1] * v)
            buf[i + 2] = clamp255(buf[i + 2] * v)
    # caption plaque + caption, bottom of frame, clear of the food
    caption = "One egg. One legendary breakfast."
    scale = 3
    tw = len(caption) * 6 * scale - scale
    x0 = (W - tw) // 2
    y0 = 940
    for y in range(y0 - 10, y0 + 7 * scale + 12):
        for x in range(x0 - 16, x0 + tw + 16):
            dx = (x - (x0 + tw // 2)) / float(tw // 2 + 16)
            dy = (y - (y0 + 10)) / 22.0
            d = math.sqrt(dx * dx + dy * dy)
            if d < 1.0:
                blend(x, y, 244, 232, 210, 0.55 * (1.0 - d * 0.4))
    draw_text(caption, x0, y0, scale, 74, 48, 26)


# ---------------------------------------------------------------------------
# PNG encoding (stdlib only)
# ---------------------------------------------------------------------------

def encode_png():
    # Quantise to 6 bits per channel: invisible at a glance, much smaller file.
    for i in range(len(buf)):
        buf[i] &= 0xFC
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)  # filter: none
        raw += buf[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 6)

    def chunk(typ, data):
        out = struct.pack(">I", len(data)) + typ + data
        out += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    return png


def main():
    draw_table()
    draw_napkin()
    draw_plate()
    draw_rosti()
    draw_egg()
    draw_garnish()
    draw_steam()
    finish()
    png = encode_png()
    out = os.environ.get("ENTRY_OUTPUT", "/output/entry.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "wb") as f:
        f.write(png)
    print("wrote %s (%d bytes)" % (out, len(png)))


if __name__ == "__main__":
    main()
