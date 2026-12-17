#!/usr/bin/env python3
"""Sleepy owl barista pouring a hilariously crooked latte heart.

Pure Python 3.13 standard library: a small anti-aliased rasterizer
(ellipses, polygons, thick strokes, beziers) writes a deterministic
1024x1024 PNG via zlib/struct. No third-party code, no randomness.
"""
import math
import os
import struct
import zlib

W = H = 1024
px = bytearray(W * H * 3)


def blend(x, y, color, a=1.0):
    if a <= 0.0 or x < 0 or y < 0 or x >= W or y >= H:
        return
    i = (y * W + x) * 3
    if a >= 1.0:
        px[i], px[i + 1], px[i + 2] = color
    else:
        px[i] = int(px[i] * (1 - a) + color[0] * a)
        px[i + 1] = int(px[i + 1] * (1 - a) + color[1] * a)
        px[i + 2] = int(px[i + 2] * (1 - a) + color[2] * a)


def ellipse(cx, cy, rx, ry, color, a=1.0, rot=0.0):
    """Filled (optionally rotated) ellipse with a soft 1px edge."""
    r = max(rx, ry) + 2
    cs, sn = math.cos(rot), math.sin(rot)
    for y in range(max(0, int(cy - r)), min(H, int(cy + r) + 1)):
        for x in range(max(0, int(cx - r)), min(W, int(cx + r) + 1)):
            dx, dy = x - cx, y - cy
            u = (dx * cs + dy * sn) / rx
            v = (-dx * sn + dy * cs) / ry
            d = u * u + v * v
            if d < 1.0:
                edge = min(1.0, (1.0 - math.sqrt(d)) * min(rx, ry) * 0.9)
                blend(x, y, color, a * max(0.0, edge))


def circle(cx, cy, r, color, a=1.0):
    ellipse(cx, cy, r, r, color, a)


def polygon(points, color, a=1.0):
    """Scanline polygon fill."""
    ys = [p[1] for p in points]
    for y in range(max(0, int(min(ys))), min(H, int(max(ys)) + 1)):
        nodes = []
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for k in range(0, len(nodes) - 1, 2):
            for x in range(max(0, int(nodes[k])), min(W, int(nodes[k + 1]) + 1)):
                blend(x, y, color, a)


def thick_line(p1, p2, width, color, a=1.0):
    (x1, y1), (x2, y2) = p1, p2
    r = width / 2 + 2
    length2 = (x2 - x1) ** 2 + (y2 - y1) ** 2 or 1.0
    for y in range(max(0, int(min(y1, y2) - r)), min(H, int(max(y1, y2) + r) + 1)):
        for x in range(max(0, int(min(x1, x2) - r)), min(W, int(max(x1, x2) + r) + 1)):
            t = max(0.0, min(1.0, ((x - x1) * (x2 - x1) + (y - y1) * (y2 - y1)) / length2))
            d = math.hypot(x - (x1 + t * (x2 - x1)), y - (y1 + t * (y2 - y1)))
            if d < width / 2 + 1:
                blend(x, y, color, a * max(0.0, min(1.0, width / 2 + 0.5 - d)))


def stroke(points, width, color, a=1.0, closed=False):
    pts = list(points) + ([points[0]] if closed else [])
    for i in range(len(pts) - 1):
        thick_line(pts[i], pts[i + 1], width, color, a)
    for p in pts:
        circle(p[0], p[1], width / 2, color, a)


def bezier(p0, p1, p2, p3, steps=40):
    out = []
    for i in range(steps + 1):
        t = i / steps
        mt = 1 - t
        out.append((
            mt ** 3 * p0[0] + 3 * mt * mt * t * p1[0] + 3 * mt * t * t * p2[0] + t ** 3 * p3[0],
            mt ** 3 * p0[1] + 3 * mt * mt * t * p1[1] + 3 * mt * t * t * p2[1] + t ** 3 * p3[1],
        ))
    return out


def arc(cx, cy, rx, ry, a0, a1, width, color, alpha=1.0):
    pts = [(cx + rx * math.cos(a0 + (a1 - a0) * i / 48),
            cy + ry * math.sin(a0 + (a1 - a0) * i / 48)) for i in range(49)]
    stroke(pts, width, color, alpha)


