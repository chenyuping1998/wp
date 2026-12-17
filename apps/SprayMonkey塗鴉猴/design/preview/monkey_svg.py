"""Spray Monkey preview art: monkey heads, spray cans, symbols — as SVG strings.

Style matches WildAlchemy's painted cast: flat fills, one dark-brown ink line,
one cel shadow per material. Heads face LEFT in 3/4 view, in the 252x228 box
the alchemist's head drawings use, so a redraw drops onto the same quad.
"""

INK = '#4b2512'
SW = 5


def g(body, tf=''):
    return f'<g transform="{tf}">{body}</g>' if tf else f'<g>{body}</g>'


def p(d, fill, stroke=INK, sw=SW, extra=''):
    s = f' stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round" stroke-linecap="round"' if stroke else ''
    return f'<path d="{d}" fill="{fill}"{s} {extra}/>'


def ell(cx, cy, rx, ry, fill, stroke=INK, sw=SW, rot=0):
    s = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ''
    t = f' transform="rotate({rot} {cx} {cy})"' if rot else ''
    return f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{fill}"{s}{t}/>'


# ── head ────────────────────────────────────────────────────────────────
HEAD_D = ('M 60 70 C 70 25, 150 10, 195 40 C 225 60, 232 110, 222 150 '
          'C 212 190, 180 215, 140 220 L 70 215 C 40 205, 30 170, 38 140 '
          'C 42 110, 50 90, 60 70 Z')
HEAD_SHADE = ('M 178 34 C 222 58, 234 120, 212 174 C 198 200, 172 212, 150 218 '
              'C 186 188, 200 118, 178 34 Z')
FACE_D = ('M 118 70 C 142 60, 168 80, 163 110 C 160 128, 152 140, 142 150 '
          'C 152 176, 140 206, 104 212 C 74 216, 28 205, 19 178 '
          'C 10 154, 22 136, 40 130 C 30 110, 40 80, 70 73 C 90 68, 106 77, 118 70 Z')


def eyes(expr, brow_fill=None):
    out = []
    if expr == 'blink':
        out.append(p('M 113 110 Q 128 120 143 110', 'none', sw=5))
        out.append(p('M 62 106 Q 72 113 82 106', 'none', sw=5))
    else:
        out.append(ell(128, 108, 15, 13, '#fffaf0'))
        out.append(ell(72, 104, 10, 12, '#fffaf0'))
        out.append(ell(121, 109, 7.5, 8.5, '#2a160b', stroke=None))
        out.append(ell(67, 105, 6, 7.5, '#2a160b', stroke=None))
        out.append(ell(118, 105, 2.6, 2.6, '#ffffff', stroke=None))
        out.append(ell(65, 101, 2.2, 2.2, '#ffffff', stroke=None))
        if expr == 'focus':  # heavy lids: the top third of each eye covered
            out.append(p('M 110 96 L 146 104 L 146 106 L 110 104 Z', '#f0cfa0', sw=0, stroke=None))
            out.append(p('M 111 103 L 145 107', 'none', sw=5))
            out.append(p('M 60 98 L 84 103 L 84 105 L 60 103 Z', '#f0cfa0', stroke=None))
            out.append(p('M 61 101 L 83 104', 'none', sw=5))
    # brows
    if brow_fill:  # old monkey: bushy grey brows
        drop = 6 if expr == 'focus' else 0
        out.append(p(f'M 104 {90+drop} C 116 {76+drop}, 146 {74}, 166 {86} C 150 {84}, 128 {88+drop}, 104 {90+drop} Z', brow_fill, sw=3.5))
        out.append(p(f'M 50 {86} C 60 {76}, 78 {76+drop}, 88 {86+drop} C 76 {84+drop}, 62 {84}, 50 {86} Z', brow_fill, sw=3.5))
    else:
        drop = 6 if expr == 'focus' else 0
        out.append(p(f'M 108 {90+drop} C 122 {80+drop}, 144 {80}, 158 {88}', 'none', sw=5))
        out.append(p(f'M 56 {88} C 64 {80}, 78 {80+drop}, 88 {88+drop}', 'none', sw=5))
    return ''.join(out)


def mouth(expr, smile=True):
    if expr == 'focus':
        return p('M 34 186 C 55 190, 80 186, 100 180', 'none')
    if smile:
        return p('M 30 182 C 48 198, 84 200, 104 184', 'none') + p('M 98 178 C 104 182, 106 186, 104 190', 'none', sw=4)
    return p('M 32 186 C 55 194, 82 194, 102 186', 'none')


