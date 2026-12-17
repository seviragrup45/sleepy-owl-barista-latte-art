"""Brewed to Perfection: A Sleepy Owl Barista's First Latte Art.

One 1024x1024 picture, drawn by a deterministic stdlib-only program:
a tiny sleepy owl barista (one eye half-shut, ruffled feathers, mint
apron, FIRST DAY badge) pours steamed milk from a tilted steel
pitcher into a giant red mug, revealing a hilariously crooked heart
(one huge lobe, one tiny, tilted). Chosen from 3 concepts for the
winner pattern: one gag readable in one second, evidence huge and
attached to the subject, close crop, high contrast.
Revision round: pitcher rebuilt as a rotated jug profile, crooked
heart rebalanced so it reads as a heart, badge text fitted, ear
tufts softened, steam strings removed.
"""
"""Tiny deterministic flat-illustration rasteriser, stdlib only.

Renders at 2x supersample with scanline polygon fills, downsamples to
1024x1024 and writes a PNG with a hand-rolled encoder. No network,
no fonts, no third-party code: every shape is authored coordinates.
"""
import math
import struct
import zlib

SS = 2
W = H = 1024
SW = SH = W * SS
px = bytearray(SW * SH * 3)


def C(hexs):
    return bytes.fromhex(hexs)


def fill_poly(pts, color):
    pts = [(x * SS, y * SS) for x, y in pts]
    ys = [p[1] for p in pts]
    y0 = max(0, int(math.floor(min(ys))))
    y1 = min(SH - 1, int(math.ceil(max(ys))))
    n = len(pts)
    for y in range(y0, y1 + 1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            x1, y1e = pts[i]
            x2, y2e = pts[(i + 1) % n]
            if (y1e <= yc < y2e) or (y2e <= yc < y1e):
                xs.append(x1 + (yc - y1e) * (x2 - x1) / (y2e - y1e))
        xs.sort()
        row = y * SW * 3
        for i in range(0, len(xs) - 1, 2):
            a = max(0, int(math.ceil(xs[i] - 0.5)))
            b = min(SW - 1, int(math.floor(xs[i + 1] - 0.5)))
            if b >= a:
                s = row + a * 3
                px[s:s + (b - a + 1) * 3] = color * (b - a + 1)


def rect(x0, y0, x1, y1, color):
    fill_poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], color)


def ellipse(cx, cy, rx, ry, color, rot=0.0, a0=0.0, a1=360.0):
    steps = max(24, int(abs(a1 - a0) / 4))
    pts = []
    cr, sr = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    for i in range(steps + 1):
        t = math.radians(a0 + (a1 - a0) * i / steps)
        x, y = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + x * cr - y * sr, cy + x * sr + y * cr))
    if abs(a1 - a0) < 359:
        pts.append((cx, cy))
    fill_poly(pts, color)


def circle(cx, cy, r, color):
    ellipse(cx, cy, r, r, color)


def ring(cx, cy, r, width, color, a0=0.0, a1=360.0):
    steps = max(24, int(abs(a1 - a0) / 3))
    pts = [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / steps)),
            cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / steps)))
           for i in range(steps + 1)]
    thick_line(pts, width, color)


def thick_line(pts, width, color):
    r = width / 2.0
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        dx, dy = x2 - x1, y2 - y1
        L = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / L * r, dx / L * r
        fill_poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
                   (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], color)
    for x, y in pts:
        circle(x, y, r, color)


def bez(p0, p1, p2, p3, n=28):
    out = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        out.append((u**3 * p0[0] + 3 * u * u * t * p1[0] +
                    3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] +
                    3 * u * t * t * p2[1] + t**3 * p3[1]))
    return out


def shape(segs, color):
    pts = []
    for s in segs:
        pts.extend(bez(*s)[:-1])
    fill_poly(pts, color)


def rrect(x0, y0, x1, y1, r, color, rot=0.0, cx=None, cy=None):
    pts = []
    for ccx, ccy, a0 in [(x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0),
                         (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)]:
        for i in range(9):
            t = math.radians(a0 + 90 * i / 8)
            pts.append((ccx + r * math.cos(t), ccy + r * math.sin(t)))
    if rot:
        cx = (x0 + x1) / 2 if cx is None else cx
        cy = (y0 + y1) / 2 if cy is None else cy
        cr, sr = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        pts = [(cx + (x - cx) * cr - (y - cy) * sr,
                cy + (x - cx) * sr + (y - cy) * cr) for x, y in pts]
    fill_poly(pts, color)


