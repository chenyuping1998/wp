"""Build static/fonts/SandbarExt.woff2: the Polish and Turkish letters Titan One 1.001 lacks, drawn from Titan One's own glyphs.

Why (2026-12-20): Titan One (2011, 215 glyphs) has no ĄĆĘŁŃŚŹŻ / ĞİŞ. In pl and tr the browser and pixi fell back to
"Arial Rounded MT Bold" / Arial for those letters only, so a title like DARMOWE OBROTY ... ZAKOŃCZONE showed a thin letter
inside the heavy face. This file holds only the missing letters, each composed from Titan One's own outlines (base letter
+ its own acute / cedilla / i-dot / hyphen, plus a breve drawn to the acute's weight), and sits second in every Titan One
stack (game/fonts.ts, app.html), so the browser takes it for exactly those characters.

Licence: Titan One is SIL OFL 1.1 with Reserved Font Name "Titan". A Modified Version may not carry that name, so this
font is called "Sandbar Ext" (name table rewritten below) and keeps the OFL; see static/fonts/SandbarExt-OFL.txt.

Run: /Applications/anaconda3/bin/python3 design/build_titan_ext_font.py   (writes the woff2 and a proof sheet)
Cyrillic and Vietnamese are not covered. QA (before/after shots, glyph audit): new-games/tan-lines/qa/1220-titan-ext/
"""
import math
from pathlib import Path

from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont

APP = Path(__file__).resolve().parents[1]
SRC = APP / 'static/fonts/TitanOne.ttf'
OUT = APP / 'static/fonts/SandbarExt.woff2'
FAMILY = 'Sandbar Ext'

font = TTFont(SRC)
glyf, hmtx, cmap = font['glyf'], font['hmtx'], font.getBestCmap()
gs = font.getGlyphSet()
CAP_LIFT = 130  # Titan One's capital accents sit 130 units above the lowercase ones (Aacute 740..910 vs acute 610..780)


def bbox(name):
    g = glyf[name]
    g.recalcBounds(glyf)
    return g.xMin, g.yMin, g.xMax, g.yMax


def contour_pen_draw(name, pen, keep):
    """Draw only the contours of `name` whose bounds pass keep(xmin, ymin, xmax, ymax)."""
    g = glyf[name]
    from fontTools.pens.recordingPen import RecordingPen
    rec = RecordingPen()
    g.draw(rec, glyf)
    # split the recording into contours and keep the wanted ones
    cur = []
    for op, args in rec.value:
        cur.append((op, args))
        if op in ('closePath', 'endPath'):
            pts = [p for _, a in cur for p in a]
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            if keep(min(xs), min(ys), max(xs), max(ys)):
                for o, a in cur:
                    getattr(pen, o)(*a)
            cur = []


# --- accent marks taken from Titan One itself -------------------------------------------------------------------
def draw_acute(pen):
    gs['acute'].draw(pen)


def draw_cedilla(pen):
    gs['cedilla'].draw(pen)


def draw_dot(pen):  # the tittle of Titan One's i (35..315 x 600..780)
    contour_pen_draw('i', pen, lambda x0, y0, x1, y1: y0 >= 590)


def draw_hyphen(pen):
    gs['hyphen'].draw(pen)


def draw_breve(pen):
    """A breve at the acute's weight: a cup with round ends, 330 wide x 150 high, top at the acute's top (780)."""
    cx, w, h, t = 190.0, 330.0, 150.0, 86.0  # centre x, outer width, height, stroke
    top = 780.0
    R = (w - t) / 2  # centre-line radius in x
    ry = h - t / 2  # centre-line radius in y (cup from top-t/2 down)
    cy = top - t / 2
    n = 24
    outer, inner = [], []
    for k in range(n + 1):
        a = math.pi + math.pi * k / n  # pi..2pi : the lower half
        ox, oy = cx + (R + t / 2) * math.cos(a), cy + (ry + t / 2) * math.sin(a)
        ix, iy = cx + (R - t / 2) * math.cos(a), cy + max(ry - t / 2, 1) * math.sin(a)
        outer.append((ox, oy))
        inner.append((ix, iy))
    pts = list(outer)  # left tip, down round the bottom, up to the right tip
    rx, lx = cx + R, cx - R
    for k in range(1, 12):  # round cap over the right tip: outer edge -> inner edge
        a = math.pi * k / 12
        pts.append((rx + (t / 2) * math.cos(a), cy + (t / 2) * math.sin(a)))
    pts += inner[::-1]  # back along the inside
    for k in range(1, 12):  # round cap over the left tip: inner edge -> outer edge
        a = math.pi * k / 12
        pts.append((lx + (t / 2) * math.cos(a), cy + (t / 2) * math.sin(a)))
    # TrueType wants clockwise outer contours; this walk is counter-clockwise, so reverse it
    area = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
    if area > 0:
        pts = pts[::-1]
    pen.moveTo(pts[0])
    for p in pts[1:]:
        pen.lineTo(p)
    pen.closePath()


