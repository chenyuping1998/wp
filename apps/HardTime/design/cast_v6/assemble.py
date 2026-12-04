"""rig.base.json + motions.py clips -> out/<who>/rig.json (finalize.mjs installs)."""
import json, sys
from pathlib import Path
D = Path(__file__).resolve().parent
sys.path.insert(0, str(D))
import motions

for who in sys.argv[1:] or ['prisoner', 'warden']:
  rig = json.loads((D / 'out' / who / 'rig.base.json').read_text())
  rig['animations'] = {}
  for make in motions.CLIPS[who]:
    c = make(who)
    # knee targets ride half the hips' travel (build_v6.py: legs)
    for ch in ('x', 'y'):
      if ('hip', ch) in c.tracks:
        half = [tuple((p[0], p[1] * 0.5) for p in seg) for seg in c.tracks[('hip', ch)]]
        for s in 'LR':
          c.tracks[('kneeTgt' + s, ch)] = half
    rig['animations'][c.name] = c.to_spine()
  reactions = motions.REACTIONS[who]
  rig['cast'].update({
    'idle': 'idle', 'layering': 'overlay', 'mix': {'in': 0.12, 'out': 0.25},
    'reactions': reactions,
    'ship': ['idle', *sorted(set(reactions.values()))], 'speed': {},
    'blink': 'blink',
  })
  (D / 'out' / who / 'rig.json').write_text(json.dumps(rig))
  print(who, list(rig['animations']))
