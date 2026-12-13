#!/usr/bin/env python3
"""The Fridge at 3 A.M. -- one PNG, drawn entirely in code with Pillow.

Story in one frame: at 3 a.m. the leftovers hold a secret escape-planning
meeting around a plate-table inside the fridge. Milk chairs the meeting and
points at a hand-drawn map to the door, a pickle is already climbing the
spaghetti rope, and everyone else has packed a tiny bag. No network, no
external assets; the picture is supersampled 2x and downscaled to 1024x1024.

Output contract: writes entry.png into $MAKEFUN_OUTPUT_DIR (default /output),
at most 1024x1024 and well under 1 MiB. If Pillow is unavailable in the
grading sandbox, falls back to copying the entry.png shipped in this repo
(rendered by this same code), so the entry still lands.
"""

import math
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
OUT_PATH = os.path.join(OUT_DIR, "entry.png")

S = 2  # supersampling factor; all coordinates below are in 1024-space
INK = (24, 34, 56)          # deep navy outline, readable at thumbnail size
WALL = (196, 228, 238)      # cold fridge interior
WALL_D = (150, 198, 216)
CREAM = (255, 248, 230)
RED = (226, 62, 62)
ORANGE = (245, 140, 40)
YELLOW = (252, 200, 60)
GREEN = (74, 160, 74)
PINK = (248, 150, 178)


def _font(size, bold=True):
    from PIL import ImageFont

    names = (
        ["DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf", "NotoSans-Bold.ttf"]
        if bold
        else ["DejaVuSans.ttf", "LiberationSans-Regular.ttf", "NotoSans-Regular.ttf"]
    )
    roots = [
        "/usr/share/fonts/truetype/dejavu/",
        "/usr/share/fonts/truetype/liberation/",
        "/usr/share/fonts/truetype/noto/",
        "/usr/share/fonts/",
    ]
    for root in roots:
        for name in names:
            path = root + name
            if os.path.exists(path):
                return ImageFont.truetype(path, size * S)
    return ImageFont.load_default()


