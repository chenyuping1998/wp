#!/usr/bin/env python3
"""Before/after beats from timeline_cdp.mjs runs (seconds after the spin press)."""
import re, sys, pathlib
HERE = pathlib.Path(__file__).parent
def rows(path):
    out = []
    for line in path.read_text().splitlines()[1:]:
        m = re.match(r'\s*(-?\d+\.\d+)\s+(.*)', line)
        if m: out.append((float(m.group(1)), m.group(2)))
    return out
def first(rs, pat):
    for t, s in rs:
        if re.search(pat, s): return t
def last(rs, pat):
    v = None
    for t, s in rs:
        if re.search(pat, s): v = t
    return v
def count(rs, pat): return sum(1 for _, s in rs if re.search(pat, s))
def beats(book, rs):
    b = {}
    b['first win frame'] = first(rs, r'^scatterWinsShow \(await\)')
    b['watch strike / x100 hit'] = first(rs, r'sfx_wild_explode|gazeBeam')
    b['settlement starts'] = first(rs, r'^hypnoThrow \(await\)')
    b['settlement len'] = (lambda m: float(m.group(1)) if m else None)(next((re.search(r'hypnoThrow done (\d+\.\d+)', s) for _, s in rs if 'hypnoThrow done' in s), None))
    b['FG plaque in'] = first(rs, r'^freeSpinIntroShow')
    b['portal'] = first(rs, r'^transition portal')
    b['first FG spin'] = first(rs, r'^freeSpinCounterUpdate') and next((t for t, s in rs if s.startswith('stopButtonEnable') and t > (first(rs, r'^transition portal') or 0)), None)
    b['big-win plaques'] = count(rs, r'^winUpdate \(await\)')
    b['FG end plaque'] = first(rs, r'^freeSpinOutroShow')
    b['round over (spin back)'] = last(rs, r'^stopButtonEnable')
    return {k: v for k, v in b.items() if v not in (None, 0) or k == 'big-win plaques'}
books = sorted({p.name for p in (HERE / 'before').glob('*.txt')} & {p.name for p in (HERE / 'after').glob('*.txt')})
lines = []
for name in books:
    a, b = beats(name, rows(HERE / 'before' / name)), beats(name, rows(HERE / 'after' / name))
    lines.append(f'\n{name[:-4]}')
    for k in dict.fromkeys(list(a) + list(b)):
        fa, fb = a.get(k), b.get(k)
        fmt = lambda v: '-' if v is None else (f'{v}' if isinstance(v, int) else f'{v:.2f}')
        lines.append(f'  {k:26s} {fmt(fa):>8s} -> {fmt(fb):>8s}')
print('\n'.join(lines))
(HERE / 'compare.txt').write_text('\n'.join(lines) + '\n')
