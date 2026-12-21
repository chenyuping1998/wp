"""Checks the v3 audio (design/build_fang_audio_v3.py): provenance, mastering, loops, phone audibility, budget."""
from pathlib import Path
import json, math, hashlib
import numpy as np
import soundfile as sf
from scipy import signal

ROOT = Path(__file__).resolve().parent; APP = ROOT.parent; SRC = ROOT / 'source/fang_audio_v3'
manifest = json.loads((SRC / 'manifest.json').read_text(encoding='utf-8'))
licenses = json.loads((SRC / 'LICENSES.json').read_text(encoding='utf-8'))
sources = {s['id']: s for s in json.loads((SRC / 'SOURCES.json').read_text(encoding='utf-8'))}
ALLOWED = {'CC0-1.0', 'LuminaOGAL-1.0'}
# one-shots a player must hear on a phone: >1 kHz band, loudest 300 ms (dBFS)
# reel_stop -35 since 2026-12-19: the user asked for a softer, quieter, lower wood thunk than the high coffin-lid click
PHONE_FLOOR = {'win_rollup': -34, 'reel_stop': -35, 'scatter': -24, 'win_': -26, 'bigwin_hit': -26, 'fg_trigger': -26, 'btn': -40, 'spin': -33, 'line_draw': -27}
errors, rows = [], []
licensed = {l['output_filename'] for l in licenses}
for l in licenses:
    if l['license'] not in ALLOWED: errors.append(f"{l['output_filename']}: license {l['license']}")
for k, s in sources.items():
    p = (SRC / 'raw' / s['file']).resolve()
    if not p.exists(): errors.append(f'source {k} missing'); continue
    if hashlib.sha256(p.read_bytes()).hexdigest() != s['sha256']: errors.append(f'source {k} hash')
for item in manifest:
    p = APP / 'static/assets/audio/fang3' / item['file']
    a, sr = sf.read(p, always_2d=True)
    tp = 20 * math.log10(max(float(np.abs(signal.resample_poly(a, 4, 1, axis=0)).max()), 1e-10))
    if sr != 44100 or tp > -1: errors.append(f"{p.name}: rate/peak {sr} {tp:.2f}")
    if hashlib.sha256(p.read_bytes()).hexdigest() != item['sha256']: errors.append(f'{p.name}: manifest hash')
    if 'fang3/' + p.name not in licensed: errors.append(f'{p.name}: no license rows')
    seam = float(np.abs(a[0] - a[-1]).max()); tail = float(np.abs(a[-round(.03 * sr):]).max())
    if item['loop'] and seam > .03: errors.append(f'{p.name}: loop seam {seam:.4f}')
    if not item['loop'] and tail > .01: errors.append(f'{p.name}: tail {tail:.4f}')
    hi = signal.sosfilt(signal.butter(4, 1000, fs=sr, btype='highpass', output='sos'), a.mean(1)); w = int(.3 * sr)
    c = np.concatenate([[0], np.cumsum(hi ** 2)]); e = (c[w:] - c[:-w]) / w if len(hi) > w else [np.mean(hi ** 2)]
    phone = 20 * math.log10(math.sqrt(max(e)) + 1e-12)
    floor = next((v for k, v in PHONE_FLOOR.items() if p.stem.startswith(k)), None)
    if floor is not None and not item['bgm'] and phone < floor: errors.append(f'{p.name}: phone band {phone:.1f} < {floor}')
    rows.append(dict(file=p.name, seconds=round(len(a) / sr, 3), true_peak=round(tp, 2), phone_db=round(phone, 1)))
total = sum(p.stat().st_size for p in (APP / 'static/assets/audio').rglob('*') if p.is_file())
if total > 10 * 1024 * 1024: errors.append(f'runtime audio budget {total}')
report = dict(passed=not errors, files=len(rows), total_runtime_bytes=total, errors=errors, rows=rows)
(SRC / 'verification.json').write_text(json.dumps(report, indent=1), encoding='utf-8')
print(json.dumps({k: report[k] for k in ['passed', 'files', 'total_runtime_bytes', 'errors']}, indent=1))
raise SystemExit(bool(errors))