class Canvas:
    """Thin wrapper: every call takes 1024-space coordinates."""

    def __init__(self, img):
        from PIL import ImageDraw

        self.img = img
        self.d = ImageDraw.Draw(img, "RGBA")

    @staticmethod
    def _box(b):
        return [v * S for v in b]

    @staticmethod
    def _pts(p):
        return [(x * S, y * S) for x, y in p]

    def rr(self, box, r, fill, outline=INK, w=5):
        self.d.rounded_rectangle(self._box(box), r * S, fill=fill,
                                 outline=outline, width=w * S if outline else 1)

    def rect(self, box, fill, outline=None, w=4):
        self.d.rectangle(self._box(box), fill=fill, outline=outline,
                         width=w * S if outline else 1)

    def ell(self, box, fill, outline=INK, w=5):
        self.d.ellipse(self._box(box), fill=fill, outline=outline,
                       width=w * S if outline else 1)

    def poly(self, pts, fill, outline=INK, w=5):
        self.d.polygon(self._pts(pts), fill=fill)
        if outline:
            self.d.line(self._pts(pts + [pts[0]]), fill=outline, width=w * S,
                        joint="curve")

    def line(self, pts, fill=INK, w=6):
        self.d.line(self._pts(pts), fill=fill, width=w * S, joint="curve")
        for x, y in (pts[0], pts[-1]):  # round caps
            r = w / 2
            self.d.ellipse(self._box([x - r, y - r, x + r, y + r]), fill=fill)

    def arc(self, box, a0, a1, fill=INK, w=5):
        self.d.arc(self._box(box), a0, a1, fill=fill, width=w * S)

    def text(self, xy, s, size=28, fill=INK, anchor="mm", bold=True):
        self.d.text((xy[0] * S, xy[1] * S), s, font=_font(size, bold),
                    fill=fill, anchor=anchor)

    def shadow(self, cx, cy, rx, ry=16):
        self.ell([cx - rx, cy - ry, cx + rx, cy + ry], (70, 110, 130, 90),
                 outline=None)

    def eyes(self, cx, cy, gap=26, r=15, look=(0, 0), worried=False):
        for sgn in (-1, 1):
            x = cx + sgn * gap
            self.ell([x - r, cy - r, x + r, cy + r], (255, 255, 255), w=4)
            px, py = x + look[0], cy + look[1]
            self.ell([px - 6, py - 6, px + 6, py + 6], INK, outline=None)
            self.ell([px - 2, py - 4, px + 2, py], (255, 255, 255), outline=None)
            if worried:  # slanted brows
                self.line([(x - r, cy - r - 12 + (8 if sgn < 0 else 0)),
                           (x + r, cy - r - 12 + (0 if sgn < 0 else 8))], w=6)

    def mouth_o(self, cx, cy, r=10):
        self.ell([cx - r, cy - r, cx + r, cy + r], (120, 40, 40), w=4)

    def grin(self, cx, cy, w=44, h=26):
        self.arc([cx - w / 2, cy - h / 2, cx + w / 2, cy + h], 15, 165, w=6)

    def arm(self, x0, y0, x1, y1, color=INK, w=11):
        self.line([(x0, y0), (x1, y1)], fill=color, w=w)
        self.ell([x1 - 12, y1 - 12, x1 + 12, y1 + 12], color, w=4)

    def label(self, cx, cy, w, h, lines, fill=CREAM, size=24, rot=0):
        """A little paper label with centred lines of text."""
        self.rr([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], 8, fill, w=4)
        n = len(lines)
        for i, (txt, col) in enumerate(lines):
            fs = size
            while fs > 10 and self.d.textlength(txt, font=_font(fs)) > (w - 12) * S:
                fs -= 1
            self.text((cx, cy + (i - (n - 1) / 2) * (size + 6)), txt,
                      size=fs, fill=col)


# ---------------------------------------------------------------- scene parts

def kitchen(c):
    """Dark night kitchen around the fridge."""
    c.rect([0, 0, 1024, 1024], (16, 22, 44), outline=None)
    for x in range(0, 1024, 128):  # faint wall tiles
        c.line([(x, 0), (x, 900)], fill=(28, 38, 68), w=3)
    for y in range(0, 900, 128):
        c.line([(0, y), (1024, y)], fill=(28, 38, 68), w=3)
    c.rect([0, 900, 1024, 1024], (24, 30, 58), outline=None)  # floor
    for x in range(-200, 1200, 170):
        c.line([(x, 1024), (x + 90, 900)], fill=(38, 48, 84), w=4)
    # moonlit window sliver, top-left corner
    c.rr([6, 6, 86, 150], 10, (30, 48, 92), w=5)
    c.ell([38, 30, 74, 66], (240, 244, 210), outline=None)
    c.ell([28, 24, 62, 58], (30, 48, 92), outline=None)
    for sx, sy in ((22, 96), (58, 118), (30, 132)):
        c.ell([sx - 3, sy - 3, sx + 3, sy + 3], (220, 228, 255), outline=None)