def star(cx, cy, r, color, rot=-90.0, inner=0.45):
    pts = []
    for i in range(10):
        t = math.radians(rot + i * 36)
        rr = r if i % 2 == 0 else r * inner
        pts.append((cx + rr * math.cos(t), cy + rr * math.sin(t)))
    fill_poly(pts, color)


def heart(cx, cy, size, color, rot=0.0, left=1.0, right=1.0, ysquash=1.0):
    pts = []
    cr, sr = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    for i in range(72):
        t = 2 * math.pi * i / 72
        x = 16 * math.sin(t) ** 3
        y = (13 * math.cos(t) - 5 * math.cos(2 * t) -
             2 * math.cos(3 * t) - math.cos(4 * t))
        x *= left if x < 0 else right
        x, y = x * size / 17.0, -y * size / 17.0 * ysquash
        pts.append((cx + x * cr - y * sr, cy + x * sr + y * cr))
    fill_poly(pts, color)


GLYPHS = {
    'A': [[(0, 1), (.35, 0), (.7, 1)], [(.16, .64), (.54, .64)]],
    'B': [[(0, 0), (0, 1)], [(0, 0), (.4, 0), (.58, .16), (.58, .34), (.4, .5), (0, .5)],
          [(0, .5), (.44, .5), (.62, .68), (.62, .84), (.44, 1), (0, 1)]],
    'C': [[(.62, .18), (.42, .02), (.18, .08), (.02, .3), (.02, .7), (.18, .92), (.42, .98), (.62, .82)]],
    'D': [[(0, 0), (0, 1)], [(0, 0), (.38, 0), (.64, .24), (.64, .76), (.38, 1), (0, 1)]],
    'E': [[(.6, 0), (0, 0), (0, 1), (.6, 1)], [(0, .5), (.48, .5)]],
    'F': [[(.6, 0), (0, 0), (0, 1)], [(0, .5), (.46, .5)]],
    'G': [[(.64, .2), (.44, .02), (.18, .08), (.02, .3), (.02, .72), (.2, .94), (.46, .98), (.66, .84), (.66, .58), (.42, .58)]],
    'H': [[(0, 0), (0, 1)], [(.66, 0), (.66, 1)], [(0, .5), (.66, .5)]],
    'I': [[(.33, 0), (.33, 1)], [(.08, 0), (.58, 0)], [(.08, 1), (.58, 1)]],
    'K': [[(0, 0), (0, 1)], [(.62, 0), (.02, .54)], [(.2, .38), (.64, 1)]],
    'L': [[(0, 0), (0, 1), (.6, 1)]],
    'M': [[(0, 1), (0, 0), (.35, .55), (.7, 0), (.7, 1)]],
    'N': [[(0, 1), (0, 0), (.68, 1), (.68, 0)]],
    'O': [[(.35, 0), (.58, .08), (.7, .3), (.7, .7), (.58, .92), (.35, 1), (.12, .92), (0, .7), (0, .3), (.12, .08), (.35, 0)]],
    'P': [[(0, 1), (0, 0), (.44, 0), (.64, .16), (.64, .38), (.44, .54), (0, .54)]],
    'R': [[(0, 1), (0, 0), (.44, 0), (.64, .16), (.64, .38), (.44, .54), (0, .54)], [(.4, .54), (.66, 1)]],
    'S': [[(.62, .16), (.42, .02), (.16, .08), (.02, .28), (.14, .46), (.52, .56), (.68, .72), (.56, .94), (.3, .98), (.06, .86)]],
    'T': [[(0, 0), (.7, 0)], [(.35, 0), (.35, 1)]],
    'U': [[(0, 0), (0, .72), (.16, .94), (.38, .98), (.56, .9), (.68, .7), (.68, 0)]],
    'V': [[(0, 0), (.35, 1), (.7, 0)]],
    'W': [[(0, 0), (.16, 1), (.35, .35), (.54, 1), (.7, 0)]],
    'Y': [[(0, 0), (.35, .48), (.7, 0)], [(.35, .48), (.35, 1)]],
    'Z': [[(0, 0), (.66, 0), (0, 1), (.66, 1)]],
    '0': [[(.35, 0), (.58, .08), (.7, .3), (.7, .7), (.58, .92), (.35, 1), (.12, .92), (0, .7), (0, .3), (.12, .08), (.35, 0)]],
    '3': [[(.08, .12), (.34, .02), (.56, .14), (.52, .38), (.3, .5)], [(.3, .5), (.56, .56), (.62, .8), (.42, .98), (.12, .9)]],
}
ADV = {' ': 0.52, 'I': 0.66, '.': 0.42, ':': 0.42, "'": 0.34}