def centre(name):
    x0, _, x1, _ = bbox(name)
    return (x0 + x1) / 2


# --- composition ------------------------------------------------------------------------------------------------
def compose(base, parts, advance_extra=0, shift=0):
    """parts: [(draw_fn, (a, b, c, d, dx, dy))] affine transforms in font units."""
    tt = TTGlyphPen(None)
    pen = Cu2QuPen(tt, max_err=1.0, reverse_direction=False)
    TransformPen_base = TransformPen(pen, (1, 0, 0, 1, shift, 0))
    gs[base].draw(TransformPen_base)
    for fn, m in parts:
        a, b, c, d, dx, dy = m
        fn(TransformPen(pen, (a, b, c, d, dx + shift, dy)))
    g = tt.glyph()
    adv = hmtx[base][0] + advance_extra
    return g, adv


def above(base, mark_centre, cap, extra_dy=0):
    dx = centre(base) - mark_centre
    return (1, 0, 0, 1, dx, (CAP_LIFT if cap else 0) + extra_dy)


ACUTE_C = 190.0  # acute 50..330
DOT_C = 175.0  # i-dot 35..315
BREVE_C = 190.0
CED_C = 134.0  # cedilla 40..228

def ogonek(x_attach, y_attach=0.0):
    """An ogonek at Titan One's weight: a hook that leaves the foot, bows left and sweeps right into a tapered tail.

    Titan One's cedilla mirrored was tried first (12-20 proof): at its own size it read as a loose little "c" under the
    letter, so the hook is drawn here instead, 112 units thick where it leaves the foot, tapering to 40.
    Its top sits 25 units inside the foot so the two are one shape, and its bottom stays inside the descent (-175):
    pixi measures text by the font's ascent/descent and would clip anything lower."""

    def draw(pen):
        P = [(0.0, 25.0), (-95.0, -55.0), (-80.0, -168.0), (75.0, -140.0)]
        n = 40
        left, right = [], []
        for k in range(n + 1):
            t = k / n
            mt = 1 - t
            x = mt**3 * P[0][0] + 3 * mt * mt * t * P[1][0] + 3 * mt * t * t * P[2][0] + t**3 * P[3][0]
            y = mt**3 * P[0][1] + 3 * mt * mt * t * P[1][1] + 3 * mt * t * t * P[2][1] + t**3 * P[3][1]
            dx = 3 * mt * mt * (P[1][0] - P[0][0]) + 6 * mt * t * (P[2][0] - P[1][0]) + 3 * t * t * (P[3][0] - P[2][0])
            dy = 3 * mt * mt * (P[1][1] - P[0][1]) + 6 * mt * t * (P[2][1] - P[1][1]) + 3 * t * t * (P[3][1] - P[2][1])
            ln = math.hypot(dx, dy) or 1.0
            nx, ny = -dy / ln, dx / ln
            w = (112 - 72 * t**1.3) / 2
            left.append((x + nx * w + x_attach, y + ny * w + y_attach))
            right.append((x - nx * w + x_attach, y - ny * w + y_attach))
        tip = right[-1]
        pts = left + [((left[-1][0] + tip[0]) / 2 + 8, (left[-1][1] + tip[1]) / 2)] + right[::-1]
        area = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
        if area > 0:
            pts = pts[::-1]
        pen.moveTo(pts[0])
        for q in pts[1:]:
            pen.lineTo(q)
        pen.closePath()

    return (draw, (1, 0, 0, 1, 0, 0))


def stroke(cx, cy, length, thick, deg):
    # hyphen 30..523 x 190..367 (493 x 177) -> scale, rotate deg, centre at (cx, cy)
    sx, sy = length / 493.0, thick / 177.0
    hx, hy = 276.5, 278.5
    r = math.radians(deg)
    a, b = sx * math.cos(r), sx * math.sin(r)
    c, d = -sy * math.sin(r), sy * math.cos(r)
    # translate so the hyphen centre maps to (cx, cy)
    dx = cx - (a * hx + c * hy)
    dy = cy - (b * hx + d * hy)
    return (draw_hyphen, (a, b, c, d, dx, dy))


L_STEM = bbox('l')  # 35..305
CAP_L = bbox('L')

