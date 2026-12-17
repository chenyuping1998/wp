"""Presentation-only shared-Wild fixture, confined to build-playtest/.
The shipped build and published math books are never modified.
"""
from pathlib import Path
import json
import subprocess
import sys

app = Path(__file__).resolve().parents[1]
subprocess.run([sys.executable, str(app / 'design/prepare_local_review.py')], cwd=app, check=True)
sample = json.loads((app / 'design/win-performance-sample.json').read_text(encoding='utf-8'))
board = [[{'name': 'H4'}] + [{'name': name} for name in rows] + [{'name': 'H4'}] for rows in sample['board']]
wins = [{k: w[k] for k in ('symbol', 'kind', 'win', 'positions')} | {'meta': {'ways': w['ways'], 'globalMult': 1, 'winWithoutMult': w['win'], 'symbolMult': 0}} for w in sample['wins']]
book = {'id': 900003, 'payoutMultiplier': sample['amount'], 'events': [
    {'index': 0, 'type': 'reveal', 'board': board, 'paddingPositions': [0] * 5, 'gameType': 'basegame', 'anticipation': [0] * 5},
    {'index': 1, 'type': 'winInfo', 'totalWin': sample['amount'], 'wins': wins},
    {'index': 2, 'type': 'setWin', 'amount': sample['amount'], 'winLevel': 4},
    {'index': 3, 'type': 'setTotalWin', 'amount': sample['amount']},
    {'index': 4, 'type': 'finalWin', 'amount': sample['amount']},
]}
with (app / 'build-playtest/stub-data.js').open('a', encoding='utf-8') as stream:
    stream.write('\nwindow.__STUB_DATA__.BASE.books["900003"]=' + json.dumps(book, separators=(',', ':')) + ';\n')
print('Prepared local three-award/shared-Wild fixture: ?rgs_url=stub.local&sessionID=playtest&currency=USD&lang=en&forceBook=900003')
