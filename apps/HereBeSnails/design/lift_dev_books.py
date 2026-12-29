#!/usr/bin/env python3
"""Fill src/dev/devBooks.json (the ?mock=1 server's books) from the maths' playtest stub.

    python3 design/lift_dev_books.py [folder with stub-data.js and scenarios.json]

Real books only, taken by SCENARIO NAME: the ids change with every full run, the names do not.
Keys: `<scenario>` from the main game (or, for shapes only a bought mode has, from that mode), `<mode>.<scenario>`
for every mode, and `mode_<mode>` = everything that mode has, which is what a buy or a switch plays when no book is forced.
"""
import json
import sys
from pathlib import Path

from game_settings import APP, PLAYTEST

SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else PLAYTEST
OUT = APP / 'src/dev/devBooks.json'

text = (SRC / 'stub-data.js').read_text()
start = text.index('window.__STUB_DATA__=') + len('window.__STUB_DATA__=')
data, _ = json.JSONDecoder().raw_decode(text[start:])
scenarios = json.loads((SRC / 'scenarios.json').read_text())


def book_of(mode, book_id):
    book = data[mode.upper()]['books'][str(book_id)]
    return {'id': book_id, 'payoutMultiplier': book['payoutMultiplier'], 'state': book['events']}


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
