# Hypno Monkey 11-20: pick real published base books (upload/HypnoMonkey/math/books_base.jsonl.zst, read-only, streamed)
# for the act films: a spin that pays NOTHING with a Scatter landing on the last two reels (visible rows 1-5) — the
# case where the next autoplay round follows the landing act most closely. Writes picked.json (the books themselves).
import json, sys, io
import zstandard as zstd
SRC = '/Users/stone/stake-engine/upload/HypnoMonkey/math/books_base.jsonl.zst'
want, out = 6, []
with open(SRC, 'rb') as fh:
    for line in io.TextIOWrapper(zstd.ZstdDecompressor().stream_reader(fh), encoding='utf-8'):
        b = json.loads(line)
        if b['payoutMultiplier'] != 0: continue
        rev = [e for e in b['events'] if e['type'] == 'reveal']
        if len(rev) != 1: continue
        board = rev[0]['board']
        late = [(r, row) for r in (4, 5) for row in range(1, 6) if board[r][row]['name'] == 'S']
        if late and not any(e['type'] in ('freeSpinTrigger',) for e in b['events']):
            out.append({'id': b['id'], 'payoutMultiplier': 0, 'state': b['events'], 'lateS': late})
            if len(out) >= want: break
json.dump(out, open('picked.json', 'w'))
print([(o['id'], o['lateS'], [e['type'] for e in o['state']]) for o in out])