def _adv(ch):
    return ADV.get(ch, 0.86)


def draw_glyph(ch, origin, size, color, width, rot=0.0):
    """origin = top-left of glyph box; rot degrees clockwise about origin."""
    cr, sr = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    def tr(p):
        x, y = p[0] * size, p[1] * size
        return (origin[0] + x * cr - y * sr, origin[1] + x * sr + y * cr)

    if ch == '.':
        circle(*tr((0.14, 0.94)), width * 0.62, color)
        return
    if ch == ':':
        circle(*tr((0.14, 0.3)), width * 0.62, color)
        circle(*tr((0.14, 0.72)), width * 0.62, color)
        return
    if ch == "'":
        thick_line([tr((0.16, 0.02)), tr((0.1, 0.3))], width, color)
        return
    for line in GLYPHS[ch]:
        thick_line([tr(p) for p in line], width, color)


def text(s, cx, top, size, color, width=None, tracking=0.0):
    width = width or size * 0.17
    total = (sum(_adv(ch) for ch in s) + tracking * (len(s) - 1)) * size
    x = cx - total / 2
    for ch in s:
        if ch != ' ':
            draw_glyph(ch, (x, top), size, color, width)
        x += (_adv(ch) + tracking) * size
    return total


def text_arc(s, cx, cy, radius, size, color, width=None, flip=False,
             spread=None):
    """Letters along a circular arc, centred at top (or bottom if flip)."""
    width = width or size * 0.17
    total = sum(_adv(ch) for ch in s) * size
    span = spread if spread is not None else total / radius
    cursor = -span / 2
    for ch in s:
        adv = _adv(ch) * size
        mid = cursor + adv / 2 / radius
        if flip:
            ang = math.pi / 2 - mid
            rot = math.degrees(-mid)
            # glyph top points toward centre: origin offset tangentially
            gx = cx + radius * math.cos(ang)
            gy = cy + radius * math.sin(ang)
            # place so glyph box centre sits on arc, rotated to read L->R
            ox = gx - math.cos(math.radians(rot)) * 0.35 * size \
                + math.sin(math.radians(rot)) * 0.5 * size
            oy = gy - math.sin(math.radians(rot)) * 0.35 * size \
                - math.cos(math.radians(rot)) * 0.5 * size
        else:
            ang = -math.pi / 2 + mid
            rot = math.degrees(mid)
            gx = cx + radius * math.cos(ang)
            gy = cy + radius * math.sin(ang)
            ox = gx - math.cos(math.radians(rot)) * 0.35 * size \
                + math.sin(math.radians(rot)) * 0.5 * size
            oy = gy - math.sin(math.radians(rot)) * 0.35 * size \
                - math.cos(math.radians(rot)) * 0.5 * size
        if ch != ' ':
            draw_glyph(ch, (ox, oy), size, color, width, rot=rot)
        cursor += adv / radius


def save(path="/output/entry.png"):
    rows = []
    for y in range(H):
        row = bytearray(W * 3)
        r0 = (2 * y) * SW * 3
        r1 = (2 * y + 1) * SW * 3
        for x in range(W):
            i = x * 6
            o = x * 3
            row[o] = (px[r0 + i] + px[r0 + i + 3] +
                      px[r1 + i] + px[r1 + i + 3]) >> 2
            row[o + 1] = (px[r0 + i + 1] + px[r0 + i + 4] +
                          px[r1 + i + 1] + px[r1 + i + 4]) >> 2
            row[o + 2] = (px[r0 + i + 2] + px[r0 + i + 5] +
                          px[r1 + i + 2] + px[r1 + i + 5]) >> 2
        rows.append(b"\x00" + bytes(row))
    raw = b"".join(rows)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(raw, 9)) +
           chunk(b"IEND", b""))
    try:
        with open(path, "wb") as f:
            f.write(png)
    except OSError:
        with open("entry.png", "wb") as f:
            f.write(png)
    print("entry.png", W, H, len(png), "bytes")
    return png