def fridge_shell(c):
    """Open fridge body (left) and its door swung open (right)."""
    # warm light spilling from the door crack onto the floor
    c.poly([(838, 120), (1000, 1024), (700, 1024), (820, 300)],
           (255, 214, 130, 46), outline=None)
    # body
    c.rr([58, 30, 852, 982], 34, (120, 150, 170), w=7)
    c.rr([88, 62, 822, 950], 24, WALL, w=6)
    # interior back-wall shading + vents
    c.rect([88, 62, 150, 950], (170, 210, 226), outline=None)
    for i in range(5):
        y = 120 + i * 22
        c.line([(700, y), (790, y)], fill=WALL_D, w=7)
    # door, swung toward the viewer on the right
    c.poly([(852, 44), (992, 104), (992, 922), (852, 968)], (140, 172, 192), w=7)
    c.poly([(868, 84), (972, 132), (972, 892), (868, 930)], (214, 238, 246), w=5)
    # door shelves with condiments
    door_bottles = [
        (150, RED, "HOT"), (330, ORANGE, "BBQ"), (510, YELLOW, "MUSTARD"),
    ]
    for top, col, name in door_bottles:
        c.line([(880, top + 118), (962, top + 100)], fill=(120, 160, 180), w=10)
        bx = 906
        # a small jar beside each bottle (drawn first, behind the label)
        c.rr([bx - 36, top + 58, bx - 8, top + 112], 8, (250, 240, 200), w=4)
        c.rect([bx - 36, top + 46, bx - 8, top + 60], (90, 140, 90), outline=None)
        c.rr([bx, top + 34, bx + 48, top + 112], 12, col, w=5)
        c.rect([bx + 12, top + 12, bx + 32, top + 36], INK, outline=None)
        c.text((bx + 25, top + 74), name, size=10 if len(name) > 4 else 17,
               fill=(255, 255, 255))
    # shopping note stuck to the door, below the condiments
    c.poly([(888, 656), (962, 646), (960, 728), (886, 736)], (255, 236, 130), w=4)
    c.text((924, 680), "BUY", size=20)
    c.text((924, 708), "MILK!", size=20, fill=RED)
    # eggs in the door rack
    c.line([(880, 846), (962, 830)], fill=(120, 160, 180), w=10)
    for i in range(3):
        ex = 896 + i * 30
        c.ell([ex, 792 - i * 4, ex + 26, 836 - i * 4], (255, 244, 220), w=4)


def bulb_and_clock(c):
    # glowing bulb, top centre of the interior
    for r, a in ((150, 36), (105, 52), (66, 74)):
        c.ell([455 - r, 108 - r, 455 + r, 108 + r], (255, 240, 180, a),
              outline=None)
    c.rect([438, 62, 472, 92], (90, 100, 120), outline=INK, w=4)
    c.ell([428, 88, 482, 142], (255, 246, 190), w=5)
    c.line([(444, 128), (455, 104), (466, 128)], fill=ORANGE, w=5)
    # wall clock inside, top-left: exactly 3:00
    cx, cy, r = 188, 138, 50
    c.ell([cx - r, cy - r, cx + r, cy + r], CREAM, w=7)
    for ang in range(0, 360, 30):
        a = math.radians(ang)
        c.line([(cx + 46 * math.sin(a), cy - 46 * math.cos(a)),
                (cx + 54 * math.sin(a), cy - 54 * math.cos(a))], w=5)
    c.line([(cx, cy), (cx + 34, cy)], w=9)          # hour hand -> 3
    c.line([(cx, cy), (cx, cy - 46)], w=7)          # minute hand -> 12
    c.ell([cx - 8, cy - 8, cx + 8, cy + 8], RED, w=4)
    c.text((cx, cy + 24), "3 AM", size=20, fill=RED)
    # thermometer, top-right
    tx = 750
    c.rr([tx - 16, 118, tx + 16, 252], 16, CREAM, w=5)
    c.rect([tx - 6, 168, tx + 6, 232], (90, 170, 230), outline=None)
    c.ell([tx - 13, 224, tx + 13, 250], (90, 170, 230), w=4)
    c.text((tx + 4, 278), "4°C", size=23)


