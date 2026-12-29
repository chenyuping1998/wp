#!/usr/bin/env python3
"""<folder>/<lang>.json -> src/game/snailCopy.json  ({lang: {key: text}}).

    python3 design/sync_copy.py <folder with en.json, de.json, ...>

The folder's en.json is the key list. FAILs when a language misses a key, has one too many, or loses a {placeholder},
a paragraph or a product name.
Without a folder it checks the table that is in the game: its languages against its own English.
"""
import json, re, sys
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / 'src/game/snailCopy.json'

if len(sys.argv) > 1:
    copy = {f.stem: json.loads(f.read_text()) for f in sorted(Path(sys.argv[1]).glob('*.json'))}
else:
    copy = json.loads(OUT.read_text())
en = copy['en']
holes = lambda text: sorted(re.findall(r'\{\w+\}', text))
problems = []
for lang, table in copy.items():
    problems += [f'{lang}: missing {key}' for key in en.keys() - table.keys()]
    problems += [f'{lang}: unknown {key}' for key in table.keys() - en.keys()]
    problems += [f'{lang}: {key} placeholders {holes(table[key])} != {holes(en[key])}' for key in en.keys() & table.keys() if holes(en[key]) != holes(table[key])]
# a rule is one paragraph a line, and a product name is English everywhere
NAMES = ('WILD', 'HEAD COUNT', 'GILT TRIP', 'ROYAL')
for lang, table in copy.items():
    for key in en.keys() & table.keys():
        if table[key].count('\n') != en[key].count('\n'):
            problems.append(f'{lang}: {key} has {table[key].count(chr(10)) + 1} paragraphs, English {en[key].count(chr(10)) + 1}')
        problems += [f'{lang}: {key} lost the name {name}' for name in NAMES if name in en[key] and name not in table[key]]
if problems:
    print('\n'.join(problems))
    sys.exit(1)
if len(sys.argv) > 1:
    OUT.write_text(json.dumps(copy, ensure_ascii=False, indent='\t') + '\n')
print(f'{len(copy)} languages x {len(en)} texts' + (' written' if len(sys.argv) > 1 else ' OK'))
