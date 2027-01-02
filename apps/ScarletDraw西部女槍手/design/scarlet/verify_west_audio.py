"""Checks static/assets/audio/west: every cue and line there, credited, mastered, heard on a phone, seamless where it loops.

    python -X utf8 design/scarlet/verify_west_audio.py [--table]

The loops' beats, the files' hashes, peaks, the energy over 1 kHz of the cues that matter and the 8 MB budget. A few seconds.
"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import soundfile as sf
from scipy import signal

from build_west_audio import BEATS, CUES, IMPORTANT, LIB, LOOPS, MUSIC, OUTPUT, SOURCE, SR, digest
from build_west_voices import LINES

LIMIT = 8_000_000
db = lambda v: round(float(20 * np.log10(max(float(v), 1e-10))), 2)


def measure(path, loop):
    x, rate = sf.read(path, dtype='float32', always_2d=True)
    f, p = signal.welch(x, fs=rate, axis=0, nperseg=min(4096, len(x)))
    hi = signal.sosfilt(signal.butter(4, 1000, fs=rate, btype='highpass', output='sos'), x, axis=0)
    n = min(round(.3 * rate), len(x))
    total = np.concatenate(([0.], np.cumsum(np.mean(hi ** 2, axis=1))))
    return {'rate': rate, 'frames': len(x), 'seconds': round(len(x) / rate, 3), 'peak': db(np.abs(signal.resample_poly(x, 4, 1, axis=0)).max()),
            'rms': db(np.sqrt(np.mean(x * x))), 'over1k': round(100 * float(p[f >= 1000].sum() / p.sum()), 1), 'phone': db(np.sqrt(((total[n:] - total[:-n]) / n).max())),
            'seam': round(float(np.abs(x[-1] - x[0]).max()), 4) if loop else None,
            'step': float(np.quantile(np.abs(np.diff(x[:rate], axis=0)), .99)), 'tail': db(np.abs(x[-180:]).max())}


def main():
    errors = []
    manifest = json.loads((SOURCE / 'manifest.json').read_text('utf-8'))['cues']
    voices = {}
    for who in LINES:
        voices |= json.loads((SOURCE / f'dialogue/{who}.json').read_text('utf-8'))
    wanted_lines = {f'voice_{use}_{who}' for who, lines in LINES.items() for use in lines}
    if set(manifest) != {*CUES, *MUSIC}:
        errors.append(f'manifest and cue list differ: {sorted(set(manifest) ^ {*CUES, *MUSIC})}')
    if set(voices) != wanted_lines:
        errors.append(f'lines missing: {sorted(wanted_lines - set(voices))}')
    there = {p.stem for p in OUTPUT.glob('*') if p.is_file()}
    if there != set(manifest) | wanted_lines:
        errors.append(f'files and cues differ: {sorted(there ^ (set(manifest) | wanted_lines))}')
    sources = {s['id']: s for s in json.loads((SOURCE / 'SOURCES.json').read_text('utf-8'))}
    for key, s in sources.items():
        if s['license'] not in ('CC0-1.0', 'LuminaOGAL-1.0', 'own work'):
            errors.append(f'{key}: license {s["license"]}')
        if s['license'] != 'own work' and (not s['source_url'] or digest(LIB / s['reference']) != s['sha256']):
            errors.append(f'{key}: source changed or uncredited')
    credited = {(r['output_filename'], r['source_id']) for r in json.loads((SOURCE / 'LICENSES.json').read_text('utf-8'))}
    for name, item in manifest.items():
        for key in item['sources']:
            if key not in sources or (item['file'], key) not in credited:
                errors.append(f'{name}: {key} not credited')
    jobs = {**{n: manifest[n]['sha256'] for n in manifest}, **{n: voices[n]['sha256'] for n in voices}}
    with ThreadPoolExecutor(6) as pool:
        rows = dict(zip(jobs, pool.map(lambda n: measure(OUTPUT / f'{n}.ogg', n in LOOPS or n in MUSIC), jobs)))
    for name, m in rows.items():
        if digest(OUTPUT / f'{name}.ogg') != jobs[name]:
            errors.append(f'{name}: not the file that was built')
        if m['rate'] != SR or m['peak'] > -1 or m['rms'] < (-30 if name in voices else -55):
            errors.append(f'{name}: rate or level {m}')
        if name in IMPORTANT and (m['over1k'] < 9 or m['phone'] < -33):
            errors.append(f'{name}: too little over 1 kHz for a phone: {m["over1k"]}%, {m["phone"]} dB')
        if m['seam'] is not None and m['seam'] > max(.015, m['step'] * 3):
            errors.append(f'{name}: the loop clicks ({m["seam"]})')
        if m['seam'] is None and m['tail'] > -31:
            errors.append(f'{name}: cut off ({m["tail"]} dB)')
        if name in MUSIC and m['frames'] != round(SR * BEATS[name] * 60 / MUSIC[name]):
            errors.append(f'{name}: off the beat grid')
    size = sum(p.stat().st_size for p in OUTPUT.glob('*.ogg'))
    if size > LIMIT:
        errors.append(f'{size / 1e6:.2f} MB is over budget')
    if '--table' in sys.argv:
        for name, m in rows.items():
            print(f"{name:24}{m['seconds']:7}s peak {m['peak']:6} rms {m['rms']:6} >1k {m['over1k']:5}% phone {m['phone']:6}")
    print('\n'.join(errors) or f'west audio: {len(rows)} files, {size / 1e6:.2f} MB, all checks passed')
    return bool(errors)


if __name__ == '__main__':
    sys.exit(main())