def top_shelf(c):
    """Sleeping / labelled groceries on the top shelf (y=292)."""
    items = [
        # x, w, h, body colour, label lines
        (124, 80, 96, (214, 70, 90), [("JAM", INK), ("9 DEC", RED)]),
        (220, 84, 96, (96, 160, 84), [("PICKLES", INK), ("2024!", RED)]),
        (548, 86, 96, (250, 214, 120), [("SOUP", INK), ("3 DAYS", RED)]),
        (650, 86, 96, (240, 240, 248), [("YOGURT", INK), ("EXP!", RED)]),
    ]
    for x, w, h, col, lines in items:
        c.rr([x, 292 - h, x + w, 292], 14, col, w=5)
        c.rect([x + 6, 292 - h - 16, x + w - 6, 292 - h + 4], (70, 84, 104),
               outline=INK, w=4)
        c.label(x + w / 2, 292 - h / 2 + 8, w - 14, 62, lines, size=19)
        # closed sleeping eyes on the jar lids' owners
        c.arc([x + w / 2 - 26, 292 - h + 6, x + w / 2 - 6, 292 - h + 22],
              15, 165, w=4)
        c.arc([x + w / 2 + 6, 292 - h + 6, x + w / 2 + 26, 292 - h + 22],
              15, 165, w=4)
    # butter dish + egg carton in the middle of the shelf
    c.rr([330, 238, 448, 292], 10, (226, 238, 246), w=5)
    c.rr([352, 212, 426, 248], 8, (252, 224, 110), w=5)
    c.text((389, 270), "BUTTER", size=20)
    for i in range(4):
        ex = 462 + i * 22
        c.ell([ex, 238, ex + 20, 268], (255, 244, 220), w=3)
    c.rr([454, 264, 552, 292], 6, (196, 164, 120), w=4)
    # shelf board + glass edge highlight
    c.rect([96, 292, 814, 310], (150, 198, 216), outline=INK, w=5)
    c.line([(110, 298), (800, 298)], fill=(230, 248, 252), w=4)
    # sticky notes stuck to the shelf front / wall
    c.poly([(118, 322), (196, 314), (202, 388), (124, 396)], (255, 236, 130), w=4)
    c.text((160, 344), "DON'T", size=21)
    c.text((160, 370), "EAT!", size=21, fill=RED)
    c.poly([(606, 318), (694, 326), (688, 396), (600, 388)], (255, 196, 214), w=4)
    c.text((647, 346), "SAVE ME", size=17)
    c.text((647, 372), "FOR LUNCH", size=14)


def sign_and_bubble(c):
    # pinned operation sign under the shelf, centre
    c.poly([(282, 322), (590, 322), (582, 384), (290, 384)], CREAM, w=5)
    c.ell([424, 312, 448, 336], RED, w=4)  # pin
    c.text((436, 354), "OPERATION: DOOR", size=28, fill=RED)
    # Milk's speech bubble
    c.ell([92, 392, 330, 480], (255, 255, 255), w=5)
    c.poly([(252, 462), (306, 496), (224, 476)], (255, 255, 255), outline=None)
    c.line([(252, 462), (306, 496)], w=5)
    c.line([(224, 476), (306, 496)], w=5)
    c.text((180, 422), "SHHH…", size=28)
    c.text((180, 454), "TONIGHT!", size=24, fill=RED)


