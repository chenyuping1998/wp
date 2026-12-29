"""Per-frame notes for the hands-and-face redraw: the key drawings' wording from the 12-09 prompts (DRAWING 2-7),
with every body / leg / cap-bounce phrase taken out (the body is the rig's own and does not move); the in-betweens
copy reference image 2."""
import os, re
UP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORDER = ['m_r_f2', 'f2', 'm_f2_f3', 'f3', 'm_f3_f4', 'f4', 'm_f4_f5', 'f5', 'm_f5_f6', 'f6', 'm_f6_f7', 'f7', 'm_f7_r']
DROP = [r'knees? [^,;.]*', r'legs? straight', r'chest and belly pushed forward', r'leaning toward the viewer\'s left',
        r'upright', r'(?:the )?cap or bandana bounced up', r'the cap tipping back', r'bandana bounced', r'body [^,;.]*']


def drawings(who, sheet):
    act = [p for p in open(os.path.join(UP, 'prompts', f'{who}-{sheet}-1to4.txt')).read().split('\n\n') if p.startswith('ACTION')][0]
    out = {}
    for m in re.finditer(r'DRAWING (\d)( \([^)]*\))?: (.*?)(?= DRAWING \d|$)', act, re.S):
        t = m.group(3).strip()
        for d in DROP:
            t = re.sub(d, '', t)
        t = re.sub(r' ?Drawings \d and \d alternate as a loop[^.]*\.', '', t)
        t = re.sub(r'\s*,\s*(,\s*)+', ', ', t)
        t = re.sub(r'(:|;)\s*,\s*', r'\1 ', t)
        t = re.sub(r',\s*([;.])', r'\1', t)
        t = re.sub(r'\s{2,}', ' ', t).strip(' ,;')
        out[int(m.group(1))] = t
    return out


def note(who, sheet, name):
    cap = ' The paper cap stays seated on top of his head.' if who == 'cook' else ' The bandana stays tied on her head.'
    D = drawings(who, sheet)
    if name.startswith('m_'):
        a, b = name[2:].split('_')
        fa = 'the rest pose' if a == 'r' else f'drawing {a[1:]} ({D[int(a[1:])].rstrip(".")})'
        fb = 'the rest pose' if b == 'r' else f'drawing {b[1:]} ({D[int(b[1:])].rstrip(".")})'
        return f'an in-between frame, halfway from {fa} to {fb}: copy the arm pose and the head of reference image 2 exactly.' + cap
    return D[int(name[1:])].rstrip('.') + '.' + cap


if __name__ == '__main__':
    import sys
    for who, sheet in [('cook', 'bigwin'), ('cook', 'trigger'), ('pepper', 'bigwin'), ('pepper', 'levelup')]:
        for n in ['f2', 'f3', 'f5', 'f6', 'f7', 'm_r_f2']:
            print(who, sheet, n, '::', note(who, sheet, n)[:400])
