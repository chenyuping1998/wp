"""How long each cue takes to swell into its hit -> src/game/sfxAttack.ts.

Sound.svelte starts a cue that much earlier, so that its hit, not its first rustle, is on the beat and on the picture.
Measured from the shipped files: the first moment a 1.5 ms window reaches half of the loudest one in the first 0.3 s.
Only the cues in HITS, which are due ON something; a cue whose bang comes late on purpose (doors, flare, preview,
trigger_big, dawn) is placed by its caller, and what answers a press or a voice is not waited for.

PYTHONUTF8=1 python design/build_sfx_attack.py          write
PYTHONUTF8=1 python design/build_sfx_attack.py --check  fail when the files and the table disagree
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import imageio_ffmpeg
import numpy as np

APP = Path(__file__).resolve().parents[1]
SFX = APP / 'static/assets/audio/zombie_siege/sfx'
OUT = APP / 'src/game/sfxAttack.ts'
RATE = 48000
LEAST = 5  # ms: less is not heard
PREFIXES = ('act_', 'drop_', 'flare_', 'reel_', 'shot_', 'win_', 'wild_', 'zombie_', 'glass_')
HITS = ('board_number', 'count_tick', 'dawn_double', 'haul', 'land_note', 'line_fly', 'line_hit', 'line_win', 'mock', 'night_on',
        'plate_pop', 'scare', 'stab', 'stamp', 'tank_fire', 'trigger')


def attack(path):
    raw = subprocess.check_output([imageio_ffmpeg.get_ffmpeg_exe(), '-v', 'error', '-i', str(path), '-f', 'f32le', '-ar', str(RATE), '-ac', '1', '-'])
    x = np.frombuffer(raw, '<f4').astype(float)
    w = round(0.0015 * RATE)
    e = np.sqrt(np.convolve(x * x, np.ones(w) / w, 'same'))
    return round(float(np.argmax(e > 0.5 * e[:round(0.3 * RATE)].max())) / RATE * 1000)


def main():
    files = [f for f in sorted(SFX.iterdir()) if f.stem != 'reel_bed' and (f.stem in HITS or f.stem.startswith(PREFIXES))]
    with ThreadPoolExecutor(6) as pool:
        rows = [(f.stem, ms) for f, ms in zip(files, pool.map(attack, files)) if ms >= LEAST]
    text = ('// Written by design/build_sfx_attack.py from the sound files. Do not edit.\n'
            "import type { SfxName } from '../components/Sound.svelte';\n\n"
            '/** ms from the start of a cue to its hit */\n'
            'export const SFX_ATTACK_MS: Partial<Record<SfxName, number>> = {\n'
            + ''.join(f'\t{name}: {ms},\n' for name, ms in rows) + '};\n')
    if '--check' in sys.argv:
        if not OUT.exists() or OUT.read_text(encoding='utf-8') != text:
            print('FAIL: sfxAttack.ts is not what the sound files say; run design/build_sfx_attack.py')
            sys.exit(1)
        print(f'OK: {len(rows)} swelling cues, table matches {len(files)} files')
        return
    OUT.write_text(text, encoding='utf-8', newline='\n')
    print(len(rows), dict(rows))


if __name__ == '__main__':
    main()
