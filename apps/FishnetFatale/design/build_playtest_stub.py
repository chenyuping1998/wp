#!/usr/bin/env python3
"""Fishnet Fatale playtest shell for the packaged-build probes (B16 phone memory, B17 bar audit, actlog), 2026-12-13.

    /Applications/anaconda3/bin/python3 design/build_playtest_stub.py [--out /Users/stone/stake-engine/dist/fishnetfatale-playtest]

Writes <out>/stub-data.js (a few hundred real published books, sampled per mode and per criteria) and copies the
generic fake RGS dist/yachtparty-playtest/stub.js to <out>/stub.js. The probes copy the UPLOAD frontend themselves
and only take these two files from here (--stub-from / --stub); <out>/site/ is the upload frontend with the two
script tags, for tools that need a served shell (actlog: python3 -m http.server -d <out>/site).

Memory: the books are streamed line by line and only the kept lines are parsed (the full-library stub builders of
the older games used up to 13 GB on this 8 GB Mac). NEVER SHIPPED: open with ?rgs_url=stub.local&sessionID=playtest.
"""
import argparse, io, json, random, re, shutil
from collections import defaultdict
from pathlib import Path

import zstandard

ROOT = Path('/Users/stone/stake-engine')
LIB = ROOT / 'math-sdk/games/fishnet_fatale/library/publish_files'
UPLOAD = ROOT / 'upload/FishnetFatale/frontend'
STUB_JS = ROOT / 'dist/yachtparty-playtest/stub.js'
CRITERIA = re.compile(r'"criteria":\s*"([^"]*)"')
# books kept per mode: base and ante play ordinary spins, the buys open a feature on every round
# 12-16: math v2 added ante_vip (VIP BOOTH 6x) and revue (SHOWSTOPPER 1,000x); without them the stub answered both with
# BASE books at 1x (DATA[mode] || DATA.BASE), and the 12-13 data still charged FRONT ROW at its v1 cost 1.25x
KEEP = {'base': 500, 'ante': 200, 'ante_vip': 200, 'matinee': 40, 'bonus': 40, 'super_bonus': 40, 'gala': 40, 'revue': 40}


def sample(mode, keep, rng):
    index = json.loads((LIB / 'index.json').read_text())
    entry = next(m for m in index['modes'] if m['name'] == mode)
    groups = defaultdict(list)  # criteria -> reservoir of raw lines
    seen = defaultdict(int)
    per_group = keep
    with open(LIB / entry['events'], 'rb') as f:
        for line in io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(f), encoding='utf-8'):
            m = CRITERIA.search(line, max(0, len(line) - 400))
            crit = m.group(1) if m else '?'
            seen[crit] += 1
            box = groups[crit]
            if len(box) < per_group:
                box.append(line)
            else:
                j = rng.randrange(seen[crit])
                if j < per_group:
                    box[j] = line
    total = sum(seen.values())
    # each criteria gets its share of `keep` by how common it is, at least 2 books (a rare wincap stays testable)
    books = {}
    for crit, box in groups.items():
        n = max(2, round(keep * seen[crit] / total))
        for line in box[:n]:
            b = json.loads(line)
            books[str(b['id'])] = {'payoutMultiplier': b['payoutMultiplier'], 'events': b['events']}
    print(f'{mode}: {total} books, criteria {dict(seen)} -> kept {len(books)}')
    return {'cost': entry['cost'], 'pool': [int(k) for k in books], 'books': books}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', type=Path, default=ROOT / 'dist/fishnetfatale-playtest')
    ap.add_argument('--seed', type=int, default=1213)
    a = ap.parse_args()
    rng = random.Random(a.seed)
    a.out.mkdir(parents=True, exist_ok=True)
    data = {mode.upper(): sample(mode, keep, rng) for mode, keep in KEEP.items()}
    with open(a.out / 'stub-data.js', 'w') as f:
        f.write('window.__STUB_DATA__=')
        json.dump(data, f, separators=(',', ':'))
        # the frontend sends lower-case modes, a replay URL upper-cases them: answer both
        f.write(';(function(d){for(var k in d)d[k.toLowerCase()]=d[k];})(window.__STUB_DATA__);\n')
    shutil.copyfile(STUB_JS, a.out / 'stub.js')
    site = a.out / 'site'
    if site.exists():
        shutil.rmtree(site)
    shutil.copytree(UPLOAD, site)
    for name in ('stub-data.js', 'stub.js'):
        shutil.copyfile(a.out / name, site / name)
    html = (site / 'index.html').read_text()
    tag = '<script src="./stub-data.js"></script><script src="./stub.js"></script>'
    (site / 'index.html').write_text(html.replace('<head>', '<head>' + tag, 1))
    print('wrote', a.out)


if __name__ == '__main__':
    main()