def rounded_rect(x0, y0, x1, y1, r, color, a=1.0):
    polygon([(x0 + r, y0), (x1 - r, y0), (x1, y0 + r), (x1, y1 - r),
             (x1 - r, y1), (x0 + r, y1), (x0, y1 - r), (x0, y0 + r)], color, a)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x1 - r, y1 - r), (x0 + r, y1 - r)):
        circle(cx, cy, r, color, a)


# Palette: deep teal/indigo stage, warm amber rim light, coral mug.
INK = (38, 24, 30)
BROWN = (146, 92, 58)
BROWN_D = (104, 62, 40)
BROWN_L = (190, 132, 84)
CREAM = (250, 231, 199)
CREAM_D = (236, 205, 160)
TEAL = (24, 128, 122)
TEAL_D = (16, 92, 92)
AMBER = (255, 178, 84)
CORAL = (232, 84, 72)
CORAL_D = (188, 58, 54)
COFFEE = (74, 42, 28)
MILK = (255, 248, 232)


def background():
    for y in range(H):
        t = y / H
        top, bot = (18, 24, 54), (10, 46, 54)
        row = tuple(int(top[i] * (1 - t) + bot[i] * t) for i in range(3))
        for x in range(W):
            # warm cafe glow behind the owl, cool vignette at the corners
            glow = max(0.0, 1.0 - math.hypot(x - 500, y - 470) / 620)
            vig = max(0.0, (math.hypot(x - 512, y - 512) - 560) / 420)
            i = (y * W + x) * 3
            for c in range(3):
                warm = (96, 62, 26)[c] * glow * glow
                px[i + c] = max(0, min(255, int(row[c] + warm - 26 * vig)))
    # soft bokeh lamps
    for cx, cy, r, a in ((900, 120, 58, .05), (830, 300, 30, .045),
                         (950, 470, 22, .04)):
        circle(cx, cy, r, AMBER, a)
        circle(cx, cy, r * 0.55, (255, 220, 160), a)
    # counter
    polygon([(0, 842), (W, 842), (W, H), (0, H)], (52, 34, 34))
    polygon([(0, 842), (W, 842), (W, 872), (0, 872)], (96, 60, 44))
    thick_line((0, 844), (W, 844), 6, AMBER, 0.55)
    for x in range(60, W, 150):
        thick_line((x, 900), (x - 30, 1010), 5, (40, 26, 28), 0.7)


