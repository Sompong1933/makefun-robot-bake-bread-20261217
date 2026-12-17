#!/usr/bin/env python3
"""Proud Little Baker — a tiny flour-dusted robot and its lopsided loaf.

Pure standard library: the scene is rasterised by hand (scanline shapes,
2x supersampling) and written as a square 1024x1024 PNG to /output.
One clear comic idea: the loaf is bigger than the robot, sagging to one
side, and the robot could not be prouder.
"""
import math, os, struct, sys, zlib

S = 2
W = H = 1024 * S

def C(h):
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

class Canvas:
    def __init__(self):
        self.px = bytearray(W * H * 3)
    def span(self, y, x0, x1, col, a=1.0):
        if y < 0 or y >= H:
            return
        x0 = max(0, int(round(x0))); x1 = min(W - 1, int(round(x1)))
        if x1 < x0:
            return
        row = y * W * 3
        if a >= 1.0:
            self.px[row+x0*3:row+(x1+1)*3] = bytes(col) * (x1 - x0 + 1)
        else:
            ia = 1.0 - a
            for x in range(x0, x1 + 1):
                i = row + x * 3
                self.px[i] = int(self.px[i]*ia + col[0]*a)
                self.px[i+1] = int(self.px[i+1]*ia + col[1]*a)
                self.px[i+2] = int(self.px[i+2]*ia + col[2]*a)
    def rect(self, x, y, w, h, col, a=1.0):
        for yy in range(int(y*S), int((y+h)*S)):
            self.span(yy, x*S, (x+w)*S - 1, col, a)
    def vgrad(self, x, y, w, h, top, bot):
        for i in range(int(h*S)):
            t = i / max(1, h*S - 1)
            col = tuple(int(top[k] + (bot[k]-top[k])*t) for k in range(3))
            self.span(int(y*S)+i, x*S, (x+w)*S - 1, col)
    def ellipse(self, cx, cy, rx, ry, col, a=1.0):
        for yy in range(int((cy-ry)*S), int((cy+ry)*S)+1):
            t = (yy/S - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t*t)
            self.span(yy, (cx-dx)*S, (cx+dx)*S, col, a)
    def rrect(self, x, y, w, h, r, col, a=1.0):
        r = min(r, w/2, h/2)
        for yy in range(int(y*S), int((y+h)*S)):
            py = yy / S
            if py < y + r:
                dy = (y + r) - py; inset = r - math.sqrt(max(0.0, r*r - dy*dy))
            elif py > y + h - r:
                dy = py - (y + h - r); inset = r - math.sqrt(max(0.0, r*r - dy*dy))
            else:
                inset = 0
            self.span(yy, (x+inset)*S, (x+w-inset)*S, col, a)
    def poly(self, pts, col, a=1.0):
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys)*S), int(max(ys)*S)+1):
            py = yy / S; xs = []
            for i in range(len(pts)):
                x1, y1 = pts[i]; x2, y2 = pts[(i+1) % len(pts)]
                if (y1 <= py < y2) or (y2 <= py < y1):
                    xs.append(x1 + (py - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs)-1, 2):
                self.span(yy, xs[i]*S, xs[i+1]*S, col, a)
    def line(self, x1, y1, x2, y2, w, col, a=1.0):
        n = max(2, int(math.hypot(x2-x1, y2-y1) * 2))
        for i in range(n + 1):
            t = i / n
            self.ellipse(x1+(x2-x1)*t, y1+(y2-y1)*t, w/2, w/2, col, a)
    def curve(self, pts, w, col, a=1.0):
        for i in range(len(pts)-1):
            self.line(pts[i][0], pts[i][1], pts[i+1][0], pts[i+1][1], w, col, a)

def heart(cv, cx, cy, s, col, a=1.0):
    cv.ellipse(cx-s*0.45, cy-s*0.25, s*0.5, s*0.5, col, a)
    cv.ellipse(cx+s*0.45, cy-s*0.25, s*0.5, s*0.5, col, a)
    cv.poly([(cx-s*0.92, cy-s*0.05), (cx+s*0.92, cy-s*0.05), (cx, cy+s)], col, a)

