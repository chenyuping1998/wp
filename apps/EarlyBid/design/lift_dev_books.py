#!/usr/bin/env python3
"""Fill src/dev/devBooks.json (the ?mock=1 server's books) from the maths worker's playtest stub.

    python3 design/lift_dev_books.py [path/to/earlybid-playtest]

Real books only, taken by SCENARIO NAME: the ids change with every full run, the names do not.
Keys: `<scenario>` from the main game (or, for shapes only a bought mode has, from that mode), `<mode>.<scenario>`
for every mode, and `mode_<mode>` = everything that mode has, which is what a buy or a switch plays when no book is forced.
"""
import json
import sys
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
SRC = Path(sys.argv[1] if len(sys.argv) > 1 else '/Users/stone/stake-engine/dist/earlybid-playtest')
OUT = APP / 'src/dev/devBooks.json'

text = (SRC / 'stub-data.js').read_text()
start = text.index('window.__STUB_DATA__=') + len('window.__STUB_DATA__=')
data, _ = json.JSONDecoder().raw_decode(text[start:])
scenarios = json.loads((SRC / 'scenarios.json').read_text())


def book_of(mode, book_id):
    book = data[mode.upper()]['books'][str(book_id)]
    if isinstance(book, dict):
        state = book.get('state') or book.get('events')
        payout = book.get('payoutMultiplier')
    else:
        state, payout = book, None
    if payout is None:
        payout = next(e['amount'] for e in reversed(state) if e['type'] == 'finalWin')
    return {'id': book_id, 'payoutMultiplier': payout, 'state': state}


out, missing = {}, []
for mode, found in scenarios.items():
    for name, entry in found.items():
        if entry.get('id') is None:
            missing.append(f'{mode}.{name}')
            continue
        book = book_of(mode, entry['id'])
        out[f'{mode}.{name}'] = [book]
        out.setdefault(name, [book])
        out.setdefault(f'mode_{mode}', []).append(book)
OUT.write_text(json.dumps(out, separators=(',', ':')))
print(f'{len(out)} keys, {OUT.stat().st_size // 1024} KB; missing from this maths run: {", ".join(missing) or "none"}')