def table_and_map(c):
    cx, cy = 455, 688
    c.shadow(cx, 822, 258, 24)
    # upturned bowl pedestal + big plate table
    c.poly([(cx - 88, 812), (cx + 88, 812), (cx + 54, 736), (cx - 54, 736)],
           (120, 170, 205), w=6)
    c.ell([cx - 262, cy - 84, cx + 262, cy + 84], (250, 252, 254), w=7)
    c.ell([cx - 224, cy - 68, cx + 224, cy + 68], (222, 238, 246), w=4)
    # the escape map: a sheet of paper on the plate
    c.poly([(cx - 152, cy - 50), (cx + 132, cy - 62), (cx + 158, cy + 44),
            (cx - 126, cy + 56)], (255, 250, 226), w=5)
    # fridge outline drawn on the map + dashed route to a red X at the door
    mx, my = cx - 118, cy - 38
    c.rect([mx, my, mx + 92, my + 86], (255, 250, 226), outline=INK, w=4)
    c.text((mx + 46, my + 15), "FRIDGE", size=15)
    c.line([(mx + 8, my + 30), (mx + 84, my + 30)], fill=WALL_D, w=5)
    c.line([(mx + 92, my), (mx + 118, my + 14)], w=4)
    c.line([(mx + 118, my + 14), (mx + 118, my + 76)], w=4)
    route = [(mx + 24, my + 62), (mx + 58, my + 40), (mx + 96, my + 48),
             (mx + 150, my + 22), (cx + 118, cy - 34)]
    for (x0, y0), (x1, y1) in zip(route, route[1:]):
        steps = 5
        for i in range(steps):
            if i % 2 == 0:
                c.line([(x0 + (x1 - x0) * i / steps, y0 + (y1 - y0) * i / steps),
                        (x0 + (x1 - x0) * (i + 1) / steps,
                         y0 + (y1 - y0) * (i + 1) / steps)], fill=RED, w=6)
    xx, xy = cx + 132, cy - 40
    c.line([(xx - 16, xy - 16), (xx + 16, xy + 16)], fill=RED, w=9)
    c.line([(xx + 16, xy - 16), (xx - 16, xy + 16)], fill=RED, w=9)
    c.text((xx - 22, xy + 32), "DOOR", size=21, fill=RED)
    # "you are here" dot at the start of the route
    c.ell([mx + 16, my + 54, mx + 32, my + 70], (70, 120, 200), w=4)
    # supplies on the table: a pea trail marking the way
    for i, (px, py) in enumerate([(cx - 210, cy + 26), (cx - 188, cy + 46),
                                  (cx + 192, cy + 22), (cx + 214, cy + 42)]):
        c.ell([px - 11, py - 11, px + 11, py + 11], GREEN, w=4)


def milk(c):
    """Milk carton, chair of the meeting, behind-left of the table."""
    x, y, w, h = 262, 404, 132, 224
    c.shadow(x + w / 2, y + h + 8, 74)
    c.poly([(x, y + 44), (x + w / 2, y), (x + w, y + 44)], (90, 150, 220), w=6)
    c.rr([x, y + 40, x + w, y + h], 10, (245, 250, 255), w=6)
    c.rect([x, y + 40, x + w, y + 86], (90, 150, 220), outline=None)
    c.text((x + w / 2, y + 64), "MILK", size=34, fill=(255, 255, 255))
    c.eyes(x + w / 2, y + 118, gap=28, r=16, look=(6, 3))
    c.mouth_o(x + w / 2, y + 152, 11)
    c.ell([x + 14, y + 136, x + 40, y + 154], (250, 190, 200, 160), outline=None)
    c.ell([x + w - 40, y + 136, x + w - 14, y + 154], (250, 190, 200, 160),
          outline=None)
    # one arm points at the map, the other holds a flashlight toward the door
    c.arm(x + w - 6, y + 150, x + w + 72, y + 192)
    c.arm(x + 6, y + 130, x - 58, y + 92)
    c.poly([(x - 92, y + 66), (x - 52, y + 80), (x - 58, y + 108),
            (x - 96, y + 96)], YELLOW, w=5)
    c.poly([(x - 96, y + 70), (x - 150, y + 40), (x - 146, y + 118),
            (x - 96, y + 96)], (255, 240, 170, 110), outline=None)
    # little feet
    c.ell([x + 18, y + h - 6, x + 56, y + h + 14], INK, outline=None)
    c.ell([x + w - 56, y + h - 6, x + w - 18, y + h + 14], INK, outline=None)


