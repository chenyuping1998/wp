#!/usr/bin/env python3
"""design/release.json -> static/build-version.txt: the game, the day, which front and which maths, and what is new in it.

    python3 design/stamp_version.py           write it (design/ship.sh does, before the build)
    python3 design/stamp_version.py --check   FAIL when the file names another front or maths than release.json
"""
import json
import sys
from datetime import date

from game_settings import APP, NAME

release = json.loads((APP / 'design/release.json').read_text(encoding='utf-8'))
front, math, what = release['front'], release['math'], release['what'].strip()
if not (isinstance(front, int) and isinstance(math, int) and front > 0 and math > 0 and what):
    raise SystemExit('FAIL: release.json wants whole numbers for front and math, and a line on what is new')
said = f' front v{front}, math v{math}: {what}'
target = APP / 'static/build-version.txt'
if '--check' in sys.argv:
    now = target.read_text(encoding='utf-8').strip()
    if not (now.startswith(NAME + ' ') and now.endswith(said)):
        raise SystemExit(f'FAIL: build-version.txt says "{now[:80]}", release.json "{said.strip()[:80]}"')
    print('OK: ' + now[:100])
else:
    target.write_text(f'{NAME} {date.today().isoformat()}{said}\n', encoding='utf-8')
    print('written: ' + target.read_text(encoding='utf-8').strip()[:100])
