# Hypno Monkey 11-20: one table over every film report (out/*/report.json): Scatter landings the served books require
# (visible rows of each reveal + incoming tumble symbols that land in view) against complete joined S acts (analyze.py's
# joining: one act may span two display objects as the cell goes land -> static), ghosts, frame times, round end.
import json, glob, os, re, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
books = json.load(open('/Users/stone/stake-engine/wp-hypno/apps/HypnoMonkey/src/dev/devBooks.json'))
def expected_h(book, served):
    # every winning H1-H5 cell in the visible rows plays one win act
    by = {b['id']: b for b in books.get(book, [])}; n = 0
    for i in served:
        for e in by[i]['state']:
            if e['type'] == 'winInfo': n += sum(1 for w in e['wins'] if w['symbol'] in ('H1', 'H2', 'H3', 'H4', 'H5') for p in w['positions'] if 1 <= p['row'] <= 5)
    return n
def expected(book, served):
    by = {b['id']: b for b in books.get(book, [])}; n = 0
    for i in served:
        for e in by[i]['state']:
            if e['type'] == 'reveal': n += sum(1 for col in e['board'] for x in col[1:6] if x['name'] == 'S')
            if e['type'] == 'tumbleBoard': n += sum(1 for col in e['newSymbols'] for k, x in enumerate(col) if k >= 1 and x['name'] == 'S')
    return n
for path in sorted(glob.glob(f'{HERE}/out/*/report.json')):
    r = json.load(open(path)); tag = os.path.basename(os.path.dirname(path))
    out = subprocess.run(['/Applications/anaconda3/bin/python3', f'{HERE}/analyze.py', path], capture_output=True, text=True).stdout.splitlines()
    acts = [l.split() for l in out[1:]]
    end = r.get('endAtMs')
    land = [a for a in acts if a[0] == 'S' and (end is None or float(a[1]) < end)]
    served = (r.get('scatterLandings') or {}).get('booksServed', [])
    exp = expected(r['book'], served) if served else 0
    idle = r.get('strips', {})
    idle_s = ', '.join(f"{v['name']}:{v['drawingOrder']}({v['holdsRendered']})" for v in idle.values() if v.get('name'))
    hacts = [a for a in acts if a[0].startswith('H') and (end is None or float(a[1]) < end)]
    eh = expected_h(r['book'], served) if served else 0
    cut = [a for a in acts if a[2] != '234567' and not (a[0].startswith('H') and end is not None and float(a[1]) >= end)]
    steps = r.get('steps') or []
    def med(xs): xs = sorted(xs); return xs[len(xs) // 2] if xs else None
    hs = [x['markToTumbleMs'] for x in steps if 'H' in x['won']]; ls = [x['markToTumbleMs'] for x in steps if 'H' not in x['won']]
    print(f"{tag:26s} H_win_expected={eh} H_acts_complete={sum(1 for a in hacts if a[2] == '234567')}/{len(hacts)} cut={len(cut)} mesh_frames={r.get('meshFrames')} "
          f"steps(mark->tumble ms) premium med {med(hs)} n={len(hs)} | low-only med {med(ls)} n={len(ls)}")
    print(f"{tag:26s} round_done={r.get('roundCompleted')} books={served} S_expected={exp} S_acts_complete={sum(1 for a in land if a[2] == '234567')}/{len(land)} "
          f"all_acts_complete={sum(1 for a in acts if a[2] == '234567')}/{len(acts)} ghosts={r.get('ghostCount')} frame_ms med/p95/max={r.get('frameMsMedian')}/{r.get('frameMsP95')}/{r.get('frameMsMax')} >70ms={r.get('framesOver70')} turbo={r.get('turbo')}/{r.get('turboAtEnd')}"
          + (f"\n{'':26s} strips: {idle_s}" if idle_s else ''))
