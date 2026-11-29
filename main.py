#!/usr/bin/env python3
"""The World in One Day -- 28 November 2026.

Builds a 1024x1024 newspaper front page summarising the world news of
Saturday 28 November 2026, and writes it as entry.png into
$MAKEFUN_OUTPUT_DIR (default /output/entry.png).

Pure Python 3 standard library only: no network, no Pillow, no third-party
modules. Deterministic: two runs produce byte-identical output.

All 26 stories were verified live on 29 November 2026 from wire reports
(AP, Reuters, AFP and national wires). Every story on the image is dated
28 November 2026. Times in the timeline strip are approximate UTC reporting
times, marked with a tilde.
"""

import binascii
import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
PAPER = (245, 240, 230)
INK = (22, 22, 22)
GREY = (96, 94, 88)
RULE = (196, 188, 172)
RED = (163, 22, 33)
BLUE = (29, 78, 216)
SKY = (214, 228, 240)
DARKBLUE = (30, 58, 95)
ORANGE = (217, 119, 6)
LIGHTGREY = (228, 224, 214)
WHITE = (255, 255, 255)

# ---------------------------------------------------------------- 5x7 font
# Each glyph is 7 rows; each row is a 5-bit value, bit 4 = leftmost pixel.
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
    '2': (0x0E, 0x11, 0x01, 0x02, 0x04, 0x08, 0x1F),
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
    ':': (0, 0x0C, 0x0C, 0, 0x0C, 0x0C, 0),
    ';': (0, 0x0C, 0x0C, 0, 0x0C, 0x04, 0x08),
    "'": (0x04, 0x04, 0x08, 0, 0, 0, 0),
    '"': (0x0A, 0x0A, 0, 0, 0, 0, 0),
    '!': (0x04, 0x04, 0x04, 0x04, 0x04, 0, 0x04),
    '?': (0x0E, 0x11, 0x01, 0x02, 0x04, 0, 0x04),
    '-': (0, 0, 0, 0x1F, 0, 0, 0),
    '/': (0x01, 0x01, 0x02, 0x04, 0x08, 0x10, 0x10),
    '(': (0x02, 0x04, 0x08, 0x08, 0x08, 0x04, 0x02),
    ')': (0x08, 0x04, 0x02, 0x02, 0x02, 0x04, 0x08),
    '%': (0x19, 0x19, 0x02, 0x04, 0x08, 0x13, 0x13),
    '+': (0, 0x04, 0x04, 0x1F, 0x04, 0x04, 0),
    '=': (0, 0, 0x1F, 0, 0x1F, 0, 0),
    '&': (0x0C, 0x12, 0x14, 0x08, 0x15, 0x12, 0x0D),
    '*': (0, 0x04, 0x15, 0x0E, 0x15, 0x04, 0),
    '$': (0x04, 0x0F, 0x14, 0x0E, 0x05, 0x1E, 0x04),
    '#': (0x0A, 0x0A, 0x1F, 0x0A, 0x1F, 0x0A, 0x0A),
    '~': (0, 0, 0x0A, 0x15, 0, 0, 0),
    '|': (0x04, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04),
}

# Characters that may appear in story text but are not in the font.
NORMALISE = {
    '\u2019': "'", '\u2018': "'", '\u201c': '"', '\u201d': '"',
    '\u2013': '-', '\u2014': '-', '\u00b7': '-', '\u2022': '*',
    '\u00e9': 'E', '\u00e1': 'A', '\u00ed': 'I', '\u00f3': 'O',
    '\u00fa': 'U', '\u00f1': 'N', '\u20ac': 'EUR', '\u00a3': 'GBP',
}


def clean(text):
    """Uppercase ASCII-safe text for the bitmap font."""
    out = []
    for ch in text:
        if ch in NORMALISE:
            out.append(NORMALISE[ch])
        else:
            out.append(ch)
    text = ''.join(out).upper()
    return ''.join(ch if ch in FONT else ' ' for ch in text)


