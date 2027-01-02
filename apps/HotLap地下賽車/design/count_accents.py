"""Regenerate src/game/countAccents.ts from the Count's Spine clips (2026-12-12).

    python design/count_accents.py

A move's accent is the end time of the key segment where the summed bone speed (rotation deg/s plus half the
translation px/s) peaks, ignoring the first .15 s (mix-in) and the last 20% (settle).
"""
import io, json, math
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
d = json.loads((ROOT / 'static/assets/spines/fangCount/fangCount.json').read_text(encoding='utf-8'))
out = {}
for n, a in d['animations'].items():
    events, dur = {}, 0
    for tl in a.get('bones', {}).values():
        for kind in ('rotate', 'translate'):
            keys = tl.get(kind, [])
            for i in range(1, len(keys)):
                t0, t1 = keys[i - 1].get('time', 0), keys[i].get('time', 0)
                dur = max(dur, t1)
                if t1 <= t0:
                    continue
                if kind == 'rotate':
                    v = abs(keys[i].get('value', 0) - keys[i - 1].get('value', 0)) / (t1 - t0)
                else:
                    v = math.hypot(keys[i].get('x', 0) - keys[i - 1].get('x', 0), keys[i].get('y', 0) - keys[i - 1].get('y', 0)) / (t1 - t0) * 0.5
                events[round(t1, 2)] = events.get(round(t1, 2), 0) + v
    ev = {k: v for k, v in events.items() if 0.15 <= k <= dur * 0.8}
    if ev:
        out[n] = round(max(ev, key=ev.get), 2)
# authored beats win over the measured peak where the fastest bone is not the hit (2026-12-12): the hands meeting, the
# goblet at the top, the whirl landing, the bottom of the bow
OVERRIDE = {'steeple': 0.3, 'toastMoon': 0.36, 'capeSwirl': 0.6, 'draculaBow': 0.5, 'waltz': 0, 'nailBuff': 1.7, 'sniffAir': 1.0}
out.update({k: v for k, v in OVERRIDE.items() if k in out})
body = ',\n'.join(f'\t{k}: {v}' for k, v in sorted(out.items()))
head = (ROOT / 'src/game/countAccents.ts').read_text(encoding='utf-8').split('export const')[0]
(ROOT / 'src/game/countAccents.ts').write_text(head + f'export const COUNT_ACCENT: Record<string, number> = {{\n{body},\n}};\n', encoding='utf-8')
print(len(out), 'accents')
