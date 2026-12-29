#!/usr/bin/env python3
"""Finish step after spine-motion-kit (Starboard Sweetheart 12-04 → Fishnet Fatale 12-13) — rerun by rig.sh on every build.

Only the idle is used in the game (every one-shot move is hand-drawn frame by frame), so only the idle is finished:
  1. arms ride the chest (IK 'arm-front' and 'arm-back' mix 0, drawn pose; finish.json "ikOff" picks which). The kit pins the hands while the
     chest counter-sways, so the IK turned the upper arms against the body and opened the shoulder every breath
     (Delft 11-26, Tunnel Teller 11-28, Starboard 12-04 — same fix). Both drawn hands rest on the body or beside the face.
  2. optional <who>/finish.json {"idle": {"scale": {"<bone>": {"rotate": k, "translatey": k, "scalex": k, ...}}}}:
     multiplies the idle's own keys of that bone (angle, offset, scale deviation from 1; "translate" / "scale" = both
     axes) — keeps the idle gentle where a seam would travel too far or a straight leg would snap its IK.
  python3 tools/finish_rig.py <rig.json> [<motion.params.json>]
"""
import json, sys
from pathlib import Path
p = Path(sys.argv[1])
d = json.load(open(p))
idle = d['animations']['idle']
fin = p.parent.parent / 'finish.json'
cfg = json.load(open(fin)).get('idle', {}) if fin.exists() else {}
# ikOff: which arm IKs ride the chest (default both). A hand drawn resting on the HIP (below the waist cut) keeps its
# IK so it stays on the hip while the chest counter-sways (Fishnet headliner 12-13: riding the chest it slid 4 px).
ik_off = cfg.get('ikOff', ['arm-front', 'arm-back'])
for ik, bone in (('arm-front', 'ik-fist-front'), ('arm-back', 'ik-fist-back')):
    if ik not in ik_off:
        continue
    idle.setdefault('ik', {})[ik] = [{'mix': 0}]
    idle.get('bones', {}).pop(bone, None)
done = [f'IK off: {", ".join(ik_off) or "none"}']
if cfg:
    for bone, ks in cfg.get('scale', {}).items():
        tl = idle.get('bones', {}).get(bone, {})
        for want, k in ks.items():
            # Spine 4.3 splits channels (translatex / translatey / scalex ...); "translate" / "scale" mean both axes
            chans = [c for c in tl if c == want or (want in ('translate', 'scale') and c.startswith(want))]
            for ch in chans:
                base = 1.0 if ch.startswith('scale') else 0.0
                for key in tl[ch]:
                    for f in ('value', 'x', 'y'):
                        if f in key:
                            key[f] = base + (key[f] - base) * k
                    cv = key.get('curve')
                    if isinstance(cv, list):          # [cx1, cy1, cx2, cy2] per value: scale the value handles
                        for i in range(1, len(cv), 2):
                            cv[i] = base + (cv[i] - base) * k
                done.append(f'{bone}.{ch}×{k}')
# 3. other clips: finish.json "<anim>": {"keepSlots": [slot, ...], "dropEvents": [name, ...],
#    "dropBones": {bone: [channel prefix, ...]}} -- keepSlots removes the clip's attachment keys of those slots so the
#    setup attachment stays on (Fishnet headliner 12-13: the coordinator keeps the plume headdress ON through
#    win_big / win_big_loop / win_big_end; the kit's hat-raise hid it at 0.42 s and put it back at 0.45 s)
allcfg = json.load(open(fin)) if fin.exists() else {}
for an, acfg in allcfg.items():
    if an in ('idle',) or an.startswith('_') or an not in d['animations']:
        continue
    A_ = d['animations'][an]
    for sl in acfg.get('keepSlots', []):
        st = A_.get('slots', {}).get(sl, {})
        if st.pop('attachment', None) is not None:
            done.append(f'{an}: {sl} stays on')
        if sl in A_.get('slots', {}) and not A_['slots'][sl]:
            A_['slots'].pop(sl)
    if acfg.get('dropEvents'):
        ev = A_.get('events', [])
        A_['events'] = [e for e in ev if e.get('name') not in acfg['dropEvents']]
        if not A_['events']:
            A_.pop('events')
        done.append(f'{an}: events dropped {",".join(acfg["dropEvents"])}')
    for bone, prefs in acfg.get('dropBones', {}).items():
        tl = A_.get('bones', {}).get(bone, {})
        for ch in [c for c in tl if any(c.startswith(pf) for pf in prefs)]:
            tl.pop(ch); done.append(f'{an}: {bone}.{ch} dropped')
json.dump(d, open(p, 'w'), indent=1)
print('finished', p.name, ':', '; '.join(done))