def cheese(c):
    """Cheese wedge with a bandana, behind-right of the table."""
    cx, cy = 618, 512
    c.shadow(cx, cy + 108, 96)
    c.poly([(cx - 104, cy + 92), (cx + 108, cy + 92), (cx + 108, cy - 66)],
           (252, 196, 64), w=6)
    c.poly([(cx - 104, cy + 92), (cx + 108, cy + 92), (cx + 108, cy + 58),
            (cx - 60, cy + 58)], (238, 168, 40), outline=None)
    for hx, hy, hr in ((cx + 80, cy + 54, 15), (cx + 18, cy + 66, 13),
                       (cx + 82, cy - 18, 12), (cx - 30, cy + 78, 10)):
        c.ell([hx - hr, hy - hr, hx + hr, hy + hr], (226, 152, 32), w=4)
    # red bandana across the top corner
    c.poly([(cx + 108, cy - 66), (cx + 108, cy - 18), (cx + 44, cy - 34)],
           RED, w=5)
    c.ell([cx + 96, cy - 44, cx + 120, cy - 20], RED, w=4)
    c.eyes(cx + 34, cy + 6, gap=25, r=15, look=(-6, 4))
    c.grin(cx + 34, cy + 34, 46, 28)
    c.arm(cx - 40, cy + 70, cx - 104, cy + 84)    # reaching to the map
    c.arm(cx + 104, cy + 60, cx + 150, cy + 6)   # fist raised


def pickle_rope(c):
    """A pickle already climbing the spaghetti rope to the top shelf."""
    x = 792
    # spaghetti strands from the shelf down to the table edge
    for dx, col in ((-8, (246, 214, 140)), (0, (252, 226, 160)),
                    (8, (240, 202, 124))):
        pts = [(x + dx + 10 * math.sin(t / 46), 306 + t) for t in range(0, 300, 24)]
        c.line(pts, fill=col, w=7)
    # fork grappling hook hooked over the shelf edge
    c.line([(x - 4, 306), (x - 4, 262)], fill=(170, 182, 196), w=9)
    for dx in (-14, 0, 14):
        c.line([(x - 4 + dx, 262), (x - 4 + dx, 238)], fill=(170, 182, 196), w=7)
    # the pickle, gripping the rope
    px, py = x, 452
    c.rr([px - 34, py - 78, px + 34, py + 78], 34, (86, 168, 76), w=6)
    for bx, by in ((-16, -44), (14, -20), (-12, 22), (16, 48), (0, -62)):
        c.ell([px + bx - 6, py + by - 6, px + bx + 6, py + by + 6],
              (64, 138, 58), outline=None)
    c.eyes(px, py - 26, gap=17, r=13, look=(0, -5))
    c.grin(px, py + 2, 34, 22)
    c.arm(px - 30, py - 44, px - 58, py - 92, color=(64, 138, 58))
    c.arm(px + 30, py - 30, px + 54, py - 78, color=(64, 138, 58))
    c.line([(px - 14, py + 76), (px - 30, py + 112)], w=10)  # kicking legs
    c.line([(px + 14, py + 76), (px + 34, py + 106)], w=10)
    c.ell([px - 46, py + 104, px - 14, py + 122], INK, outline=None)
    c.ell([px + 20, py + 98, px + 52, py + 116], INK, outline=None)
    # tiny backpack, slung on the side away from the door crack
    c.rr([px - 64, py + 8, px - 28, py + 60], 12, ORANGE, w=5)