TEAL=C('124F52'); TEAL_D=C('0B383C'); AMBER=C('F2A541'); CREAM=C('F7E3BC')
BROWN=C('7A4A28'); BROWN_D=C('5D3719'); FACE=C('F6E3C2'); MINT=C('6FBF9B')
MINT_D=C('4E9A78'); RED=C('D64541'); RED_D=C('B23330'); COFFEE=C('46260F')
WHITE=C('FFF8EC'); INK=C('2B1B10'); PINK=C('F2A0A0'); STEEL=C('C9D6D8')
STEEL_D=C('8FA8AD'); ORANGE=C('F07F2E')

# background: deep teal cafe, amber morning window behind the owl
rect(0,0,1024,1024,TEAL)
circle(355,365,345,AMBER)
circle(355,365,300,C('F7C873'))
for a in range(0,360,30):
    x1=355+300*math.cos(math.radians(a)); y1=365+300*math.sin(math.radians(a))
    x2=355+345*math.cos(math.radians(a)); y2=365+345*math.sin(math.radians(a))
    thick_line([(x1,y1),(x2,y2)],10,AMBER)
# hanging menu dots / bunting top right
thick_line([(700,60),(1024,20)],6,TEAL_D)
for i,(x,y,col) in enumerate([(745,52,RED),(815,42,AMBER),(885,33,MINT),(955,25,PINK)]):
    fill_poly([(x-26,y),(x+26,y-4),(x,y+52)],col)
# counter
rect(0,852,1024,1024,C('6B3A2A'))
rect(0,852,1024,878,C('8A5138'))
ellipse(770,985,250,34,C('4E2A1D'))

# ---- owl body + apron (behind mug) ----
ellipse(345,665,238,300,BROWN)
ellipse(345,700,170,235,FACE)
# apron
shape([((215,585),(300,560),(390,560),(475,585)),
       ((475,585),(500,760),(495,905),(470,965)),
       ((470,965),(380,995),(310,995),(220,965)),
       ((220,965),(195,905),(190,760),(215,585))],MINT)
thick_line([(250,575),(285,470)],26,MINT_D)
thick_line([(440,575),(405,470)],26,MINT_D)
rrect(285,790,405,885,18,MINT_D)
rrect(300,805,390,870,14,MINT)
circle(345,690,64,RED)
ring(345,690,64,7,WHITE)
text('FIRST',345,652,24,WHITE)
text('DAY',345,684,24,WHITE)

# ---- head ----
# ruffled ear tufts
for pts in [[(180,240),(150,140),(245,180)],[(530,240),(560,140),(465,180)]]:
    fill_poly(pts,BROWN_D)
circle(355,360,238,BROWN)
# side ruffles
for cx,cy in [(128,360),(582,360)]:
    ellipse(cx,cy,30,74,BROWN_D)
ellipse(355,382,190,178,FACE)
ellipse(278,350,102,112,FACE)
ellipse(432,350,102,112,FACE)
# forehead ruffle spikes
for pts in [[(300,205),(330,150),(355,205)],[(355,200),(390,145),(410,205)],
            [(250,225),(265,168),(305,212)]]:
    fill_poly(pts,BROWN)
# wide awake eye (viewer left), staring at the mug
circle(278,352,62,WHITE)
circle(296,366,30,INK)
circle(306,354,11,WHITE)
ring(278,352,62,8,BROWN_D)
# sleepy half-shut eye (viewer right): heavy lid, pupil peeking under it
circle(432,352,62,WHITE)
circle(446,382,24,INK)
circle(454,374,8,WHITE)
ellipse(432,322,66,52,BROWN)          # drooping lid
thick_line(bez((372,352),(405,382),(460,382),(492,350)),11,BROWN_D)
for x in (392,432,472):               # lashes
    thick_line([(x,368),(x-4,388)],7,BROWN_D)
