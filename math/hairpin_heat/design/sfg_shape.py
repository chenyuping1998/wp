"""Super free game by number of SLASH SPINs: raw count, natural mean, published share and mean.

    /Applications/anaconda3/bin/python3 design/sfg_shape.py [mode]
"""
import csv, json, os, subprocess, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__)); PUB = os.path.join(HERE, '..', 'library', 'publish_files')
mode = sys.argv[1] if len(sys.argv) > 1 else 'super_bonus'
w = {int(r[0]): int(r[1]) for r in csv.reader(open(os.path.join(PUB, f'lookUpTable_{mode}_0.csv')))}
p = subprocess.Popen(['zstd', '-dc', os.path.join(PUB, f'books_{mode}.jsonl.zst')], stdout=subprocess.PIPE)
cell = collections.defaultdict(lambda: [0, 0.0, 0, 0.0, 1e9, 0.0, []])
for line in p.stdout:
    b = json.loads(line); ev = b['events']
    if not any(e['type'] == 'freeSpinTrigger' and e['bonusType'] == 'SFG' for e in ev): continue
    n = sum(1 for e in ev if e['type'] == 'duelSpin'); pay = b['payoutMultiplier'] / 100; c = cell[n]
    c[0] += 1; c[1] += pay; c[2] += w[b['id']]; c[3] += pay * w[b['id']]; c[4] = min(c[4], pay); c[5] = max(c[5], pay); c[6].append(pay)
tot = sum(c[2] for c in cell.values()); n_all = sum(c[0] for c in cell.values())
print(mode, 'SFG books', n_all)
print('slash  raw%   raw mean   median   min     max     pub%   pub mean')
for n in sorted(cell):
    c = cell[n]; c[6].sort()
    print(f'{n:3d}  {100 * c[0] / n_all:6.1f} {c[1] / c[0]:9.1f} {c[6][len(c[6]) // 2]:8.1f} {c[4]:7.1f} {c[5]:8.0f} {100 * c[2] / tot:6.1f} {c[3] / max(c[2], 1):9.1f}')
