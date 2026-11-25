"""Round 7 (Stone 2026-11-20 「補第 7 輪」): the cheer's stand -> crouch (r -> c1) still drops in its last step, because
every in-between the generator drew stayed standing (FG head top 911, 902, 891 -> 750; MG 889, 897, 892, 866 -> 778).
Redraw the last quarter q_m_r_c1__c1 (between m_r_c1 and c1) HALF-CROUCHED, two candidates per cast, from the same
input sheets as round 6. Finalize: python3 finalize_round7.py <fg pick a|b> <mg pick a|b>."""
import json, shutil
from pathlib import Path
HERE = Path(__file__).resolve().parent
R6 = HERE.parent / 'art_request_1119f'
NOTE = ("\n\nIMPORTANT: an earlier attempt came back still standing as tall as the LEFT drawing, so the whole crouch happens "
        "in one jump to the RIGHT drawing. The new figure must be HALF-CROUCHED, clearly lower than the LEFT drawing and "
        "clearly higher than the RIGHT one: hips and belt lowered halfway down to where they are in the RIGHT drawing, "
        "knees bent halfway, the top of the head halfway between the two head tops, the chest leaning forward halfway, the "
        "gloves halfway down toward the hips. Same body size, same proportions; both feet stay planted exactly where they "
        "are in both drawings.\n")
for cast in ('fg', 'mg'):
    src = R6 / f'q_{cast}_cheer_rc1'; name = f'{cast}chrc1q_m_r_c1_c1'
    out = HERE / f'crouch_{cast}'; out.mkdir(exist_ok=True)
    shutil.copy(src / f'{name}-input.png', out / f'{name}-input.png')
    (out / f'{name}.txt').write_text((src / f'{name}.txt').read_text(encoding='utf-8').rstrip() + NOTE, encoding='utf-8')
    pj = json.load(open(src / 'pairs.json'))
    json.dump({'frames': pj['frames'], 'pairs': {name: pj['pairs'][name]}}, open(out / 'pairs.json', 'w'), indent=1)
    print(out.name, name)