ring(432,352,62,8,BROWN_D)
# brows: one up, one drooping
thick_line(bez((222,272),(255,248),(305,248),(334,270)),13,BROWN_D)
thick_line(bez((378,292),(415,306),(455,306),(488,290)),13,BROWN_D)
# beak + cheeks
fill_poly([(322,428),(388,428),(355,478)],ORANGE)
thick_line([(322,428),(388,428)],8,C('C95F16'))
ellipse(205,448,42,26,PINK)
ellipse(505,448,42,26,PINK)
# Zzz drifting up
draw_glyph('Z',(128,158),40,TEAL_D,8,rot=-10)
draw_glyph('Z',(92,104),56,TEAL_D,11,rot=-10)
draw_glyph('Z',(44,34),76,TEAL_D,15,rot=-10)

# ---- wing reaching to the pitcher ----
shape([((505,640),(600,560),(660,500),(700,470)),
       ((700,470),(730,500),(700,545),(640,600)),
       ((640,600),(585,660),(540,690),(505,640))],BROWN)
for i in range(3):
    thick_line(bez((560+i*36,650-i*30),(610+i*30,590-i*28),(650+i*22,545-i*22),(685,505-i*14)),7,BROWN_D)

# ---- tilted steel pitcher (local jug profile rotated 40 deg) ----
def rot_pts(pts, cx, cy, deg):
    cr, sr = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return [(cx + x * cr - y * sr, cy + x * sr + y * cr) for x, y in pts]

PCX, PCY, PROT = 700, 385, 40
# handle first (behind body)
thick_line(rot_pts(bez((-72, -55), (-140, -30), (-140, 55), (-66, 78)), PCX, PCY, PROT), 19, STEEL_D)
# jug body: wide base, narrow neck
jug = [(-78, 95), (-88, 10), (-70, -70), (-38, -98), (42, -98),
       (74, -72), (88, 8), (76, 95)]
fill_poly(rot_pts(jug, PCX, PCY, PROT), STEEL)
fill_poly(rot_pts([(-78, 95), (-88, 10), (-70, -70), (-38, -98),
                   (-6, -98), (-16, 95)], PCX, PCY, PROT), STEEL_D)
# spout beak on the pouring side
fill_poly(rot_pts([(42, -98), (128, -62), (74, -40)], PCX, PCY, PROT), STEEL)
# milk surface at the mouth
mx, my = rot_pts([(2, -96)], PCX, PCY, PROT)[0]
ellipse(mx, my, 46, 17, WHITE, rot=PROT)
# wing tip gripping the handle
for cx, cy in [(600, 430), (612, 468)]:
    ellipse(cx, cy, 36, 18, BROWN, rot=30)

# ---- milk stream from the spout tip into the mug ----
sx, sy = rot_pts([(124, -58)], PCX, PCY, PROT)[0]
stream = bez((sx, sy), (sx + 26, sy + 130), (800, 600), (792, 672), n=30)
for i in range(len(stream) - 1):
    w = 16 - 8 * i / len(stream)
    thick_line([stream[i], stream[i + 1]], w, WHITE)
for cx, cy, r in [(858, 520, 9), (848, 600, 7), (752, 632, 6)]:
    circle(cx, cy, r, WHITE)

# ---- giant red mug, foreground ----
ring(948, 800, 74, 34, RED_D, a0=-78, a1=78)   # handle inside frame
shape([((540, 678), (690, 638), (840, 638), (958, 678)),
       ((958, 678), (952, 850), (928, 955), (878, 982)),
       ((878, 982), (780, 1002), (705, 1002), (622, 982)),
       ((622, 982), (568, 955), (543, 850), (540, 678))], RED)
ellipse(749, 680, 210, 66, RED_D)
ellipse(749, 680, 192, 56, COFFEE)
# THE crooked heart: clearly a heart, one lobe huge, one tiny, tilted
heart(752, 688, 122, WHITE, rot=13, left=0.68, right=1.18, ysquash=0.55)
for cx, cy, r in [(612, 668, 10), (640, 698, 7), (888, 656, 8)]:
    circle(cx, cy, r, WHITE)
thick_line(bez((598, 740), (588, 830), (603, 920), (638, 955)), 20, C('E8736F'))
# proud sparkles around the finished (crooked) heart
for sx, sy, sr in [(592, 596, 17), (918, 588, 14), (660, 548, 11)]:
    star(sx, sy, sr, AMBER)

save()