def owl():
    # amber rim light peeking on the upper right, then dark outline, then body
    ellipse(452, 512, 306, 352, AMBER)
    ellipse(440, 522, 306, 352, INK)
    ellipse(440, 522, 292, 338, BROWN)
    # ear tufts (ruffled): layered zigzag spikes
    for sign in (-1, 1):
        base = 440 + sign * 205
        for k, (dx, dy, ln) in enumerate(((0, 0, 92), (46, 26, 72), (-40, 30, 62))):
            tip = (base + sign * (dx + 34), 252 - ln + dy)
            polygon([(base + sign * (dx - 52), 300 + dy), (base + sign * (dx + 56), 296 + dy), tip],
                    BROWN_D if k else BROWN)
            stroke([(base + sign * (dx - 52), 300 + dy), tip, (base + sign * (dx + 56), 296 + dy)],
                   7, INK)
    # head feather ruffles along the cheeks
    for sign in (-1, 1):
        for k in range(4):
            y = 470 + k * 62
            x = 440 + sign * (268 - k * 16)
            polygon([(x, y), (x + sign * 54, y + 30), (x - sign * 6, y + 58)], BROWN_D)
    # face discs
    ellipse(440, 432, 238, 196, CREAM_D)
    ellipse(352, 424, 128, 142, CREAM)
    ellipse(528, 424, 128, 142, CREAM)
    # brow feathers: one drooping, one raised in concentration
    stroke(bezier((252, 330), (330, 292), (420, 306), (452, 356)), 26, BROWN_D)
    stroke(bezier((452, 330), (520, 272), (612, 282), (640, 330)), 26, BROWN_D)
    # wide-open right eye (concentrating on the pour)
    circle(528, 428, 74, INK)
    circle(528, 428, 64, (255, 190, 70))
    circle(540, 436, 34, INK)
    circle(552, 414, 13, (255, 255, 255))
    circle(520, 452, 6, (255, 255, 255), 0.85)
    # half-shut left eye: heavy lid, sliver of pupil, sleepy lash line
    circle(352, 428, 74, INK)
    circle(352, 428, 64, (255, 190, 70))
    circle(352, 448, 32, INK)
    ellipse(352, 392, 78, 62, BROWN_L)          # the drooping lid
    ellipse(352, 386, 78, 56, BROWN)
    for k in range(3):                          # ruffled feather lines on the lid
        arc(318 + k * 36, 372, 20, 13, math.pi * 0.1, math.pi * 0.9, 6, BROWN_D, 0.8)
    arc(352, 428, 72, 66, math.pi * 0.08, math.pi * 0.92, 13, INK)   # lash line
    for k, ang in enumerate((0.25, 0.5, 0.75)):                      # three sleepy lashes
        x = 352 + 72 * math.cos(math.pi * ang)
        y = 428 + 66 * math.sin(math.pi * ang)
        thick_line((x, y), (x - 8 + k * 8, y + 26), 8, INK)
    # blush + beak
    ellipse(268, 540, 44, 24, (244, 150, 120), 0.55)
    ellipse(612, 540, 44, 24, (244, 150, 120), 0.55)
    polygon([(440, 512), (398, 478), (482, 478)], (245, 150, 52))
    polygon([(440, 512), (398, 478), (482, 478)], (245, 150, 52))
    stroke([(398, 478), (440, 512), (482, 478)], 7, INK)
    thick_line((440, 512), (440, 528), 6, INK)
    # belly + chest feather chevrons above the apron
    ellipse(440, 730, 196, 168, CREAM)
    for row, y in enumerate((612, 652)):
        for k in range(5):
            x = 330 + k * 56 + (28 if row else 0)
            arc(x, y, 24, 16, math.pi * 0.15, math.pi * 0.85, 7, CREAM_D)
    # teal apron with straps, pocket and a crooked bow
    stroke(bezier((336, 684), (324, 620), (326, 592), (340, 570)), 22, TEAL_D)
    stroke(bezier((544, 684), (556, 620), (554, 592), (540, 570)), 22, TEAL_D)
    apron = [(318, 676), (562, 676), (596, 898), (284, 898)]
    polygon(apron, TEAL)
    stroke(apron, 8, INK, closed=True)
    thick_line((318, 676), (562, 676), 10, TEAL_D)
    rounded_rect(392, 768, 492, 846, 14, TEAL_D)
    stroke([(392, 782), (492, 782)], 6, CREAM, 0.8)
    polygon([(440, 700), (398, 678), (402, 722)], CORAL)   # lopsided bow
    polygon([(440, 700), (488, 684), (480, 726)], CORAL)
    circle(440, 702, 13, CORAL_D)
    # feet peeking under the apron on the counter
    for cx in (352, 528):
        for k in (-1, 0, 1):
            thick_line((cx, 898), (cx + k * 30, 926), 13, (245, 150, 52))


def wing_and_pitcher():
    # left wing drooping sleepily against the body, tip resting on the counter
    ellipse(212, 700, 66, 162, INK, rot=0.22)
    ellipse(216, 696, 57, 152, BROWN_D, rot=0.22)
    for k in range(3):   # long feather lines running down the wing
        x = 186 + k * 30
        stroke(bezier((x + 26, 566), (x, 660), (x - 6, 760), (x + 8, 842)), 8, BROWN, 0.9)
    for k in range(3):   # ruffled feather tips at the wing's lower edge
        polygon([(176 + k * 32, 838), (200 + k * 32, 838), (188 + k * 32, 864)], BROWN_D)
    # right wing reaching out, carefully holding the pitcher
    arm = bezier((648, 596), (736, 568), (792, 542), (812, 512))
    stroke(arm, 104, INK)
    stroke(arm, 88, BROWN_D)
    for k in range(3):
        arc(700 + k * 44, 596 - k * 26, 40, 26, math.pi * 0.05, math.pi * 0.8, 8, BROWN)
    # steel milk pitcher, tilted toward the mug
    body = [(712, 452), (838, 420), (862, 556), (826, 628), (726, 640), (688, 556)]
    polygon([(x + 7, y - 6) for x, y in body], AMBER)       # rim light
    polygon(body, (196, 208, 220))
    stroke(body, 8, INK, closed=True)
    polygon([(712, 452), (838, 420), (846, 478), (704, 512)], (226, 236, 244))
    ellipse(776, 438, 66, 20, (120, 134, 150), rot=-0.24)   # open top
    ellipse(776, 440, 54, 14, MILK, rot=-0.24)              # milk surface
    polygon([(700, 470), (648, 512), (700, 540)], (196, 208, 220))  # spout
    stroke([(700, 470), (648, 512), (700, 540)], 7, INK)
    arc(856, 520, 44, 62, -math.pi * 0.55, math.pi * 0.55, 17, INK)  # handle
    arc(856, 520, 44, 62, -math.pi * 0.55, math.pi * 0.55, 10, (160, 174, 190))
    # wingtip feathers gripping the handle
    for k in range(3):
        ellipse(846 + k * 13, 496 + k * 28, 23, 12, BROWN, rot=0.7)
    # (the milk stream is drawn in mug(), on top of the coffee surface)