def cake(c):
    """Cake slice, front-left, suitcase packed, one bite already missing."""
    x, y = 112, 586
    c.shadow(x + 84, y + 168, 92)
    c.poly([(x, y + 150), (x + 168, y + 150), (x + 168, y + 34),
            (x + 44, y + 34)], (250, 232, 200), w=6)
    for i, col in enumerate(((255, 248, 230), (160, 96, 60), (255, 248, 230))):
        yy = y + 66 + i * 30
        c.poly([(x + 14 + i * 4, yy), (x + 168, yy), (x + 168, yy + 18),
                (x + 20 + i * 4, yy + 18)], col, outline=None)
    # frosting cap + cherry + a bite taken out of the corner
    c.rr([x + 36, y + 12, x + 176, y + 52], 18, PINK, w=6)
    c.ell([x + 84, y - 24, x + 128, y + 20], RED, w=5)
    c.arc([x + 104, y - 50, x + 142, y - 12], 200, 330, fill=GREEN, w=6)
    c.ell([x + 150, y + 96, x + 196, y + 142], WALL, outline=None)
    c.ell([x + 158, y + 118, x + 198, y + 158], WALL, outline=None)
    c.ell([x + 52, y + 62, x + 140, y + 132], (255, 248, 230), w=4)  # face panel
    c.eyes(x + 96, y + 90, gap=23, r=14, look=(6, 2), worried=True)
    c.mouth_o(x + 96, y + 120, 9)
    c.arm(x + 160, y + 110, x + 196, y + 140)
    # packed suitcase
    c.rr([x + 6, y + 166, x + 92, y + 222], 12, (150, 96, 58), w=6)
    c.line([(x + 30, y + 166), (x + 30, y + 222)], fill=INK, w=5)
    c.line([(x + 68, y + 166), (x + 68, y + 222)], fill=INK, w=5)
    c.arc([x + 30, y + 140, x + 68, y + 174], 180, 360, w=7)
    c.text((x + 49, y + 195), "GO", size=20, fill=CREAM)


def egg_and_carrot(c):
    """Nervous egg (front-right) and carrot lookout (front-centre)."""
    ex, ey = 714, 692
    c.shadow(ex, ey + 118, 70)
    c.ell([ex - 62, ey - 86, ex + 62, ey + 116], (255, 250, 240), w=6)
    c.ell([ex - 27, ey + 26, ex + 27, ey + 80], (252, 196, 64), w=4)  # yolk belly
    c.eyes(ex, ey - 34, gap=23, r=14, look=(-6, 2), worried=True)
    # wavy nervous mouth
    pts = [(ex - 20 + i * 10, ey + 2 + (6 if i % 2 else -6)) for i in range(5)]
    c.line(pts, w=6)
    for dx, dy in ((-66, -58), (62, -70), (72, -34)):  # sweat drops
        c.poly([(ex + dx, ey + dy - 14), (ex + dx - 9, ey + dy + 8),
                (ex + dx + 9, ey + dy + 8)], (110, 190, 240), w=4)
    c.arm(ex - 56, ey + 40, ex - 104, ey + 6)
    c.arm(ex + 56, ey + 40, ex + 98, ey + 78)
    # carrot, leaning in from the front with binoculars made of bottle caps
    cx, cy = 408, 798
    c.shadow(cx, cy + 96, 58)
    c.poly([(cx - 46, cy - 40), (cx + 46, cy - 40), (cx + 6, cy + 96)],
           ORANGE, w=6)
    for yy, ww in ((cy - 6, 34), (cy + 26, 26), (cy + 54, 17)):
        c.line([(cx - ww, yy), (cx + ww - 8, yy + 8)], fill=(206, 104, 26), w=6)
    for dx in (-30, 0, 30):  # leafy top
        c.poly([(cx + dx - 12, cy - 38), (cx + dx + 12, cy - 38),
                (cx + dx * 1.6, cy - 104)], GREEN, w=5)
    c.eyes(cx, cy - 14, gap=20, r=13, look=(5, -4))
    c.grin(cx, cy + 14, 36, 22)
    c.arm(cx - 40, cy + 22, cx - 92, cy - 16, color=(206, 104, 26))
    c.arm(cx + 38, cy + 22, cx + 88, cy + 52, color=(206, 104, 26))