def draw():
    cv = Canvas()
    # warm kitchen wall + tiles
    cv.vgrad(0, 0, 1024, 1024, C("f7e3c3"), C("eecfa3"))
    for gx in range(0, 1025, 128):
        cv.rect(gx, 0, 3, 790, C("e3c294"), 0.55)
    for gy in range(0, 791, 128):
        cv.rect(0, gy, 1024, 3, C("e3c294"), 0.55)
    # window with morning sun (left)
    cv.rrect(56, 70, 250, 300, 26, C("8a5a3b"))
    cv.rrect(74, 88, 214, 264, 18, C("bfe6f2"))
    cv.ellipse(150, 160, 44, 44, C("ffd94d"))
    cv.ellipse(150, 160, 62, 62, C("ffe98a"), 0.45)
    cv.ellipse(232, 300, 66, 26, C("ffffff"), 0.9)
    cv.ellipse(120, 322, 54, 22, C("ffffff"), 0.85)
    cv.rect(172, 88, 10, 264, C("8a5a3b")); cv.rect(74, 212, 214, 10, C("8a5a3b"))
    # shelf with jars (right)
    cv.rrect(712, 250, 262, 20, 8, C("8a5a3b"))
    for jx, jc, jh in [(736, "e2725b", 86), (812, "5da9a7", 108), (892, "e9b44c", 76)]:
        cv.rrect(jx, 250-jh, 56, jh, 12, C(jc))
        cv.rrect(jx+6, 250-jh-16, 44, 18, 7, C("6b4226"))
        cv.ellipse(jx+28, 250-jh/2, 15, 15, C("fff3d6"), 0.85)
    cv.rrect(712, 430, 262, 20, 8, C("8a5a3b"))
    for bx, bc in [(740, "c94f4f"), (800, "4f7dc9"), (860, "59a96a")]:
        cv.rrect(bx, 356, 44, 74, 6, C(bc)); cv.rect(bx+8, 356, 6, 74, C("ffffff"), 0.5)
    cv.ellipse(938, 398, 30, 32, C("f2f2f2")); cv.ellipse(938, 382, 20, 12, C("e2725b"))
    # hanging lamp
    cv.line(512, 0, 512, 66, 7, C("5b4636"))
    cv.poly([(452, 128), (572, 128), (536, 62), (488, 62)], C("e2725b"))
    cv.ellipse(512, 140, 86, 30, C("ffe9a8"), 0.5)
    # counter
    cv.vgrad(0, 792, 1024, 232, C("a9744f"), C("7d5233"))
    cv.rect(0, 792, 1024, 16, C("c98d5f"))
    for gy in (858, 926, 986):
        cv.rect(0, gy, 1024, 4, C("6b4226"), 0.5)
    cv.ellipse(512, 838, 300, 40, C("5b3a22"), 0.35)  # soft shadow

    # ---- the lopsided loaf, held high ----
    # steam hearts
    heart(cv, 420, 196, 26, C("e2725b"), 0.75)
    heart(cv, 612, 168, 20, C("e2725b"), 0.6)
    heart(cv, 520, 138, 16, C("e9b44c"), 0.7)
    # tray
    cv.ellipse(512, 452, 262, 34, C("9aa5b1"))
    cv.ellipse(512, 444, 262, 34, C("c7d0d9"))
    # loaf body: big, sagging right
    cv.ellipse(500, 382, 238, 96, C("b06a2c"))
    cv.ellipse(492, 368, 232, 92, C("d18a3d"))
    cv.ellipse(648, 414, 118, 82, C("c97e35"))          # droopy bulge, sagging off the tray
    cv.ellipse(700, 452, 62, 44, C("c97e35"))           # the sag itself
    cv.ellipse(368, 344, 108, 66, C("e0a04e"))          # proud high side
    cv.ellipse(470, 322, 150, 52, C("eab25e"), 0.9)     # crust highlight
    cv.ellipse(660, 430, 70, 40, C("b06a2c"), 0.55)     # sag shadow
    # scoring slashes
    for sx, sy in [(360, 330), (470, 308), (580, 330), (672, 380)]:
        cv.curve([(sx-44, sy+14), (sx-14, sy-12), (sx+30, sy-16), (sx+52, sy+2)], 15, C("f7e0b0"))
        cv.curve([(sx-44, sy+20), (sx-14, sy-6), (sx+30, sy-10)], 6, C("a55f26"), 0.6)
    # flour dust on loaf + falling crumb
    for fx, fy, fr in [(300, 380, 20), (430, 288, 15), (610, 300, 17), (720, 420, 14)]:
        cv.ellipse(fx, fy, fr, fr*0.55, C("ffffff"), 0.75)
    cv.ellipse(756, 520, 13, 11, C("d18a3d")); cv.ellipse(782, 576, 9, 8, C("c97e35"))

    # ---- tiny robot ----
    # arms up to tray
    cv.line(414, 640, 356, 500, 44, C("5da9a7"))
    cv.line(610, 640, 668, 500, 44, C("5da9a7"))
    cv.ellipse(352, 492, 34, 30, C("f4f7f7")); cv.ellipse(672, 492, 34, 30, C("f4f7f7"))
    # legs / feet
    cv.rrect(452, 792, 44, 44, 16, C("4a7d7c")); cv.rrect(528, 792, 44, 44, 16, C("4a7d7c"))
    cv.ellipse(468, 842, 46, 18, C("37474f")); cv.ellipse(556, 842, 46, 18, C("37474f"))
    # body
    cv.rrect(408, 620, 208, 190, 58, C("5da9a7"))
    cv.rrect(408, 620, 208, 190, 58, C("000000"), 0.0)
    cv.ellipse(512, 640, 96, 34, C("7fc4c1"), 0.8)
    # apron
    cv.poly([(448, 648), (576, 648), (596, 800), (428, 800)], C("fff6e8"))
    cv.poly([(448, 648), (576, 648), (582, 700), (442, 700)], C("f3e3c8"))
    heart(cv, 512, 724, 24, C("e2725b"))
    cv.rrect(472, 756, 80, 36, 10, C("f3e3c8"))
    # a spoon peeking out of the apron pocket, still dusted
    cv.line(528, 762, 548, 716, 9, C("9aa5b1"))
    cv.ellipse(552, 708, 13, 17, C("c7d0d9")); cv.ellipse(552, 704, 8, 10, C("ffffff"), 0.85)
    cv.line(448, 648, 470, 612, 10, C("fff6e8")); cv.line(576, 648, 554, 612, 10, C("fff6e8"))
    # head
    cv.ellipse(512, 548, 128, 108, C("37474f"))
    cv.rrect(392, 452, 240, 196, 84, C("f4f7f7"))
    cv.rrect(392, 452, 240, 196, 84, C("dfe9ea"), 0.35)
    cv.ellipse(512, 482, 104, 36, C("ffffff"), 0.9)
    # ear caps
    cv.ellipse(390, 552, 26, 40, C("e2725b")); cv.ellipse(634, 552, 26, 40, C("e2725b"))
    cv.ellipse(390, 552, 12, 22, C("f2a18f")); cv.ellipse(634, 552, 12, 22, C("f2a18f"))
    # face screen
    cv.rrect(424, 496, 176, 118, 52, C("263238"))
    # eyes looking up at the loaf, sparkly
    for ex in (476, 548):
        cv.ellipse(ex, 540, 25, 31, C("ffffff"))
        cv.ellipse(ex+3, 528, 15, 19, C("263238"))
        cv.ellipse(ex+8, 520, 6, 8, C("ffffff"))
    # raised happy brows
    cv.curve([(448, 502), (476, 490), (504, 500)], 8, C("ffd94d"))
    cv.curve([(520, 500), (548, 490), (576, 502)], 8, C("ffd94d"))
    # open proud smile
    cv.ellipse(512, 584, 30, 22, C("ffffff"))
    cv.ellipse(512, 578, 30, 18, C("263238"))
    cv.ellipse(512, 592, 18, 10, C("e2725b"))
    # rosy cheeks
    cv.ellipse(438, 586, 20, 13, C("f6a58f"), 0.9); cv.ellipse(586, 586, 20, 13, C("f6a58f"), 0.9)
    # tilted chef hat + antenna ball peeking
    cv.line(512, 452, 512, 424, 9, C("9aa5b1")); cv.ellipse(512, 416, 14, 14, C("ffd94d"))
    cv.ellipse(556, 436, 62, 40, C("ffffff"))
    cv.ellipse(516, 420, 48, 38, C("ffffff")); cv.ellipse(596, 424, 44, 34, C("f7f7f7"))
    cv.rrect(500, 442, 116, 30, 13, C("eef2f2"))
    cv.ellipse(540, 428, 30, 16, C("ffffff"))
    # flour dust all over robot
    for fx, fy, fr in [(420, 480, 22), (606, 500, 18), (452, 630, 16), (584, 660, 20),
                       (512, 468, 15), (398, 590, 14), (630, 600, 13)]:
        cv.ellipse(fx, fy, fr, fr*0.6, C("ffffff"), 0.85)
    for fx, fy in [(436, 520), (596, 560), (470, 690), (560, 770), (500, 620)]:
        cv.ellipse(fx, fy, 7, 5, C("ffffff"), 0.9)

    # counter props: flour sack, bowl of eggs, rolling pin
    cv.poly([(118, 812), (196, 812), (208, 916), (106, 916)], C("e8dcc4"))
    cv.rrect(118, 788, 78, 34, 12, C("d9c9a8"))
    cv.ellipse(157, 862, 30, 24, C("ffffff"), 0.9)
    heart(cv, 157, 860, 13, C("c98d5f"))
    cv.ellipse(856, 884, 86, 30, C("5da9a7")); cv.ellipse(856, 872, 86, 26, C("7fc4c1"))
    for ex, ey in [(818, 852), (856, 842), (894, 852)]:
        cv.ellipse(ex, ey, 24, 29, C("fff3d6")); cv.ellipse(ex-7, ey-10, 8, 10, C("ffffff"))
    cv.line(238, 930, 392, 906, 34, C("d9a05b"))
    cv.line(214, 934, 244, 930, 16, C("8a5a3b")); cv.line(386, 907, 416, 902, 16, C("8a5a3b"))
    # scattered flour + sparkles
    for fx, fy, fr in [(300, 856, 34), (700, 862, 28), (512, 902, 40), (180, 958, 26)]:
        cv.ellipse(fx, fy, fr, fr*0.32, C("ffffff"), 0.8)
    for sx, sy in [(330, 250), (716, 210), (262, 560), (762, 600)]:
        cv.line(sx-16, sy, sx+16, sy, 7, C("ffd94d")); cv.line(sx, sy-16, sx, sy+16, 7, C("ffd94d"))
        cv.ellipse(sx, sy, 6, 6, C("fff3b0"))
    return cv

def downsample(cv):
    w = h = 1024
    out = bytearray(w * h * 3)
    src = cv.px
    for y in range(h):
        r0 = (2*y) * W * 3; r1 = (2*y+1) * W * 3; orow = y * w * 3
        for x in range(w):
            i0 = r0 + 6*x; i1 = r1 + 6*x; o = orow + 3*x
            out[o] = (src[i0]+src[i0+3]+src[i1]+src[i1+3]) >> 2
            out[o+1] = (src[i0+1]+src[i0+4]+src[i1+1]+src[i1+4]) >> 2
            out[o+2] = (src[i0+2]+src[i0+5]+src[i1+2]+src[i1+5]) >> 2
    return w, h, out

def write_png(path, w, h, rgb):
    raw = bytearray(); stride = w * 3
    for y in range(h):
        raw.append(0); raw += rgb[y*stride:(y+1)*stride]
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)

def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    w, h, rgb = downsample(draw())
    assert (w, h) == (1024, 1024)
    n = write_png(os.path.join(out_dir, "entry.png"), w, h, rgb)
    print(f"wrote {os.path.join(out_dir, 'entry.png')} {w}x{h} {n} bytes")
    return 0

if __name__ == "__main__":
    sys.exit(main())
