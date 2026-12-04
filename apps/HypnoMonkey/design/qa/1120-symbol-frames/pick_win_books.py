# Hypno Monkey 11-20 phase 2: real published base books (upload/HypnoMonkey/math/books_base.jsonl.zst, read-only,
# streamed) for the win-act films: for each of H1-H5 one round whose FIRST win is that symbol (one symbol only, at most
# two tumbles, no feature), and one whose first win puts an H1 / H5 in the TOP row. -> picked_wins.json
import json, io
import zstandard as zstd
SRC = '/Users/stone/stake-engine/upload/HypnoMonkey/math/books_base.jsonl.zst'
want = {f'baseWinH{i}': None for i in range(1, 6)}; want.update({'baseWinTopH1': None, 'baseWinTopH5': None})
with open(SRC, 'rb') as fh:
    for line in io.TextIOWrapper(zstd.ZstdDecompressor().stream_reader(fh), encoding='utf-8'):
        b = json.loads(line); ev = b['events']; types = [e['type'] for e in ev]
        if 'freeSpinTrigger' in types or types.count('reveal') != 1 or types.count('tumbleBoard') > 2: continue
        wins = [e for e in ev if e['type'] == 'winInfo']
        if not wins: continue
        first = wins[0]['wins']
        syms = {w['symbol'] for w in first}
        if len(syms) != 1: continue
        s = next(iter(syms))
        if s not in ('H1', 'H2', 'H3', 'H4', 'H5'): continue
        k = f'baseWin{s}'
        if want.get(k) is None: want[k] = b
        top = any(p['row'] == 1 for w in first for p in w['positions'])
        if top and s in ('H1', 'H5') and want[f'baseWinTop{s}'] is None: want[f'baseWinTop{s}'] = b
        if all(v is not None for v in want.values()): break
out = {k: [{'id': b['id'], 'payoutMultiplier': b['payoutMultiplier'], 'state': b['events']}] for k, b in want.items() if b}
json.dump(out, open('picked_wins.json', 'w'))
for k, v in out.items():
    b = v[0]; print(k, b['id'], b['payoutMultiplier'], [e['type'] for e in b['state']])
print('missing', [k for k, v in want.items() if v is None])