def noodle_box(c):
    """Leftover noodle box, front-right-centre, chopsticks ready."""
    x, y, w, h = 548, 746, 148, 122
    c.shadow(x + w / 2, y + h + 8, 82)
    c.poly([(x, y), (x + w, y), (x + w - 18, y + h), (x + 18, y + h)],
           (250, 246, 238), w=6)
    c.rect([x + 8, y + 44, x + w - 8, y + 74], RED, outline=None)
    c.text((x + w / 2, y + 60), "NOODLES", size=24, fill=(255, 255, 255))
    c.text((x + w / 2, y + 100), "2 DAYS OLD", size=19, fill=RED)
    # noodle hair spilling over the top
    for i in range(7):
        nx = x + 14 + i * 20
        c.arc([nx - 16, y - 34, nx + 16, y + 12], 180, 360,
              fill=(246, 214, 140), w=9)
    c.eyes(x + w / 2, y + 22, gap=24, r=13, look=(-5, 3))
    # chopsticks held like drumsticks / escape poles
    c.line([(x + w - 6, y + 70), (x + w + 66, y - 26)], fill=(150, 96, 58), w=8)
    c.line([(x + w - 2, y + 86), (x + w + 78, y + 6)], fill=(150, 96, 58), w=8)
    c.arm(x + 6, y + 76, x - 44, y + 112)


def crisper_and_mist(c):
    """Crisper drawer along the bottom with veg, plus cold mist."""
    c.rr([104, 856, 806, 940], 18, (176, 216, 230, 190), w=6)
    # lettuce + tomatoes behind the drawer front
    for lx in (170, 262, 356):
        c.ell([lx - 52, 868, lx + 52, 934], (120, 196, 110), w=5)
        c.arc([lx - 34, 880, lx + 34, 928], 200, 340, fill=(86, 160, 80), w=6)
        c.arc([lx - 20, 884, lx + 20, 924], 200, 340, fill=(170, 224, 150), w=5)
    for tx in (486, 566, 646):
        c.ell([tx - 34, 870, tx + 34, 934], RED, w=5)
        c.poly([(tx - 14, 876), (tx + 14, 876), (tx, 858)], GREEN, w=4)
    c.rr([700, 868, 788, 934], 14, (250, 240, 200), w=5)
    c.text((744, 901), "TOFU", size=22)
    c.line([(330, 866), (580, 866)], fill=(120, 160, 180), w=10)  # drawer handle
    # cold mist drifting out at the bottom
    for mx, my, mr in ((220, 946, 90), (430, 958, 120), (650, 946, 100),
                       (820, 958, 80)):
        c.ell([mx - mr, my - 22, mx + mr, my + 22], (230, 246, 252, 90),
              outline=None)
    # pea footprints trailing toward the door crack
    for i in range(6):
        px, py = 600 + i * 38, 946 - (i % 2) * 12
        c.ell([px - 8, py - 8, px + 8, py + 8], GREEN, w=3)


def draw():
    from PIL import Image

    img = Image.new("RGB", (1024 * S, 1024 * S), (16, 22, 44))
    c = Canvas(img)
    kitchen(c)
    fridge_shell(c)
    bulb_and_clock(c)
    top_shelf(c)
    sign_and_bubble(c)
    pickle_rope(c)
    milk(c)
    cheese(c)
    table_and_map(c)
    crisper_and_mist(c)
    cake(c)
    egg_and_carrot(c)
    noodle_box(c)
    # warm crack of light where the door is ajar
    c.rect([816, 80, 826, 940], (255, 220, 150), outline=None)
    return img.resize((1024, 1024), Image.LANCZOS)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    try:
        img = draw()
    except ImportError:
        shipped = os.path.join(HERE, "entry.png")
        if not os.path.exists(shipped):
            raise
        shutil.copyfile(shipped, OUT_PATH)
        print(f"wrote {OUT_PATH} (shipped fallback, Pillow unavailable)")
        return
    img.save(OUT_PATH, "PNG", optimize=True)
    print(f"wrote {OUT_PATH} {img.size[0]}x{img.size[1]} "
          f"{os.path.getsize(OUT_PATH)} bytes")


if __name__ == "__main__":
    main()
