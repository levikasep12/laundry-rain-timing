#!/usr/bin/env python3
"""One image: rain starts the second the laundry goes out.

Pure standard library. A flat, bold scene rendered at twice size and
averaged down to a 1024x1024 PNG: the owner stands in sunshine with an
empty basket, the last peg is on, and one smug storm cloud has parked
itself exactly over the washing line. The first fat drops are already
spotting the white shirt. No caption -- the timing is the joke.
"""
import math
import os
import struct
import zlib

SS = 2                      # supersampling factor
SIZE = 1024
W = H = SIZE * SS
pixels = bytearray(W * H * 3)


def blend(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def stamp(x, y, color):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        pixels[i:i + 3] = bytes(color)


def rect(x0, y0, x1, y1, color):
    row = bytes(color) * (int((x1 - x0) * SS))
    for y in range(int(y0 * SS), int(y1 * SS)):
        i = (y * W + int(x0 * SS)) * 3
        pixels[i:i + len(row)] = row


def ellipse(cx, cy, rx, ry, color, tilt=0.0):
    ct, st = math.cos(tilt), math.sin(tilt)
    reach = max(rx, ry) + 2
    for yy in range(int((cy - reach) * SS), int((cy + reach) * SS) + 1):
        for xx in range(int((cx - reach) * SS), int((cx + reach) * SS) + 1):
            dx, dy = xx / SS - cx, yy / SS - cy
            u = (dx * ct + dy * st) / rx
            v = (-dx * st + dy * ct) / ry
            if u * u + v * v <= 1.0:
                stamp(xx, yy, color)


def circle(cx, cy, r, color):
    ellipse(cx, cy, r, r, color)


def polygon(points, color):
    top = min(p[1] for p in points)
    bottom = max(p[1] for p in points)
    for yy in range(int(top * SS), int(bottom * SS) + 1):
        y = yy / SS
        crossings = []
        for (x1, y1), (x2, y2) in zip(points, points[1:] + points[:1]):
            if (y1 <= y < y2) or (y2 <= y < y1):
                crossings.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        crossings.sort()
        for left, right in zip(crossings[::2], crossings[1::2]):
            for xx in range(int(left * SS), int(right * SS) + 1):
                stamp(xx, yy, color)


def stroke(x1, y1, x2, y2, width, color):
    """A thick round-ended line segment."""
    pad = width / 2 + 2
    length2 = (x2 - x1) ** 2 + (y2 - y1) ** 2 or 1.0
    for yy in range(int((min(y1, y2) - pad) * SS),
                    int((max(y1, y2) + pad) * SS) + 1):
        for xx in range(int((min(x1, x2) - pad) * SS),
                        int((max(x1, x2) + pad) * SS) + 1):
            x, y = xx / SS, yy / SS
            t = max(0.0, min(1.0, ((x - x1) * (x2 - x1)
                                   + (y - y1) * (y2 - y1)) / length2))
            if math.hypot(x - (x1 + t * (x2 - x1)),
                          y - (y1 + t * (y2 - y1))) <= width / 2:
                stamp(xx, yy, color)


def arc(cx, cy, rx, ry, width, color, start, end):
    steps = 48
    prev = None
    for i in range(steps + 1):
        a = start + (end - start) * i / steps
        point = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            stroke(prev[0], prev[1], point[0], point[1], width, color)
        prev = point


def drop(cx, cy, size, color):
    """One fat raindrop: round belly, pointed top, white glint."""
    polygon([(cx, cy - size * 1.7), (cx - size * 0.78, cy + size * 0.35),
             (cx + size * 0.78, cy + size * 0.35)], color)
    circle(cx, cy + size * 0.35, size * 0.78, color)
    ellipse(cx - size * 0.3, cy + size * 0.45, size * 0.18, size * 0.3,
             (235, 248, 255), tilt=0.4)


# palette
INK = (38, 42, 58)
SKY_A = (96, 178, 226)
SKY_B = (214, 242, 248)
SUN = (255, 205, 64)
SUN_RIM = (255, 164, 44)
CLOUD = (62, 74, 99)
CLOUD_DARK = (44, 54, 78)
CLOUD_LIT = (96, 110, 138)
GRASS = (92, 176, 92)
GRASS_DARK = (64, 142, 74)
WOOD = (146, 102, 66)
SKIN = (246, 196, 156)
HAIR = (74, 48, 36)
RAIN = (64, 156, 238)
RAIN_PALE = (140, 205, 250)
WHITE = (252, 252, 248)
WET = (168, 196, 220)

# ---- sky: sunshine gradient, then the storm half
for row in range(SIZE):
    rect(0, row, SIZE, row + 1, blend(SKY_A, SKY_B, row / SIZE))
polygon([(470, 0), (1024, 0), (1024, 430), (900, 400), (780, 450),
         (660, 380), (550, 270), (500, 140)], (86, 112, 148))

# sun, still shining on the owner's half
for i in range(12):
    a = i * math.tau / 12 + 0.2
    stroke(150 + 92 * math.cos(a), 150 + 92 * math.sin(a),
           150 + 128 * math.cos(a), 150 + 128 * math.sin(a), 15, SUN_RIM)
circle(150, 150, 82, SUN_RIM)
circle(150, 150, 72, SUN)
circle(126, 138, 8, INK)                       # eyes, glancing right
circle(176, 138, 8, INK)
arc(150, 158, 34, 24, 8, INK, 0.25, math.pi - 0.25)
circle(104, 168, 13, (255, 170, 120))
circle(198, 168, 13, (255, 170, 120))

# ---- the cloud that waited: parked over the line, looking smug
for cx, cy, rx, ry in [(560, 150, 150, 92), (700, 108, 180, 112),
                       (860, 128, 190, 118), (980, 180, 130, 96),
                       (640, 205, 170, 82), (820, 215, 200, 86)]:
    ellipse(cx, cy, rx, ry, CLOUD)
for cx, cy, rx, ry in [(700, 92, 150, 78), (870, 104, 150, 82)]:
    ellipse(cx, cy, rx, ry, CLOUD_LIT)
for cx, cy, rx, ry in [(610, 238, 150, 56), (820, 248, 190, 58),
                       (965, 232, 110, 52)]:
    ellipse(cx, cy, rx, ry, CLOUD_DARK)
# face: eyes slid down toward the laundry, one raised brow, smirk.
# Drawn last and high on the lit band so the dark belly cannot eat it.
ellipse(742, 150, 31, 36, WHITE)
ellipse(826, 150, 31, 36, WHITE)
circle(728, 170, 14, INK)
circle(812, 170, 14, INK)
circle(733, 163, 5, WHITE)
circle(817, 163, 5, WHITE)
stroke(704, 102, 770, 86, 14, INK)             # brow up
stroke(792, 94, 860, 108, 14, INK)             # brow down
arc(788, 178, 54, 36, 12, INK, 0.1, math.pi * 0.75)
circle(668, 196, 16, (120, 134, 164))          # smug cheeks
circle(902, 196, 16, (120, 134, 164))

# ---- garden: fence, grass, path of dry ground on the sunny side
rect(0, 700, 1024, 1024, GRASS)
polygon([(0, 700), (1024, 700), (1024, 760), (0, 800)], GRASS_DARK)
for x in range(20, 1024, 86):
    rect(x, 640, x + 34, 760, (196, 164, 124))
    polygon([(x, 640), (x + 17, 616), (x + 34, 640)], (196, 164, 124))
rect(0, 676, 1024, 696, (172, 140, 102))
rect(0, 724, 1024, 744, (172, 140, 102))
ellipse(250, 960, 300, 70, (226, 208, 160))     # dry patch under owner
for x, y in [(90, 880), (420, 930), (700, 900), (940, 950), (560, 985)]:
    for dx in (-16, 0, 16):
        stroke(x + dx, y, x + dx * 1.6, y - 34, 7, GRASS_DARK)

# ---- the line, sagging under a full load
stroke(330, 372, 330, 820, 20, WOOD)           # left post
stroke(330, 372, 262, 440, 14, WOOD)
stroke(330, 372, 398, 440, 14, WOOD)
stroke(962, 348, 962, 820, 20, WOOD)           # right post
stroke(962, 348, 894, 416, 14, WOOD)
stroke(962, 348, 1024, 410, 14, WOOD)
line_points = []
for i in range(41):
    t = i / 40
    line_points.append((330 + 632 * t,
                        372 - 24 * t + 44 * math.sin(math.pi * t)))


def line_y(x):
    t = (x - 330) / 632
    return 372 - 24 * t + 44 * math.sin(math.pi * t)


def peg(x):
    y = line_y(x)
    rect(x - 9, y - 26, x + 9, y + 22, (240, 120, 60))
    rect(x - 9, y - 26, x + 9, y - 12, (255, 170, 90))


# garments, left to right: striped towel, THE white shirt, red dress,
# blue trousers, odd socks. Big shapes, readable at thumbnail size.
def towel(x0, x1, top, bottom):
    rect(x0, top, x1, bottom, (64, 190, 200))
    for i, y in enumerate(range(int(top) + 26, int(bottom) - 10, 44)):
        rect(x0, y, x1, y + 20, WHITE if i % 2 == 0 else (255, 214, 84))
    peg(x0 + 22)
    peg(x1 - 22)


def shirt(cx, top):
    polygon([(cx - 88, top), (cx - 150, top + 66), (cx - 104, top + 122),
             (cx - 80, top + 96), (cx - 80, top + 238), (cx + 80, top + 238),
             (cx + 80, top + 96), (cx + 104, top + 122),
             (cx + 150, top + 66), (cx + 88, top)], WHITE)
    arc(cx, top + 4, 40, 30, 12, (206, 220, 232), 0.1, math.pi - 0.1)
    peg(cx - 62)
    peg(cx + 62)


def dress(cx, top):
    polygon([(cx - 52, top), (cx + 52, top), (cx + 34, top + 104),
             (cx + 108, top + 252), (cx - 108, top + 252),
             (cx - 34, top + 104)], (232, 76, 92))
    rect(cx - 40, top + 96, cx + 40, top + 122, (255, 214, 84))
    for dx, dy in [(-58, 190), (8, 216), (62, 182), (-16, 160)]:
        circle(cx + dx, top + dy, 15, (255, 170, 190))
    peg(cx - 40)
    peg(cx + 40)


def trousers(cx, top):
    polygon([(cx - 66, top), (cx + 66, top), (cx + 58, top + 246),
             (cx + 14, top + 246), (cx, top + 96), (cx - 14, top + 246),
             (cx - 58, top + 246)], (56, 96, 196))
    rect(cx - 66, top, cx + 66, top + 30, (40, 72, 158))
    peg(cx - 48)
    peg(cx + 48)


towel(356, 486, line_y(420) + 6, line_y(420) + 216)
shirt(596, line_y(596) + 4)
dress(776, line_y(776) + 4)
trousers(902, line_y(902) + 4)

# the line itself, over the garment tops
for (x1, y1), (x2, y2) in zip(line_points, line_points[1:]):
    stroke(x1, y1, x2, y2, 7, INK)

# ---- first rain: fat drops ONLY over the laundry, none on the owner
for x, y, s in [(470, 330, 17), (540, 300, 20), (618, 336, 16),
                (690, 292, 21), (752, 344, 17), (830, 300, 20),
                (900, 340, 16), (958, 306, 19), (580, 392, 15),
                (716, 398, 15), (862, 402, 15)]:
    drop(x, y, s, RAIN)
for x, y in [(500, 452), (660, 470), (800, 486), (930, 470)]:
    drop(x, y, 12, RAIN_PALE)
# the drop that lands first, huge, right over the white shirt
drop(596, 300, 30, RAIN)
# wet spots already blooming on the shirt and towel
for cx, cy, r in [(560, 470, 30), (640, 520, 24), (596, 578, 34),
                  (530, 548, 18), (668, 452, 16)]:
    ellipse(cx, cy, r, r * 0.72, WET)
for cx, cy in [(560, 470), (596, 578)]:
    for a in (-0.9, -0.45, 0.0, 0.45, 0.9):
        stroke(cx, cy - 8, cx + 30 * math.sin(a), cy - 34 * math.cos(a),
               6, RAIN_PALE)
ellipse(420, 500, 34, 22, (40, 140, 160))
ellipse(776, 560, 40, 26, (190, 54, 72))
# drips off the hems; it is only the first second, so the puddle is
# still just a hopeful dark patch with two ripple rings
for x, y in [(540, 668), (640, 674), (776, 676), (902, 668)]:
    drop(x, y, 11, RAIN)
ellipse(710, 856, 150, 24, (104, 168, 120))
ellipse(710, 852, 104, 16, (140, 200, 236))
arc(668, 852, 42, 9, 6, WHITE, 0.15, math.pi - 0.15)
arc(766, 858, 30, 8, 6, WHITE, 0.15, math.pi - 0.15)
# short rain streaks slanting in under the cloud, over the line only
for x, y in [(452, 268), (656, 252), (724, 272), (880, 258), (986, 286),
             (516, 372), (812, 380)]:
    stroke(x, y, x - 14, y + 44, 7, RAIN_PALE)

# ---- the owner: empty basket, one peg left in hand, face to the sky
# legs and shoes
stroke(196, 856, 182, 968, 44, (70, 80, 120))
stroke(262, 856, 282, 968, 44, (70, 80, 120))
ellipse(172, 982, 42, 18, (216, 72, 72))
ellipse(296, 982, 42, 18, (216, 72, 72))
# body: mustard jumper
polygon([(150, 700), (308, 700), (330, 880), (128, 880)], (244, 172, 52))
rect(128, 848, 330, 880, (222, 146, 36))
# left arm down, still holding the spare peg
stroke(158, 724, 104, 846, 40, (244, 172, 52))
circle(102, 856, 24, SKIN)
rect(92, 856, 108, 902, (240, 120, 60))
# right arm flung up at the cloud
stroke(302, 724, 404, 612, 40, (244, 172, 52))
circle(412, 604, 25, SKIN)
stroke(424, 588, 452, 556, 13, SKIN)           # pointing finger
# head, tilted back, betrayal in full
ellipse(232, 606, 92, 100, SKIN)
ellipse(232, 528, 96, 52, HAIR)                # hair cap
circle(146, 560, 34, HAIR)                     # bun
ellipse(232, 556, 88, 40, SKIN)
ellipse(196, 606, 24, 30, WHITE)               # wide eyes, up-right
ellipse(268, 606, 24, 30, WHITE)
circle(206, 590, 11, INK)
circle(278, 590, 11, INK)
stroke(168, 560, 220, 544, 11, HAIR)           # brows shot up
stroke(246, 544, 298, 560, 11, HAIR)
ellipse(234, 646, 16, 22, (146, 66, 60))       # the O of disbelief
circle(160, 648, 17, (250, 168, 140))
circle(308, 648, 17, (250, 168, 140))
# one single drop has reached her forehead -- the exact second
drop(300, 516, 15, RAIN)
# empty basket dropped at her feet, pegs spilled
polygon([(330, 896), (520, 896), (492, 1000), (358, 1000)],
        (196, 140, 84))
for y in (926, 956, 984):
    stroke(344, y, 506, y, 9, (160, 108, 58))
for x in (386, 425, 464):
    stroke(x, 896, x - 8, 1000, 9, (160, 108, 58))
arc(425, 896, 92, 54, 13, (160, 108, 58), math.pi, math.tau)
for x, y, a in [(548, 972, 0.5), (584, 992, -0.4), (310, 986, 0.9)]:
    stroke(x, y, x + 34 * math.cos(a), y + 34 * math.sin(a), 13,
           (240, 120, 60))


def write_png(path):
    raw = bytearray()
    for y in range(SIZE):
        raw.append(0)
        for x in range(SIZE):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * W + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += pixels[i]
                    g += pixels[i + 1]
                    b += pixels[i + 2]
            n = SS * SS
            raw += bytes((r // n, g // n, b // n))

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


if __name__ == "__main__":
    try:
        os.makedirs("/output", exist_ok=True)
        write_png("/output/entry.png")
    except OSError:
        here = os.path.dirname(os.path.abspath(__file__))
        os.makedirs(os.path.join(here, "output"), exist_ok=True)
        write_png(os.path.join(here, "output", "entry.png"))