NEW = {
    # Polish
    0x0104: ('Aogonek', 'A', [ogonek(675)], 0, 0),
    0x0105: ('aogonek', 'a', [ogonek(580)], 0, 0),
    0x0106: ('Cacute', 'C', [(draw_acute, above('C', ACUTE_C, True))], 0, 0),
    0x0107: ('cacute', 'c', [(draw_acute, above('c', ACUTE_C, False))], 0, 0),
    0x0118: ('Eogonek', 'E', [ogonek(480)], 0, 0),
    0x0119: ('eogonek', 'e', [ogonek(410, 10)], 0, 0),
    0x0141: ('Lslash', 'L', [stroke(180, 430, 520, 112, 26)], 70, 70),
    0x0142: ('lslash', 'l', [stroke(170, 450, 520, 112, 26)], 130, 65),
    0x0143: ('Nacute', 'N', [(draw_acute, above('N', ACUTE_C, True))], 0, 0),
    0x0144: ('nacute', 'n', [(draw_acute, above('n', ACUTE_C, False))], 0, 0),
    0x015A: ('Sacute', 'S', [(draw_acute, above('S', ACUTE_C, True))], 0, 0),
    0x015B: ('sacute', 's', [(draw_acute, above('s', ACUTE_C, False))], 0, 0),
    0x0179: ('Zacute', 'Z', [(draw_acute, above('Z', ACUTE_C, True))], 0, 0),
    0x017A: ('zacute', 'z', [(draw_acute, above('z', ACUTE_C, False))], 0, 0),
    0x017B: ('Zdotaccent', 'Z', [(draw_dot, above('Z', DOT_C, True))], 0, 0),
    0x017C: ('zdotaccent', 'z', [(draw_dot, above('z', DOT_C, False))], 0, 0),
    # Turkish
    0x011E: ('Gbreve', 'G', [(draw_breve, above('G', BREVE_C, True))], 0, 0),
    0x011F: ('gbreve', 'g', [(draw_breve, above('g', BREVE_C, False))], 0, 0),
    0x0130: ('Idotaccent', 'I', [(draw_dot, above('I', DOT_C, True))], 0, 0),
    0x015E: ('Scedilla', 'S', [(draw_cedilla, (1, 0, 0, 1, centre('S') - CED_C, -10))], 0, 0),
    0x015F: ('scedilla', 's', [(draw_cedilla, (1, 0, 0, 1, centre('s') - CED_C, -10))], 0, 0),
}

order = font.getGlyphOrder()
for cp, (name, base, parts, extra, shift) in NEW.items():
    g, adv = compose(base, parts, extra, shift)
    glyf[name] = g
    g.recalcBounds(glyf)
    hmtx[name] = (adv, g.xMin)
    if name not in order:
        order.append(name)
    for t in font['cmap'].tables:
        if t.isUnicode():
            t.cmap[cp] = name
font.setGlyphOrder(order)
font['maxp'].numGlyphs = len(order)
if 'post' in font and hasattr(font['post'], 'extraNames'):
    font['post'].formatType = 3.0  # drop glyph names table; the cmap is what matters

# keep only the new letters (Titan One itself stays the first face for everything else)
opts = Options()
opts.layout_features = ['*']
opts.name_IDs = ['*']
opts.notdef_outline = True
sub = Subsetter(opts)
sub.populate(unicodes=list(NEW))
sub.subset(font)

# OFL: a Modified Version must not use the Reserved Font Name "Titan"
name = font['name']
full = f'{FAMILY} Regular'
for rec in list(name.names):
    if rec.nameID in (1, 16):
        rec.string = FAMILY
    elif rec.nameID in (2, 17):
        rec.string = 'Regular'
    elif rec.nameID == 3:
        rec.string = f'1.001;Sandbar Ext;Tan Lines 2026-12-20'
    elif rec.nameID == 4:
        rec.string = full
    elif rec.nameID == 6:
        rec.string = 'SandbarExt-Regular'
    elif rec.nameID == 5:
        rec.string = 'Version 1.001; Polish and Turkish letters derived from an OFL font (see SandbarExt-OFL.txt)'
for rec in name.names:
    s = rec.toUnicode()
    assert 'Titan' not in s or rec.nameID in (0, 7, 8, 9, 10, 11, 12, 13, 14), (rec.nameID, s)
font.flavor = 'woff2'
font.save(OUT)
print('wrote', OUT, OUT.stat().st_size, 'bytes,', len(NEW), 'letters')

# proof sheet: Titan One letters next to the composed ones
font.flavor = None
proof_ttf = Path('/tmp/SandbarExt-proof.ttf')  # proof only, not shipped or committed
proof_ttf.parent.mkdir(parents=True, exist_ok=True)
font.save(proof_ttf)
