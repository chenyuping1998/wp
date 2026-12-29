#!/usr/bin/env python3
"""new-games/early-bid/i18n/<lang>.json -> src/game/swanCopy.json  ({lang: {key: text}}).

The copy worker owns the source files; nothing is typed into the game by hand. Run again after every change there.
FAILs when a language misses a key, has one too many, or loses a {placeholder}.
"""
import json, re, sys
from pathlib import Path

SOURCE = Path('/Users/stone/stake-engine/new-games/early-bid/i18n')
OUT = Path(__file__).resolve().parent.parent / 'src/game/swanCopy.json'

files = sorted(SOURCE.glob('*.json'))
copy = {f.stem: json.loads(f.read_text()) for f in files}
en = copy['en']
holes = lambda text: sorted(re.findall(r'\{\w+\}', text))
problems = []
for lang, table in copy.items():
    for key in en.keys() - table.keys():
        problems.append(f'{lang}: missing {key}')
    for key in table.keys() - en.keys():
        problems.append(f'{lang}: unknown {key}')
    for key in en.keys() & table.keys():
        if holes(en[key]) != holes(table[key]):
            problems.append(f'{lang}: {key} placeholders {holes(table[key])} != {holes(en[key])}')
if problems:
    print('\n'.join(problems))
    sys.exit(1)
OUT.write_text(json.dumps(copy, ensure_ascii=False, indent='\t', sort_keys=False) + '\n')
print(f'{len(copy)} languages x {len(en)} texts -> {OUT}')
