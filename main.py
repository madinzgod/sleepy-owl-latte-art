#!/usr/bin/env python3
"""Brewed to Perfection: a sleepy owl barista's first crooked-heart latte.

Pure-stdlib procedural illustration. Draws at 2x supersampling with span
fills, then box-downsamples to a 1024x1024 PNG at /output/entry.png
(or ./entry.png when /output is not writable, for local preview).
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2
SW, SH = W * SS, H * SS
buf = bytearray(SW * SH * 3)

# Warm morning-cafe palette
CREAM = (252, 240, 216)
WALL = (250, 231, 199)
WALL_D = (243, 214, 170)
WOOD = (146, 94, 58)
WOOD_D = (110, 68, 40)
WOOD_L = (176, 120, 76)
TEAL = (46, 125, 120)
TEAL_D = (33, 95, 92)
CORAL = (224, 92, 74)
CORAL_D = (190, 68, 54)
BROWN = (133, 88, 58)
BROWN_D = (102, 63, 40)
BROWN_L = (171, 122, 82)
BELLY = (250, 232, 200)
FACE = (253, 240, 214)
INK = (52, 36, 28)
BLUSH = (244, 150, 130)
MILK = (255, 252, 244)
COFFEE = (146, 92, 54)
COFFEE_D = (116, 68, 38)
GOLD = (246, 190, 92)
SKY = (255, 214, 150)
LEAF = (96, 150, 96)
STEEL = (196, 204, 210)
STEEL_D = (140, 152, 160)


def _span(y, x0, x1, col):
    if y < 0 or y >= SH:
        return
    x0 = max(0, x0)
    x1 = min(SW - 1, x1)
    if x1 < x0:
        return
    i = (y * SW + x0) * 3
    row = bytes(col) * (x1 - x0 + 1)
    buf[i:i + len(row)] = row


def _span_alpha(y, x0, x1, col, a):
    if y < 0 or y >= SH:
        return
    x0 = max(0, x0)
    x1 = min(SW - 1, x1)
    for x in range(x0, x1 + 1):
        i = (y * SW + x) * 3
        buf[i] = int(buf[i] * (1 - a) + col[0] * a)
        buf[i + 1] = int(buf[i + 1] * (1 - a) + col[1] * a)
        buf[i + 2] = int(buf[i + 2] * (1 - a) + col[2] * a)


def ellipse_a(cx, cy, rx, ry, col, a):
    for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
        t = ((yy / SS) - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _span_alpha(yy, int((cx - dx) * SS), int((cx + dx) * SS), col, a)


def rect(x, y, w, h, col):
    for yy in range(int(y * SS), int((y + h) * SS)):
        _span(yy, int(x * SS), int((x + w) * SS) - 1, col)


def ellipse(cx, cy, rx, ry, col):
    for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
        t = ((yy / SS) - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _span(yy, int((cx - dx) * SS), int((cx + dx) * SS), col)


def poly(points, col):
    ys = [p[1] for p in points]
    y0, y1 = int(min(ys) * SS), int(max(ys) * SS)
    n = len(points)
    for yy in range(y0, y1 + 1):
        y = yy / SS
        xs = []
        for i in range(n):
            x1, yy1 = points[i]
            x2, yy2 = points[(i + 1) % n]
            if (yy1 <= y < yy2) or (yy2 <= y < yy1):
                xs.append(x1 + (y - yy1) / (yy2 - yy1) * (x2 - x1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(yy, int(xs[i] * SS), int(xs[i + 1] * SS), col)


def stamp_path(points, r, col, r_end=None):
    """Thick polyline made of stamped circles (arms, streams, outlines)."""
    total = len(points) - 1
    for i in range(total):
        x1, y1 = points[i]
        x2, y2 = points[i + 1]
        steps = max(2, int(math.hypot(x2 - x1, y2 - y1) / 3))
        for s in range(steps + 1):
            t = s / steps
            rr = r if r_end is None else r + (r_end - r) * (i + t) / total
            ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, rr, rr, col)


def arc(cx, cy, rx, ry, a0, a1, r, col):
    pts = []
    steps = 60
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    stamp_path(pts, r, col)


def heart(cx, cy, size, rot_deg, col, droop=0.0, yscale=1.0):
    """Parametric heart; droop>0 squashes the right lobe (the crooked part)."""
    pts = []
    rot = math.radians(rot_deg)
    for i in range(90):
        t = 2 * math.pi * i / 90
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        if x > 0:
            y -= droop * x * 0.55
            x *= 1.0 - droop * 0.18
        x, y = x * size / 16.0, -y * size / 16.0 * yscale
        pts.append((cx + x * math.cos(rot) - y * math.sin(rot),
                    cy + x * math.sin(rot) + y * math.cos(rot)))
    poly(pts, col)
    return pts


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * SW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += buf[i]
                    g += buf[i + 1]
                    b += buf[i + 2]
            raw += bytes((r // 4, g // 4, b // 4))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def cafe():
    # warm vertical gradient wall, dawn light pooling top-left
    for i in range(64):
        t = i / 63
        col = tuple(int(WALL[c] * (1 - t) + WALL_D[c] * t) for c in range(3))
        rect(0, i * 16, W, 17, col)
    ellipse_a(200, 220, 340, 300, (255, 236, 190), 0.35)
    ellipse_a(880, 860, 420, 320, (120, 70, 40), 0.18)
    # chalk menu board, centre-top: sleepy specials
    rect(306, 54, 150, 118, WOOD_D)
    rect(317, 65, 128, 96, (62, 74, 70))
    for i, wlen in enumerate((82, 100, 64, 88)):
        rect(330, 86 + i * 20, wlen, 6, (238, 240, 226))
    heart(430, 80, 12, -14, (246, 190, 92), droop=0.4)
    # arched morning window, left
    rect(56, 120, 250, 430, WOOD_D)
    ellipse(181, 122, 125, 105, WOOD_D)
    rect(74, 138, 214, 394, SKY)
    ellipse(181, 140, 107, 88, SKY)
    ellipse(140, 300, 62, 62, GOLD)            # low sun
    ellipse(140, 300, 84, 84, (255, 226, 170)) if False else None
    rect(172, 60, 16, 472, WOOD_D)             # mullions
    rect(74, 320, 214, 14, WOOD_D)
    # shelf with cups, right
    rect(716, 210, 260, 16, WOOD)
    rect(716, 330, 260, 16, WOOD)
    for i, c in enumerate((CORAL, TEAL, GOLD, CORAL)):
        x = 738 + i * 62
        rect(x, 168, 42, 42, c)
        arc(x + 48, 189, 12, 14, -80, 80, 5, c)
    for i, c in enumerate((TEAL, GOLD, CORAL)):
        x = 752 + i * 74
        ellipse(x + 24, 300, 26, 30, c)        # jars
        rect(x + 4, 266, 40, 12, WOOD_D)
    # hanging lamp
    rect(498, 0, 6, 92, INK)
    poly([(448, 150), (554, 150), (522, 92), (480, 92)], TEAL_D)
    ellipse(501, 158, 30, 16, GOLD)
    # counter
    rect(0, 800, W, 224, WOOD)
    rect(0, 800, W, 26, WOOD_L)
    for x in range(40, W, 150):
        rect(x, 850, 90, 8, WOOD_D)
    # croissant on a plate, counter left: breakfast nobody ordered yet
    ellipse(150, 902, 108, 24, WOOD_D)
    ellipse(150, 892, 100, 22, CREAM)
    for dx, r in ((-52, 30), (-18, 40), (20, 42), (54, 28)):
        ellipse(150 + dx, 866 - abs(dx) // 6, r, r * 0.72, (216, 148, 78))
        arc(150 + dx, 862 - abs(dx) // 6, r * 0.55, r * 0.4, 200, 340, 5, (176, 108, 52))
    # string lights sagging across the top-right wall
    pts = [(560 + i * 22, 44 + 34 * math.sin(i / 20 * math.pi)) for i in range(21)]
    stamp_path(pts, 3, INK)
    for i in range(1, 20, 2):
        bx, by = pts[i]
        ellipse(bx, by + 14, 10, 13, GOLD if i % 4 == 1 else CORAL)
        ellipse_a(bx, by + 14, 24, 24, (255, 220, 150), 0.20)
    # alarm clock on the counter: 6-ish, the enemy of sleep
    ellipse(356, 918, 52, 16, WOOD_D)
    ellipse(308, 856, 20, 20, GOLD)
    ellipse(404, 856, 20, 20, GOLD)
    ellipse(356, 886, 56, 56, CORAL)
    ellipse(356, 886, 46, 46, CREAM)
    stamp_path([(356, 886), (356, 852)], 6, INK)
    stamp_path([(356, 886), (384, 900)], 6, INK)
    ellipse(356, 886, 7, 7, CORAL_D)
    stamp_path([(326, 932), (316, 952)], 7, INK)
    stamp_path([(386, 932), (396, 952)], 7, INK)
    # sleeping cat curled on the lower shelf, tail dangling
    ellipse(908, 306, 58, 30, (120, 120, 132))
    ellipse(862, 292, 28, 26, (120, 120, 132))
    poly([(842, 276), (838, 252), (860, 266)], (120, 120, 132))
    poly([(868, 270), (876, 248), (888, 268)], (120, 120, 132))
    arc(854, 292, 11, 8, 15, 165, 4, INK)
    arc(876, 292, 11, 8, 15, 165, 4, INK)
    ellipse(865, 304, 6, 5, BLUSH)
    stamp_path([(958, 312), (972, 352), (964, 388)], 10, (104, 104, 116), r_end=7)
    for i in range(3):
        arc(896 + i * 26, 296, 13, 18, 100, 260, 4, (96, 96, 108))
    # coffee bean sack + spilled beans, counter right of the mug
    poly([(952, 800), (1010, 800), (1002, 884), (960, 884)], (168, 128, 84))
    rect(950, 788, 62, 18, (140, 104, 64))
    ellipse(981, 796, 24, 10, COFFEE_D)
    for bx, by in ((930, 902), (958, 922), (1004, 908), (986, 936), (940, 940)):
        ellipse(bx, by, 13, 9, COFFEE_D)
        arc(bx, by, 8, 5, 200, 340, 3, (80, 46, 24))
    # soft dawn glow spilling from the window across the wall
    ellipse_a(300, 430, 300, 330, (255, 234, 190), 0.28)
    # potted plant by the window
    poly([(96, 796), (158, 796), (148, 742), (106, 742)], CORAL_D)
    for dx, dy in ((-26, -46), (0, -66), (28, -44), (-12, -30), (16, -28)):
        ellipse(127 + dx, 742 + dy, 16, 26, LEAF)


def owl():
    cx, cy = 400, 520
    # ruffled ear tufts
    poly([(268, 330), (238, 218), (322, 272), (300, 196), (368, 286)], BROWN_D)
    poly([(532, 330), (562, 218), (478, 272), (506, 200), (438, 286)], BROWN_D)
    # round body + head as one plump shape
    ellipse(cx, cy, 196, 238, BROWN)
    ellipse(cx, cy + 96, 138, 150, BELLY)
    # face disc
    ellipse(cx - 74, 428, 84, 78, FACE)
    ellipse(cx + 74, 428, 84, 78, FACE)
    ellipse(cx, 486, 70, 56, FACE)
    # left eye: shut crescent (fast asleep on that side)
    arc(cx - 76, 424, 34, 26, 15, 165, 7, INK)
    # right eye: half-shut, heavy lid, tiny highlight
    ellipse(cx + 76, 434, 29, 27, INK)
    ellipse(cx + 86, 446, 8, 8, MILK)
    ellipse(cx + 76, 402, 42, 26, FACE)        # heavy lid pressing down
    arc(cx + 76, 416, 40, 24, 8, 172, 8, INK)  # lid line = half-shut eye
    # sleepy brows + blush + tiny yawning beak
    arc(cx - 76, 382, 36, 20, 200, 330, 6, BROWN_D)
    ellipse(cx - 128, 492, 30, 17, BLUSH)
    ellipse(cx + 128, 492, 30, 17, BLUSH)
    ellipse(cx, 500, 22, 26, GOLD)
    ellipse(cx, 506, 12, 15, (150, 84, 40))
    # ruffled chest feathers
    for i, x in enumerate(range(322, 500, 44)):
        arc(x, 590 + (i % 2) * 26, 20, 14, 10, 170, 5, BROWN_L)
    # teal cafe apron with pocket + heart patch
    poly([(306, 596), (494, 596), (524, 812), (276, 812)], TEAL)
    rect(306, 596, 188, 20, TEAL_D)
    stamp_path([(322, 596), (352, 520)], 13, TEAL_D)   # neck strap
    stamp_path([(478, 596), (448, 520)], 13, TEAL_D)
    rect(356, 716, 88, 66, TEAL_D)
    heart(336, 664, 26, -8, CORAL)
    # left wing resting, right wing reaching out to pour
    ellipse(216, 640, 52, 118, BROWN_D)
    stamp_path([(548, 612), (636, 560), (700, 512)], 34, BROWN, r_end=24)
    # feet on the counter
    ellipse(330, 828, 44, 16, GOLD)
    ellipse(472, 828, 44, 16, GOLD)
    # soft body shading + rim light from the window
    ellipse_a(cx + 150, cy + 60, 52, 190, BROWN_D, 0.22)
    arc(cx, cy, 194, 236, 145, 205, 5, (226, 178, 128))
    # heavier droop: eye-bag under the half-shut eye, lashes
    arc(cx + 76, 458, 30, 16, 20, 160, 5, (214, 168, 140))
    for dx in (-30, 0, 30):
        stamp_path([(cx + 76 + dx, 428), (cx + 76 + dx * 1.25, 442)], 4, INK)
    # drooping nightcap over the left tuft, pompom dangling by the cheek
    poly([(262, 318), (300, 196), (352, 252), (452, 262), (470, 318),
          (380, 292), (310, 300)], (84, 110, 160))
    stamp_path([(262, 318), (330, 296), (470, 318)], 15, (64, 88, 134))
    stamp_path([(300, 196), (252, 268), (238, 348)], 17, (84, 110, 160), r_end=13)
    ellipse(236, 368, 27, 27, GOLD)
    for dx, dy in ((-14, -8), (12, -14), (16, 10), (-10, 14), (0, 0)):
        ellipse(236 + dx, 368 + dy, 13, 13, (252, 210, 120))
    for sx, sy in ((330, 262), (392, 278), (428, 296)):
        ellipse(sx, sy, 7, 7, GOLD)                      # cap stars
    # nodding-off motion arcs beside the head
    arc(cx - 196, 380, 30, 52, 120, 240, 6, TEAL_D)
    arc(cx - 226, 380, 30, 74, 125, 235, 6, (120, 170, 164))
    # foam mustache: the pour splashed back onto the sleepy face
    ellipse(cx + 34, 522, 30, 13, MILK)
    ellipse(cx - 34, 522, 30, 13, MILK)
    ellipse(cx + 62, 514, 12, 10, MILK)
    # apron name tag + spoon peeking from the pocket
    rect(452, 640, 52, 30, CREAM)
    rect(460, 650, 36, 6, TEAL_D)
    rect(460, 660, 24, 5, (170, 170, 160))
    stamp_path([(420, 716), (436, 676)], 6, STEEL_D)
    ellipse(438, 668, 12, 16, STEEL)
    # feather scallop texture across wings and belly sides
    for row, yy in enumerate((560, 612, 664)):
        for xx in range(238, 300, 30):
            arc(xx + (row % 2) * 14, yy, 15, 11, 15, 165, 4, BROWN)
    for row, yy in enumerate((540, 592)):
        for xx in range(492, 548, 28):
            arc(xx + (row % 2) * 12, yy, 14, 10, 15, 165, 4, BROWN_L)
    # bigger yawn with tongue + a drool bubble about to pop
    ellipse(cx, 504, 26, 32, GOLD)
    ellipse(cx, 512, 16, 20, (140, 72, 44))
    ellipse(cx, 524, 12, 9, (232, 130, 130))
    ellipse_a(cx + 44, 540, 17, 17, (190, 220, 235), 0.55)
    ellipse(cx + 38, 533, 5, 5, MILK)
    # eyelid heavier still: only a sleepy slit of eye remains
    ellipse(cx + 76, 410, 44, 30, FACE)
    arc(cx + 76, 424, 40, 22, 8, 172, 9, INK)
    ellipse(cx + 88, 434, 6, 5, MILK)
    # tiny chick asleep in the apron pocket, mini nightcap askew
    ellipse(400, 702, 36, 32, (196, 150, 104))
    ellipse(387, 696, 18, 16, FACE)
    ellipse(413, 696, 18, 16, FACE)
    arc(387, 696, 10, 8, 15, 165, 4, INK)
    arc(413, 696, 10, 8, 15, 165, 4, INK)
    ellipse(400, 709, 7, 6, GOLD)
    ellipse(374, 708, 9, 6, BLUSH)
    ellipse(426, 708, 9, 6, BLUSH)
    poly([(370, 684), (388, 650), (405, 676), (432, 680), (430, 693),
          (398, 682)], (84, 110, 160))
    ellipse(384, 648, 11, 11, GOLD)
    rect(356, 732, 88, 50, TEAL_D)                       # pocket front
    # hanging OPEN sign in the window, slightly crooked like the heart
    stamp_path([(150, 196), (196, 232)], 3, INK)
    stamp_path([(238, 196), (216, 232)], 3, INK)
    poly([(142, 238), (268, 226), (274, 292), (148, 304)], WOOD_D)
    poly([(152, 246), (258, 236), (262, 284), (156, 294)], CREAM)
    for i, wlen in enumerate((64, 44)):
        rect(176, 254 + i * 18, wlen, 8, CORAL_D)
    # lamp glow washing the scene
    ellipse_a(502, 420, 330, 330, (255, 230, 170), 0.13)
    # dawn birds outside the window, awake so the owl does not have to be
    for bx, by, s in ((118, 226, 15), (196, 196, 12), (252, 248, 10)):
        arc(bx - s, by, s, s * 0.62, 200, 340, 5, (150, 104, 70))
        arc(bx + s, by, s, s * 0.62, 200, 340, 5, (150, 104, 70))
    # sugar cubes + spoon on the saucer
    for dx, dy in ((-168, 918), (-138, 928)):
        poly([(742 + dx, dy), (742 + dx + 26, dy - 8), (742 + dx + 26, dy + 16),
              (742 + dx, dy + 24)], MILK)
    stamp_path([(880, 952), (946, 934)], 6, STEEL_D)
    ellipse(958, 932, 17, 11, STEEL)
    # bunting flags under the menu board
    pts = [(306 + i * 16, 186 + 12 * math.sin(i / 9 * math.pi)) for i in range(10)]
    stamp_path(pts, 3, INK)
    for i in range(9):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        poly([(x0, y0), (x1, y1), ((x0 + x1) / 2, max(y0, y1) + 24)],
             (CORAL, GOLD, TEAL)[i % 3])
    # floating Zzz, growing as they drift up-right
    for zx, zy, s in ((560, 330, 17), (606, 272, 24), (664, 200, 33)):
        stamp_path([(zx - s, zy - s), (zx + s, zy - s), (zx - s, zy + s),
                    (zx + s, zy + s)], max(4, s // 4), TEAL_D)


def pitcher_and_mug():
    # steel milk pitcher, tilted, held at the wing tip
    poly([(668, 470), (776, 428), (812, 540), (706, 586)], STEEL)
    poly([(668, 470), (776, 428), (788, 470), (684, 510)], STEEL_D)
    poly([(776, 428), (836, 452), (788, 492)], STEEL)     # spout
    arc(676, 526, 34, 44, 90, 300, 10, STEEL_D)           # handle
    ellipse(716, 506, 20, 20, BROWN_D)                     # wing grip
    # white milk stream arcing down into the mug
    stream = [(812, 466), (830, 540), (826, 620), (808, 690)]
    stamp_path(stream, 9, MILK, r_end=6)
    ellipse(812, 696, 26, 10, MILK)
    # big ceramic mug, foreground right: the payoff surface
    ellipse(742, 946, 196, 34, WOOD_D)                     # shadow/saucer
    ellipse(742, 930, 188, 32, CREAM)
    poly([(566, 700), (918, 700), (884, 928), (600, 928)], CORAL)
    ellipse(742, 928, 142, 26, CORAL_D)
    arc(922, 812, 62, 84, -75, 75, 26, CORAL)              # handle
    rect(600, 760, 26, 140, (238, 128, 108))               # glaze highlight
    # latte surface + the hilariously crooked heart
    ellipse(742, 702, 178, 54, CORAL_D)
    ellipse(742, 700, 162, 46, COFFEE)
    ellipse(742, 698, 138, 36, COFFEE_D)
    heart(720, 692, 96, -27, MILK, droop=0.70, yscale=0.58)
    ellipse(828, 714, 15, 8, MILK)                         # stray blobs
    ellipse(640, 716, 10, 6, MILK)
    ellipse(776, 726, 8, 5, MILK)
    # steam curls rising off the latte, one curls into a tiny heart
    for sx, ph in ((640, 0.0), (700, 1.6)):
        pts = [(sx + 16 * math.sin(ph + t * 2.6), 664 - t * 92)
               for t in (i / 24 for i in range(25))]
        stamp_path(pts, 5, (242, 228, 202), r_end=3)
    heart(634, 540, 18, -18, (242, 228, 202), droop=0.45)
    # sparkles celebrating the crooked masterpiece
    for sx, sy, s in ((612, 640, 16), (862, 628, 13), (760, 600, 11)):
        poly([(sx, sy - s), (sx + s // 4, sy - s // 4), (sx + s, sy),
              (sx + s // 4, sy + s // 4), (sx, sy + s), (sx - s // 4, sy + s // 4),
              (sx - s, sy), (sx - s // 4, sy - s // 4)], GOLD)
    # milk droplets splashed on the counter
    for dx, dy, r in ((-196, 128, 9), (-160, 152, 6), (188, 140, 7)):
        ellipse(742 + dx, 800 + dy, r, r * 0.6, MILK)
    # splash crown where the stream lands + foam overflowing the rim
    for dx, dy, r in ((-30, -16, 10), (-8, -26, 12), (16, -22, 10), (34, -10, 8)):
        ellipse(812 + dx, 700 + dy, r, r * 1.25, MILK)
    stamp_path([(600, 716), (588, 770), (596, 818)], 13, MILK, r_end=8)
    ellipse(598, 832, 14, 17, MILK)
    # polka-dot glaze pattern on the mug body
    for row, yy in enumerate((772, 824, 876)):
        for xx in range(636, 880, 56):
            ellipse(xx + (row % 2) * 28, yy, 11, 11, (240, 150, 128))
    # foam drip escaping down the mug front
    stamp_path([(688, 730), (684, 788), (692, 836)], 11, MILK, r_end=7)
    ellipse(702, 852, 13, 16, MILK)


def dream_and_customer():
    # v7 story layer: the owl dreams of bed while reality queues up.
    # dream bubble drifting from the nightcap toward the top centre
    for bx, by, r in ((512, 300, 16), (548, 252, 24), (596, 196, 34)):
        ellipse_a(bx, by, r, r * 0.82, (214, 228, 244), 0.75)
        ellipse(bx, by, r, r * 0.82, (232, 240, 250))
    ellipse(716, 150, 118, 86, (226, 236, 248))
    ellipse(716, 150, 106, 75, (58, 66, 104))          # night inside dream
    for sx, sy in ((648, 108), (690, 88), (756, 96), (788, 132), (668, 150)):
        ellipse(sx, sy, 4, 4, GOLD)                    # dream stars
    arc(786, 116, 24, 24, 70, 300, 10, GOLD)           # crescent moon
    # mini owl tucked in bed inside the dream, only head + blanket show
    rect(632, 128, 34, 52, CREAM)                      # pillow behind head
    ellipse(680, 148, 36, 32, BROWN)
    ellipse(667, 144, 16, 15, FACE)
    ellipse(693, 144, 16, 15, FACE)
    arc(667, 144, 9, 7, 15, 165, 4, INK)
    arc(693, 144, 9, 7, 15, 165, 4, INK)
    ellipse(680, 157, 7, 6, GOLD)
    rect(640, 176, 152, 36, (84, 110, 160))            # blanket over body
    for i in range(4):
        ellipse(664 + i * 36, 194, 7, 7, GOLD)
    # alarm clock now ringing hard: motion arcs + bell shake marks
    for r in (80, 102):
        arc(356, 886, r, r, 215, 285, 5, CORAL_D)
        arc(356, 886, r, r, 255, 325, 5, CORAL_D)
    for dx, dy in ((-84, -58), (84, -58), (-96, -10), (96, -10)):
        stamp_path([(356 + dx, 886 + dy), (356 + dx * 1.18, 886 + dy * 1.25)],
                   6, INK)
    # first customer: tiny bird on the counter, empty cup, tapping foot
    ellipse(520, 906, 44, 12, WOOD_D)
    ellipse(516, 862, 34, 30, (110, 168, 196))
    ellipse(500, 838, 20, 18, (110, 168, 196))
    poly([(482, 840), (462, 848), (484, 854)], GOLD)   # beak
    ellipse(496, 834, 5, 5, INK)
    arc(516, 862, 20, 15, 20, 160, 5, (80, 132, 160))
    stamp_path([(506, 890), (500, 908)], 5, INK)
    stamp_path([(528, 890), (540, 904)], 5, INK)       # tapping foot raised
    for r in (16, 26):
        arc(548, 908, r, r * 0.5, 300, 30, 4, WOOD_D)
    rect(452, 866, 34, 26, CREAM)                      # empty cup waiting
    arc(492, 879, 9, 10, -80, 80, 5, CREAM)
    ellipse(469, 868, 16, 5, (220, 204, 178))


def latte_face_and_blanket():
    # v8 payoff: the crooked heart foam resolves into a sleepy owl face,
    # and the barista has dragged its own blanket + pillow to work.
    # foam owl face inside the heart on the latte surface
    ellipse(706, 688, 17, 10, COFFEE_D)
    ellipse(752, 684, 17, 10, COFFEE_D)
    arc(706, 688, 11, 7, 15, 165, 4, MILK)
    arc(752, 684, 11, 7, 15, 165, 4, MILK)
    poly([(722, 696), (738, 694), (730, 706)], GOLD)   # foam beak
    ellipse(672, 700, 10, 6, BLUSH)
    ellipse(786, 696, 10, 6, BLUSH)
    # striped blanket draped over the owl's left shoulder, trailing down
    poly([(238, 452), (348, 512), (340, 768), (222, 724), (214, 548)],
         (84, 110, 160))
    poly([(238, 452), (348, 512), (344, 560), (228, 506)], (104, 132, 182))
    for i, yy in enumerate((566, 622, 678, 726)):
        stamp_path([(232 + i * 4, yy), (338 - i * 2, yy + 30)], 7,
                   GOLD if i % 2 else CORAL)
    for fx in range(238, 336, 18):                     # blanket fringe
        stamp_path([(fx, 752), (fx - 4, 782)], 5, GOLD)
    # pillow squashed on the counter under the resting left wing
    ellipse(188, 792, 70, 30, (232, 214, 188))
    ellipse(188, 784, 60, 24, CREAM)
    arc(188, 784, 46, 17, 10, 170, 4, (214, 192, 164))
    # second customer joins the queue: sleepy chick with its own tiny cup
    ellipse(576, 918, 34, 10, WOOD_D)
    ellipse(576, 880, 27, 24, GOLD)
    ellipse(562, 860, 16, 15, GOLD)
    poly([(548, 862), (532, 868), (550, 874)], CORAL_D)
    arc(562, 858, 8, 6, 15, 165, 4, INK)
    stamp_path([(568, 902), (564, 916)], 5, INK)
    stamp_path([(586, 902), (592, 916)], 5, INK)
    rect(530, 884, 26, 20, TEAL)
    arc(560, 894, 7, 8, -80, 80, 4, TEAL)


def finish():
    # vignette + deterministic paper grain for a printed-storybook feel
    for i in range(28):
        a = 0.012 * i
        _span_alpha(i * 2, 0, SW - 1, (90, 50, 30), a * 0.6)
        _span_alpha(SH - 1 - i * 2, 0, SW - 1, (90, 50, 30), a * 0.6)
        _span_alpha(0, 0, 0, (90, 50, 30), 0.0)
    seed = 1234567
    for _ in range(26000):
        seed = (seed * 1103515245 + 12345) % (1 << 31)
        x = seed % SW
        seed = (seed * 1103515245 + 12345) % (1 << 31)
        y = seed % SH
        i = (y * SW + x) * 3
        d = 7 if seed % 2 else -7
        for c in range(3):
            buf[i + c] = max(0, min(255, buf[i + c] + d))


def main():
    cafe()
    owl()
    pitcher_and_mug()
    dream_and_customer()
    latte_face_and_blanket()
    finish()
    out = "/output/entry.png"
    try:
        os.makedirs("/output", exist_ok=True)
    except OSError:
        out = "entry.png"
    try:
        size = write_png(out)
    except OSError:
        out, size = "entry.png", write_png("entry.png")
    print(f"wrote {out} {size} bytes")


if __name__ == "__main__":
    main()
