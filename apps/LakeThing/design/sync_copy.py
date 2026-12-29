#!/usr/bin/env python3
"""<folder>/<lang>.json -> src/game/lakeCopy.json  ({lang: {key: text}}).

    python3 design/sync_copy.py <folder with en.json, de.json, ...>

The folder's en.json is the key list. FAILs when a language misses a key, has one too many, or loses a {placeholder},
a paragraph or a product name.
Without a folder it checks the table that is in the game: its languages against its own English. Until the English is
final it is the only one (game/say.ts falls back to it); --release wants all sixteen.
"""
import json, re, sys
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / 'src/game/lakeCopy.json'

folders = [arg for arg in sys.argv[1:] if not arg.startswith('--')]
LANGS = ('ar', 'de', 'en', 'es', 'fi', 'fr', 'hi', 'id', 'ja', 'ko', 'pl', 'pt', 'ru', 'tr', 'vi', 'zh')

if folders:
    copy = {f.stem: json.loads(f.read_text()) for f in sorted(Path(folders[0]).glob('*.json'))}
else:
    copy = json.loads(OUT.read_text())
en = copy['en']
holes = lambda text: sorted(re.findall(r'\{\w+\}', text))
problems = [f'{lang}: not translated' for lang in LANGS if lang not in copy] if '--release' in sys.argv else []
for lang, table in copy.items():
    problems += [f'{lang}: missing {key}' for key in en.keys() - table.keys()]
    problems += [f'{lang}: unknown {key}' for key in table.keys() - en.keys()]
    problems += [f'{lang}: {key} placeholders {holes(table[key])} != {holes(en[key])}' for key in en.keys() & table.keys() if holes(en[key]) != holes(table[key])]
# a rule is one paragraph a line, and a product name is English everywhere
NAMES = ('WILD', 'LOOK AGAIN', 'LEAVE IT UP', 'TALLER THAN THE DOOR', 'NOTHING MISSING', 'THROUGH THE ROOF', 'TIP OUT THE BAG', 'GAP IN THE MIDDLE')
for lang, table in copy.items():
    for key in en.keys() & table.keys():
        if table[key].count('\n') != en[key].count('\n'):
            problems.append(f'{lang}: {key} has {table[key].count(chr(10)) + 1} paragraphs, English {en[key].count(chr(10)) + 1}')
        problems += [f'{lang}: {key} lost the name {name}' for name in NAMES if name in en[key] and name not in table[key]]
if problems:
    print('\n'.join(problems))
    sys.exit(1)
if folders:
    OUT.write_text(json.dumps(copy, ensure_ascii=False, indent='\t') + '\n')
print(f'{len(copy)} languages x {len(en)} texts' + (' written' if folders else ' OK'))
