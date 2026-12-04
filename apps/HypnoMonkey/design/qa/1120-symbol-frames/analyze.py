# Copied unchanged from Pickle Panic design/qa/1119-symbol-frames/analyze.py (2026-11-20): reads film.mjs report.json drawLog.
# Act analysis of a film.mjs report.json drawLog ([ms from spin, tick, object id, symbol, file, x, y] per texture
# change or disappearance). One act can span two display objects: the cell moves between the masked board layer and
# the lifted / win layer mid-act (new component instance, same act clock). A fragment that ends ('gone') on tick k
# is joined to a fragment of the same symbol that starts on tick k or k+1, nearest on screen, continuing the
# drawing order. (Positions alone do not identify a cell: wins zoom the board, most visibly in portrait.)
# Every joined act must show 2,3,4,5,6,7 in order. Prints holds in rendered frames and in ms per drawing.
import json, sys, re
for path in sys.argv[1:]:
    r = json.load(open(path)); log = r.get('drawLog', [])
    frags, cur = [], {}
    for t, tick, oid, n, f, x, y in log:
        m = re.search(r'_f(\d)\.webp', f)
        fr = cur.get(oid)
        if m:
            d = int(m.group(1))
            if fr is None:
                fr = cur[oid] = {'n': n, 'oid': oid, 'start_tick': tick, 'start_ms': t, 'x': x, 'y': y, 'seq': [], 'ticks': [], 'ms': []}
            if fr['seq'] and fr['seq'][-1] == d:
                continue
            if fr['seq']:
                fr['frames'] = None
            fr['seq'].append(d); fr['ticks'].append(tick); fr['ms'].append(t)
        else:
            if fr is not None:
                fr['end_tick'], fr['end_ms'] = tick, t
                frags.append(cur.pop(oid))
    for fr in cur.values():
        fr['end_tick'], fr['end_ms'], fr['open'] = None, None, True
        frags.append(fr)
    frags.sort(key=lambda f: f['start_tick'])
    used, acts = set(), []
    for i, f in enumerate(frags):
        if i in used: continue
        chain = [f]; used.add(i)
        while chain[-1].get('end_tick') is not None:
            last = chain[-1]; best = None
            for j, g in enumerate(frags):
                if j in used or g['n'] != last['n']: continue
                if 0 <= g['start_tick'] - last['end_tick'] <= 1 and g['seq'][0] in (last['seq'][-1], last['seq'][-1] + 1):
                    dist = abs(g['x'] - last['x']) + abs(g['y'] - last['y'])
                    if best is None or dist < best[0]: best = (dist, j)
            if not best: break
            used.add(best[1]); chain.append(frags[best[1]])
        seq, ticks, ms = [], [], []
        for k, g in enumerate(chain):
            for d, tk, m in zip(g['seq'], g['ticks'], g['ms']):
                if seq and seq[-1] == d: continue
                seq.append(d); ticks.append(tk); ms.append(m)
        end_tick, end_ms = chain[-1].get('end_tick'), chain[-1].get('end_ms')
        frames = [b - a for a, b in zip(ticks, ticks[1:] + [end_tick])] if end_tick is not None else None
        hold_ms = [round(b - a) for a, b in zip(ms, ms[1:] + [end_ms])] if end_ms is not None else None
        acts.append({'n': f['n'], 'start_ms': f['start_ms'], 'seq': ''.join(map(str, seq)), 'objects': len(chain), 'frames': frames, 'ms': hold_ms, 'open': end_tick is None})
    full = [a for a in acts if a['seq'] == '234567']
    stalled = [a for a in acts if a['seq'] != '234567' and a['ms'] and max(a['ms']) > 200 and a['seq'][0] == '2']
    other = [a for a in acts if a not in full and a not in stalled]
    print(path, 'acts', len(acts), 'complete 2..7:', len(full), '| cut short after a >200 ms frame (capture stall):', len(stalled), '| other:', len(other))
    for a in acts:
        print('  ', a['n'], a['start_ms'], a['seq'], 'objects', a['objects'], 'frames', a['frames'], 'ms', a['ms'], 'OPEN (log ended)' if a['open'] else '')