def beanie(color='#d8452e', band='#b5361f', patch='#ffd23f'):
    body = p('M 50 80 C 46 30, 108 2, 168 12 C 214 22, 240 60, 230 94 Z', color)
    shade = p('M 175 16 C 214 28, 238 62, 230 94 L 206 90 C 214 60, 200 34, 175 16 Z', band, stroke=None)
    fold = p('M 44 72 C 110 58, 182 70, 234 88 L 232 112 C 182 94, 110 84, 42 94 Z', band)
    ribs = ''.join(p(f'M {x} {64 + (x-44)*0.1} L {x-1} {88 + (x-44)*0.1}', 'none', stroke='#8e2a17', sw=2.5) for x in range(58, 228, 14))
    tag = p('M 150 74 L 176 77 L 174 96 L 148 93 Z', patch, sw=3) + p('M 156 85 L 168 86', 'none', sw=3)
    return body + shade + fold + ribs + tag


def bucket_hat(color='#f2c230', shade='#d9a21f'):
    crown = p('M 66 66 C 66 20, 186 8, 206 58 Z', color)
    cs = p('M 170 22 C 196 32, 206 46, 206 58 L 184 60 C 186 44, 180 32, 170 22 Z', shade, stroke=None)
    brim = p('M 24 80 C 60 50, 220 46, 244 84 C 204 102, 70 104, 24 80 Z', color)
    bs = p('M 60 92 C 120 100, 196 98, 240 86 C 220 96, 130 106, 60 92 Z', shade, stroke=None)
    stitch = p('M 46 80 C 90 62, 200 60, 230 84', 'none', stroke='#a87a12', sw=2.5, extra='stroke-dasharray="6 6"')
    band = p('M 68 62 C 110 50, 170 48, 206 58 L 206 66 C 170 58, 110 58, 68 70 Z', '#2b2b33', sw=3)
    return crown + cs + brim + bs + stitch + band


def head(expr='idle', fur='#7a4a2a', fur_shade='#5c3520', face='#f0cfa0',
         hat='beanie', old=False, smudge=None):
    out = []
    # ear (behind)
    out.append(ell(206, 128, 30, 32, fur))
    out.append(ell(201, 130, 17, 19, '#e2b07c', stroke=None))
    out.append(p(HEAD_D, fur))
    out.append(p(HEAD_SHADE, fur_shade, stroke=None))
    if old:  # grey cheek fur
        out.append(p('M 150 214 C 168 206, 190 196, 204 178 L 196 196 L 212 186 L 198 204 '
                     'C 186 212, 166 218, 150 220 Z', '#d6cfc1', sw=3.5))
    out.append(p(FACE_D, face))
    out.append(p('M 142 150 C 134 164, 128 176, 118 186', 'none', sw=3.5))
    # nostrils
    out.append(ell(38, 157, 4.5, 3.2, '#3a1d0e', stroke=None, rot=-20))
    out.append(ell(55, 160, 4.5, 3.2, '#3a1d0e', stroke=None, rot=-10))
    if smudge:
        out.append(p('M 140 128 C 150 120, 162 126, 160 136 C 166 140, 158 150, 150 146 C 142 150, 134 140, 140 128 Z', smudge, stroke=None, extra='opacity="0.9"'))
    out.append(eyes(expr, '#d6cfc1' if old else None))
    out.append(mouth(expr))
    out.append(g(beanie(), 'translate(0 -12)') if hat == 'beanie' else bucket_hat() if hat == 'bucket' else hat or '')
    return ''.join(out)


def svg(w, h, body, bg=None):
    b = f'<rect width="{w}" height="{h}" fill="{bg}"/>' if bg else ''
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{b}{body}</svg>'


# ── spray can (upright, sized for the prop quad) ─────────────────────────
def spray_can(w, h, body='#e23b3b', label='#ffd23f', cap='#2b2b33', tag='#2ec4e6'):
    # can drawn in a 100x140 box, then scaled into w x h
    s = []
    s.append(p('M 22 34 L 78 34 L 78 128 C 78 136, 22 136, 22 128 Z', body))
    s.append(p('M 62 36 L 76 36 L 76 128 C 72 132, 66 133, 62 133 Z', '#00000033', stroke=None))
    s.append(p('M 22 60 L 78 60 L 78 102 L 22 102 Z', label, sw=4))
    s.append(p('M 32 90 C 40 70, 52 96, 60 74 C 64 66, 70 70, 68 80', 'none', stroke=tag, sw=6))
    s.append(p('M 28 34 C 30 18, 70 18, 72 34 Z', '#cfd3d8'))
    s.append(p('M 40 20 L 60 20 L 60 10 L 40 10 Z', cap, sw=4))
    s.append(p('M 60 13 L 68 13', 'none', sw=4))
    s.append(p('M 30 128 C 40 131, 60 131, 70 128', 'none', stroke='#ffffff88', sw=3))
    return g(''.join(s), f'scale({w/100} {h/140})')