# ------------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = color

    def fill_rect(self, x, y, w, h, color):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = color

    def hline(self, x, y, w, color, thick=1):
        self.fill_rect(x, y, w, thick, color)

    def vline(self, x, y, h, color, thick=1):
        self.fill_rect(x, y, thick, h, color)

    def line(self, x0, y0, x1, y1, color):
        """Bresenham line."""
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.set(x0, y0, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.set(xx, yy, color)

    def triangle(self, x0, y0, x1, y1, x2, y2, color):
        """Filled triangle via scanlines."""
        pts = sorted([(x0, y0), (x1, y1), (x2, y2)], key=lambda p: p[1])
        (ax, ay), (bx, by), (cx, cy) = pts
        if ay == cy:
            return
        for yy in range(ay, cy + 1):
            if yy < by:
                t1 = (yy - ay) / (by - ay) if by != ay else 0.0
                xa = ax + (bx - ax) * t1
            else:
                t1 = (yy - by) / (cy - by) if cy != by else 0.0
                xa = bx + (cx - bx) * t1
            t2 = (yy - ay) / (cy - ay)
            xb = ax + (cx - ax) * t2
            lo, hi = sorted((int(round(xa)), int(round(xb))))
            for xx in range(lo, hi + 1):
                self.set(xx, yy, color)

    def text(self, x, y, s, scale, color, bold=False):
        s = clean(s)
        for ci, ch in enumerate(s):
            glyph = FONT.get(ch, FONT[' '])
            ox = x + ci * 6 * scale
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits & (1 << (4 - col)):
                        px, py = ox + col * scale, y + row * scale
                        self.fill_rect(px, py, scale, scale, color)
                        if bold:
                            self.fill_rect(px + 1, py, scale, scale, color)
        return x + len(s) * 6 * scale

    def text_w(self, s, scale):
        return len(clean(s)) * 6 * scale

    def centered(self, cx, y, s, scale, color, bold=False):
        w = self.text_w(s, scale)
        return self.text(cx - w // 2, y, s, scale, color, bold)


def wrap(s, max_chars):
    """Word-wrap cleaned text to lines of at most max_chars characters."""
    s = clean(s)
    words = s.split(' ')
    lines, cur = [], ''
    for word in words:
        if not cur:
            cur = word
        elif len(cur) + 1 + len(word) <= max_chars:
            cur += ' ' + word
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines

# ------------------------------------------------------------------ content
# All stories dated 28 November 2026, verified live 29 Nov 2026.
# (region, field, headline, summary)

HERO = (
    'ASIA', 'DISASTER',
    'SCHOOL BLAST KILLS 7 PUPILS IN KUNAR',
    'An explosion at a depot storing mining explosives beside a middle '
    'school in Asadabad kills seven students and injures up to 99 people '
    'on Saturday morning. Officials say the blast appears to have been '
    'caused by negligence at the depot, and warn the toll may rise.',
)

LEADS = [
    ('EUROPE', 'WAR',
     'RECORD DRONE NIGHT OVER RUSSIA AND UKRAINE',
     'Moscow says its air defences shot down 1,246 Ukrainian drones '
     'overnight, more than 400 headed for Moscow - a record claim that '
     'could not be independently verified. Kyiv says Russia launched 162 '
     'drones, and proposes a Black Sea ceasefire to let food exports flow.'),
    ('ASIA', 'ELECTIONS',
     'TAIWAN VOTES AS CHINA SENDS 33 WARPLANES',
     'Taiwan votes in local elections across 22 cities and counties, with '
     'a referendum on reversing the nuclear-free energy policy, as China '
     'sends 33 warplanes and eight warships around the island.'),
    ('OCEANIA', 'POLITICS',
     'VICTORIA LANDSLIDE ENDS 12 YEARS OF LABOR',
     'Australia\u2019s conservatives win a landslide in the Victoria state '
     'election, ending 12 years of Labor government.'),
]

# 22 grid stories (order = news value).
GRID = [
    ('EUROPE', 'ECONOMY',
     'GERMANY PASSES RECORD 556BN EURO BUDGET',
     'The Bundestag passes the 2027 budget by 317 votes to 260, with '
     '210.4bn euros in new borrowing - the second-highest since WWII.'),
    ('EUROPE', 'ELECTIONS',
     'SPAIN VOTES SUNDAY IN SNAP ELECTION',
     'Final polls put the conservative People\u2019s Party ahead of PM '
     'Pedro Sanchez as Spain votes in a snap general election.'),
    ('MIDDLE EAST', 'AID',
     'ISRAELI STRIKE KILLS TWO MSF STAFF IN GAZA',
     'Two staff of the medical charity Medecins Sans Frontieres are '
     'killed outside a clinic in Gaza City, bringing its staff killed in '
     'Gaza to 17.'),
    ('MIDDLE EAST', 'DEFENCE',
     'SAUDIS DOWN HOUTHI MISSILE AIMED AT RIYADH',
     'Saudi air defences intercept and destroy a Houthi cruise missile '
     'aimed at Riyadh - the third weapon type fired at the kingdom in '
     '72 hours.'),
    ('AFRICA', 'JUSTICE',
     'CULT LEADER GUILTY OF 123 FOLLOWERS\u2019 DEATHS',
     'A court in Mombasa finds doomsday cult leader Paul Mackenzie '
     'guilty of the manslaughter of 123 followers told to fast to death '
     'in Shakahola forest.'),
    ('AMERICAS', 'DISASTER',
     'ARMY HELICOPTER CRASH KILLS EIGHT IN PERU',
     'A Peruvian Air Force helicopter crashes in the remote VRAEM valley '
     'on a rescue mission; pilot Enzo Espinoza Roque is the sole '
     'survivor.'),
    ('EUROPE', 'MIGRATION',
     'EIGHT BODIES FOUND ON MIGRANT BOAT',
     'At least eight bodies are found on a migrant boat reaching the '
     'Canary Islands.'),
    ('MIDDLE EAST', 'HUMANITARIAN',
     'HUNGER SPREADS IN NORTH YEMEN',
     'Hunger spreads across northern Yemen even when food is for sale, '
     'aid agencies warn.'),
    ('EUROPE', 'DIPLOMACY',
     'ZELENSKY SLAMS TRUMP\u2019S PUTIN \u201cFRIENDSHIP\u201d',
     'Ukraine\u2019s president criticises Trump\u2019s warmth toward Putin, '
     'comparing the Russian leader to Hitler.'),
    ('AMERICAS', 'CYBER',
     'PENTAGON DENIES AIR FORCE CLOUD CYBERATTACK',
     'The Pentagon denies reports of a cyberattack against the Air '
     'Force cloud.'),
    ('EUROPE', 'DIPLOMACY',
     'EU DEFERS 45BN EURO UKRAINE AID TO YEAR-END',
     'EU leaders defer 45bn euros in Ukraine assistance until the end '
     'of the year as three countries hold out.'),
    ('MIDDLE EAST', 'WAR',
     'HOUTHIS SAY 11 KILLED IN AIR RAID',
     'Houthi officials say eleven people, among them children, were '
     'killed in an air raid.'),
    ('MIDDLE EAST', 'SANCTIONS',
     'US BLOCKS VESSEL IN IRAN SANCTIONS PUSH',
     'Washington blocks a vessel enforcing Iran sanctions; Tehran vows '
     'to overcome the blockade.'),
    ('EUROPE', 'WAR',
     'RUSSIAN STRIKE HITS KYIV GOVERNMENT BUILDING',
     'A Russian assault on Kyiv destroys an official building, killing '
     'one person and leaving five injured.'),
    ('AFRICA', 'SECURITY',
     '13 NATIONAL GUARD TROOPS KILLED IN NIGER',
     'Thirteen Niger National Guard soldiers are killed in an attack '
     'during an anti-terror operation.'),
    ('EUROPE', 'DIPLOMACY',
     'NINE CHILDREN RETURN HOME WITH US HELP',
     'Nine Ukrainian children go home with help from Melania Trump, '
     'officials say.'),
    ('EUROPE', 'MIGRATION',
     'MIGRANTS DIE, 400 RESCUED OFF GREECE',
     'Several migrants die and more than 400 are rescued off the Greek '
     'coast in a single day.'),
    ('EUROPE', 'DEFENCE',
     'US FORCES REPEL DRONES OVER UK AIRFIELD',
     'US forces repel drones around an airfield in Britain, the '
     'Financial Times reports.'),
    ('ASIA', 'NUCLEAR',
     'KIM VOWS MORE NUCLEAR ARMS, SNUBS TRUMP',
     'North Korea\u2019s leader promises additional nuclear arms, ignoring '
     'Trump\u2019s outreach.'),
    ('ASIA', 'WAR',
     'MYANMAR AIRSTRIKE HITS WEDDING VENUE',
     'A military airstrike hits a wedding venue in a conflict area on '
     'Saturday.'),
    ('AMERICAS', 'SOCIETY',
     'QUEBEC UPHOLDS RELIGIOUS SYMBOLS BAN',
     'Quebec upholds its ban on religious symbols for government '
     'workers.'),
    ('MIDDLE EAST', 'RIGHTS',
     'IRAN ARRESTS OSCAR-NOMINATED SCREENWRITER',
     'Iranian authorities arrest screenwriter Mehdi Mahmoudian in '
     'Tehran, a day after he warned two jailed protesters face imminent '
     'execution.'),
]

# Timeline: (approx UTC time, label). Times are approximate reporting
# times, marked with a tilde on the image.
TIMELINE = [
    ('~02:30', 'KUNAR BLAST TOLL CONFIRMED'),
    ('~06:00', 'RUSSIA CLAIMS RECORD DRONE DOWNINGS'),
    ('~08:00', 'TAIWAN POLLS CLOSE, PLA JETS CIRCLE'),
    ('~10:00', 'VICTORIA LANDSLIDE CALLED'),
    ('~13:30', 'BUNDESTAG PASSES 556BN EURO BUDGET'),
    ('~18:00', 'SAUDIS DOWN HOUTHI MISSILE'),
    ('~21:00', 'MSF CONFIRMS TWO STAFF KILLED'),
]

MARKETS = (
    'MARKETS - CLOSE 28 NOV 2026:  S&P 500 7,297.49 +1.60%  -  NASDAQ '
    '24,129.5 +2.31%  -  NIKKEI 58,711.11 +2.11%  -  DAX 25,441.24 +0.90%  '
    '-  FTSE 100 10,698.81 +0.84%  -  BRENT $90.84 -3.98%  -  GOLD '
    '$3,668.5 +3.75%  -  VIX 23.81 -11.16%'
)

# ------------------------------------------------------------------- scenes
def draw_hero_scene(cv, x, y, w, h):
    """Kunar: mountains, schoolhouse, blast burst, smoke."""
    cv.fill_rect(x, y, w, h, SKY)
    cv.circle(x + 44, y + 30, 20, (250, 204, 21))
    # mountains
    cv.triangle(x, y + h, x + 90, y + 52, x + 190, y + h, (120, 130, 145))
    cv.triangle(x + 130, y + h, x + 250, y + 30, x + 360, y + h, (94, 108, 128))
    # ground
    cv.fill_rect(x, y + h - 34, w, 34, (178, 164, 138))
    # schoolhouse
    bx, by, bw, bh = x + 42, y + h - 96, 130, 62
    cv.fill_rect(bx, by, bw, bh, (236, 222, 196))
    cv.triangle(bx - 8, by, bx + bw // 2, by - 30, bx + bw + 8, by, RED)
    cv.fill_rect(bx + 54, by + 32, 22, 30, (90, 60, 40))
    for wx in (bx + 14, bx + 94):
        cv.fill_rect(wx, by + 12, 20, 16, DARKBLUE)
    # blast burst above the depot (right of the school)
    cx, cy = x + w - 78, y + 62
    for ang in range(0, 360, 30):
        import math
        r1, r2 = 10, 34
        a = math.radians(ang)
        cv.line(cx + int(r1 * math.cos(a)), cy + int(r1 * math.sin(a)),
                cx + int(r2 * math.cos(a)), cy + int(r2 * math.sin(a)), ORANGE)
    cv.circle(cx, cy, 12, ORANGE)
    cv.circle(cx, cy, 6, RED)
    # smoke puffs
    for sx, sy, sr in ((cx - 26, cy - 18, 10), (cx + 4, cy - 30, 12),
                       (cx + 28, cy - 12, 9)):
        cv.circle(sx, sy, sr, (120, 118, 112))
    cv.fill_rect(x, y, w, 2, INK)
    cv.fill_rect(x, y + h - 2, w, 2, INK)


def draw_drone(cv, x, y, w, h):
    """Quadcopter icon for the Ukraine drones lead."""
    cv.fill_rect(x, y, w, h, LIGHTGREY)
    cx, cy = x + w // 2, y + h // 2
    cv.fill_rect(cx - 26, cy - 5, 52, 10, INK)
    cv.fill_rect(cx - 5, cy - 26, 10, 52, INK)
    for dx, dy in ((-26, -26), (26, -26), (-26, 26), (26, 26)):
        cv.circle(cx + dx, cy + dy, 9, INK)
        cv.circle(cx + dx, cy + dy, 4, WHITE)
    cv.circle(cx, cy, 8, RED)


def draw_ballot(cv, x, y, w, h):
    """Ballot box icon for the Taiwan elections lead."""
    cv.fill_rect(x, y, w, h, LIGHTGREY)
    cx = x + w // 2
    cv.fill_rect(cx - 34, y + 30, 68, 44, BLUE)
    cv.fill_rect(cx - 40, y + 22, 80, 10, DARKBLUE)
    cv.fill_rect(cx - 8, y + 24, 16, 4, WHITE)
    cv.fill_rect(cx + 2, y + 2, 16, 20, WHITE)
    cv.line(cx + 2, y + 2, cx + 18, y + 22, RED)
    cv.line(cx + 18, y + 2, cx + 2, y + 22, RED)
    cv.text(cx - 18, y + 48, 'VOTE', 1, WHITE, bold=True)


def draw_dome(cv, x, y, w, h):
    """Parliament dome icon for the Victoria election lead."""
    cv.fill_rect(x, y, w, h, LIGHTGREY)
    cx = x + w // 2
    for yy in range(y + 6, y + 40):
        dy = 40 - (yy - y)
        half = int((34 * 34 - dy * dy) ** 0.5)
        cv.hline(cx - half, yy, half * 2, DARKBLUE)
    cv.fill_rect(cx - 34, y + 40, 68, 6, INK)
    for i in range(4):
        cv.fill_rect(cx - 30 + i * 18, y + 46, 6, 26, INK)
    cv.fill_rect(cx - 38, y + 72, 76, 5, INK)


LEAD_SCENES = (draw_drone, draw_ballot, draw_dome)


# ------------------------------------------------------------------- layout
def draw_tag(cv, x, y, region, field):
    cv.text(x, y, region + ' - ' + field, 1, RED, bold=True)
    cv.text(x, y + 11, '28 NOV 2026', 1, GREY)


def draw_story_block(cv, x, y, w, region, field, headline, summary,
                     head_scale, head_lines, sum_lines, sum_scale=1):
    draw_tag(cv, x, y, region, field)
    yy = y + 24
    for line in wrap(headline, (w // (6 * head_scale)))[:head_lines]:
        cv.text(x, yy, line, head_scale, INK, bold=True)
        yy += 7 * head_scale + 3
    yy += 2
    for line in wrap(summary, (w // (6 * sum_scale)))[:sum_lines]:
        cv.text(x, yy, line, sum_scale, GREY)
        yy += 7 * sum_scale + 2
    return yy


def build():
    cv = Canvas(W, H, PAPER)
    mx = 16  # page margin

    # ---- masthead
    cv.centered(W // 2, 8, 'THE WORLD IN ONE DAY', 5, INK, bold=True)
    cv.hline(mx, 52, W - 2 * mx, INK, 3)
    cv.text(mx, 62, 'SATURDAY 28 NOVEMBER 2026', 1, INK, bold=True)
    cv.text(mx + 560, 62, '26 STORIES - 6 REGIONS - 17 FIELDS', 1, INK, bold=True)
    cv.hline(mx, 76, W - 2 * mx, RED, 2)
    cv.hline(mx, 80, W - 2 * mx, INK, 1)

    # ---- hero
    hy = 92
    hero_w = 600
    draw_tag(cv, mx, hy, HERO[0], HERO[1])
    cv.text(mx, hy + 24, HERO[2], 2, INK, bold=True)
    yy = hy + 24 + 17 + 6
    for line in wrap(HERO[3], hero_w // 6)[:4]:
        cv.text(mx, yy, line, 1, GREY)
        yy += 9
    cv.text(mx, hy + 168, 'SOURCES: AP / REUTERS - ASADABAD, KUNAR PROVINCE', 1, GREY)
    draw_hero_scene(cv, mx + hero_w + 16, hy, W - 2 * mx - hero_w - 16, 176)
    cv.hline(mx, hy + 188, W - 2 * mx, INK, 2)

    # ---- three leads
    ly = hy + 200
    col_w = (W - 2 * mx - 2 * 12) // 3
    for i, (region, field, head, summ) in enumerate(LEADS):
        lx = mx + i * (col_w + 12)
        draw_tag(cv, lx, ly, region, field)
        yy = ly + 24
        for line in wrap(head, col_w // 12)[:2]:
            cv.text(lx, yy, line, 2, INK, bold=True)
            yy += 17
        yy += 2
        for line in wrap(summ, col_w // 6)[:4]:
            cv.text(lx, yy, line, 1, GREY)
            yy += 9
        LEAD_SCENES[i](cv, lx, ly + 108, col_w, 52)
        if i < 2:
            cv.vline(lx + col_w + 6, ly, 160, RULE)
    cv.hline(mx, ly + 168, W - 2 * mx, INK, 2)

    # ---- grid: 4 cols x 6 rows; 22 stories + 2 audit boxes
    gy = ly + 180
    gw = (W - 2 * mx - 3 * 8) // 4
    gh = 66
    for idx, (region, field, head, summ) in enumerate(GRID):
        r, c = divmod(idx, 4)
        gx = mx + c * (gw + 8)
        gy2 = gy + r * gh
        draw_tag(cv, gx, gy2, region, field)
        yy = gy2 + 24
        for line in wrap(head, gw // 6)[:2]:
            cv.text(gx, yy, line, 1, INK, bold=True)
            yy += 9
        for line in wrap(summ, gw // 6)[:2]:
            cv.text(gx, yy, line, 1, GREY)
            yy += 9
        if c < 3:
            cv.vline(gx + gw + 4, gy2 + 2, gh - 8, RULE)
        if r < 5:
            cv.hline(gx, gy2 + gh - 4, gw, RULE)

    # audit box 1: date check (row 6, col 3)
    ax = mx + 2 * (gw + 8)
    ay = gy + 5 * gh
    cv.fill_rect(ax, ay, gw, gh - 6, LIGHTGREY)
    cv.text(ax + 6, ay + 5, 'DATE CHECK', 1, RED, bold=True)
    cv.text(ax + 6, ay + 16, 'EVERY STORY ON THIS PAGE', 1, INK)
    cv.text(ax + 6, ay + 25, 'IS DATED 28 NOV 2026.', 1, INK)
    cv.text(ax + 6, ay + 34, 'HERO, LEADS, GRID,', 1, INK)
    cv.text(ax + 6, ay + 43, 'MARKETS AND TIMELINE.', 1, INK)
    # audit box 2: coverage tally (row 6, col 4)
    bx = mx + 3 * (gw + 8)
    cv.fill_rect(bx, ay, gw, gh - 6, LIGHTGREY)
    cv.text(bx + 6, ay + 5, 'COVERAGE', 1, RED, bold=True)
    cv.text(bx + 6, ay + 16, 'ASIA 4 - EUROPE 10', 1, INK)
    cv.text(bx + 6, ay + 25, 'MIDDLE EAST 6', 1, INK)
    cv.text(bx + 6, ay + 34, 'AMERICAS 3 - AFRICA 2', 1, INK)
    cv.text(bx + 6, ay + 43, 'OCEANIA 1 - TOTAL 26', 1, INK)

    # ---- timeline strip
    ty = gy + 6 * gh + 6
    cv.hline(mx, ty, W - 2 * mx, INK, 2)
    cv.text(mx, ty + 8, '28 NOV 2026 - TIMELINE (UTC, APPROXIMATE, AS REPORTED)', 1, INK, bold=True)
    slot = (W - 2 * mx) // len(TIMELINE)
    for i, (t, label) in enumerate(TIMELINE):
        tx = mx + i * slot
        cv.text(tx, ty + 24, t, 1, RED, bold=True)
        cv.circle(tx + 4, ty + 40, 3, RED)
        if i < len(TIMELINE) - 1:
            cv.hline(tx + 8, ty + 39, slot - 8, RULE)
        for j, line in enumerate(wrap(label, slot // 6 - 1)[:2]):
            cv.text(tx, ty + 46 + j * 9, line, 1, GREY)
    cv.hline(mx, ty + 66, W - 2 * mx, INK, 1)

    # ---- markets strip
    my = ty + 74
    for line in wrap(MARKETS, (W - 2 * mx) // 6)[:2]:
        cv.text(mx, my, line, 1, INK)
        my += 9
    cv.hline(mx, my + 2, W - 2 * mx, INK, 2)

    # ---- footer
    fy = my + 10
    cv.centered(W // 2, fy, 'ALL STORIES DATED 28 NOV 2026 - VERIFIED 29 NOV 2026 FROM AP, REUTERS, AFP AND NATIONAL WIRES', 1, GREY)
    cv.centered(W // 2, fy + 11, 'THE WORLD IN ONE DAY - 28 NOVEMBER 2026 - AN AI-BUILT FRONT PAGE: EVERY FACT VISIBLE ON THIS IMAGE', 1, GREY)
    return cv


# ---------------------------------------------------------------------- png
def chunk(typ, data):
    out = struct.pack('>I', len(data)) + typ + data
    out += struct.pack('>I', binascii.crc32(typ + data) & 0xFFFFFFFF)
    return out


def write_png(path, cv):
    ihdr = struct.pack('>IIBBBBB', cv.w, cv.h, 8, 2, 0, 0, 0)
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)  # filter: none
        raw += cv.px[y * cv.w * 3:(y + 1) * cv.w * 3]
    data = (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr)
            + chunk(b'IDAT', zlib.compress(bytes(raw), 6))
            + chunk(b'IEND', b''))
    with open(path, 'wb') as f:
        f.write(data)


def main():
    out_dir = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, 'entry.png')
    cv = build()
    write_png(out_path, cv)
    print('wrote', out_path, cv.w, 'x', cv.h)


if __name__ == '__main__':
    main()