def heart_points(cx, cy, scale, tilt, squash):
    """Parametric heart, deliberately lopsided: one lobe swollen, tip bent."""
    pts = []
    for i in range(90):
        t = 2 * math.pi * i / 90
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        if x < 0:
            x *= 1.28                      # left lobe much bigger than the right
            y *= 1.06
        else:
            x *= 0.72
        bend = 0.16 * max(0.0, -y)        # tip curls sideways
        sx, sy = x + bend, -y             # math y-up -> screen y-down
        cs, sn = math.cos(tilt), math.sin(tilt)
        pts.append((cx + (sx * cs - sy * sn) * scale,
                    cy + (sx * sn + sy * cs) * scale * squash))
    return pts


def mug():
    # (no steam: at thumbnail size it reads as a second milk stream)
    # handle behind the body
    arc(902, 812, 62, 78, -math.pi * 0.52, math.pi * 0.52, 40, INK)
    arc(902, 812, 62, 78, -math.pi * 0.52, math.pi * 0.52, 28, CORAL)
    # body with amber rim on the right
    body = [(566, 716), (888, 716), (862, 918), (820, 952), (634, 952), (592, 918)]
    polygon([(x + 8, y - 5) for x, y in body], AMBER)
    polygon(body, CORAL)
    stroke(body, 9, INK, closed=True)
    polygon([(566, 716), (888, 716), (880, 786), (574, 786)], CORAL_D, 0.35)
    ellipse(660, 838, 34, 74, (255, 170, 150), 0.5, rot=0.12)   # gloss
    # coffee surface: a tall top-down ellipse so the latte art has room
    ellipse(727, 712, 164, 76, INK)
    ellipse(727, 710, 154, 68, COFFEE)
    ellipse(727, 708, 142, 60, (96, 56, 34))
    # THE crooked heart: huge, tilted, one lobe swollen, tip bent, dripping
    heart = heart_points(730, 702, 5.9, tilt=0.22, squash=0.62)
    polygon(heart, MILK)
    stroke(heart, 6, MILK, closed=True)
    stroke(heart, 3, COFFEE, 0.55, closed=True)   # thin edge so the shape pops
    drip = bezier((806, 730), (840, 744), (852, 738), (862, 750))
    stroke(drip, 9, MILK, 0.95)
    circle(866, 752, 8, MILK)
    circle(640, 686, 9, MILK, 0.9)          # stray splash blobs
    circle(618, 712, 6, MILK, 0.85)
    # the careful milk stream, curving from the spout into the heart's notch
    stream = bezier((652, 514), (688, 592), (716, 632), (734, 676))
    stroke(stream, 15, (210, 190, 170), 0.5)
    stroke(stream, 9, MILK)
    circle(736, 682, 11, MILK)
    circle(706, 668, 6, MILK, 0.9)
    circle(762, 672, 5, MILK, 0.9)


def sleepy_zs():
    # three drifting Z's, growing as they float away
    for cx, cy, s, a in ((112, 210, 25, 0.9), (68, 120, 36, 0.65)):
        pts = [(cx - s, cy - s), (cx + s, cy - s), (cx - s, cy + s), (cx + s, cy + s)]
        stroke(pts, 13, (196, 224, 248), a)


def save_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += px[y * W * 3:(y + 1) * W * 3]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    background()
    sleepy_zs()
    owl()
    wing_and_pitcher()
    mug()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    save_png(os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
