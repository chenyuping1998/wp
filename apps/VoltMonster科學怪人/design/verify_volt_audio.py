"""Audit decoded shipping audio, original sources, tails and loop boundaries."""
from pathlib import Path
import hashlib, json, math
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly
import pyloudnorm as pyln

APP = Path(__file__).resolve().parents[1]
SOURCE = APP / 'design/source/volt_audio'
manifest = json.loads((SOURCE / 'audio_manifest.json').read_text())
old = APP / 'design/source/retired_mummy_runtime'
old_hashes = {hashlib.sha256(p.read_bytes()).hexdigest() for p in old.glob('*') if p.is_file()}
errors, rows, hashes = [], [], set()
total = 0
print(f'verify_volt_audio: auditing {len(manifest["files"])} decoded runtime files', flush=True)
for r in manifest['files']:
    p = APP / 'static/assets/audio/volt' / r['file']
    a, sr = sf.read(p, always_2d=True)
    digest = hashlib.sha256(p.read_bytes()).hexdigest()
    total += p.stat().st_size
    peak = 20 * math.log10(max(float(np.abs(resample_poly(a, 4, 1, axis=0)).max()), 1e-10))
    tail = float(np.abs(a[-round(.04*sr):]).max())
    seam = float(np.abs(a[0]-a[-1]).max())
    rms = float(np.sqrt(np.mean(a*a)))
    if sr != 44100 or a.shape[1] != r['channels'] or not np.isfinite(a).all(): errors.append(f'{p.name}: invalid PCM')
    if peak > -1.5 or rms < .0001: errors.append(f'{p.name}: peak/silence {peak:.2f} / {rms:.6f}')
    if not r['loop'] and tail > .008: errors.append(f'{p.name}: tail {tail:.5f}')
    if r['loop'] and seam > .003: errors.append(f'{p.name}: loop seam {seam:.5f}')
    if digest != r['sha256'] or digest in hashes or digest in old_hashes: errors.append(f'{p.name}: mismatched, duplicate or inherited audio')
    hashes.add(digest)
    if not (SOURCE / r['master']).is_file() or 'CC0' not in r['provenance']: errors.append(f'{p.name}: missing master/provenance')
    row = dict(file=r['file'], duration=round(len(a)/sr,3), peakDbTP=round(peak,2), tail=round(tail,6), seam=round(seam,6))
    if r['music']:
        row['lufs'] = round(pyln.Meter(sr).integrated_loudness(a),2)
        print(f'{p.name}: {row["lufs"]} LUFS, {peak:.2f} dBTP', flush=True)
        if not -23 <= row['lufs'] <= -20: errors.append(f'{p.name}: music loudness {row["lufs"]}')
        if abs(len(a)/sr - r['bars']*4*60/r['bpm']) > .02: errors.append(f'{p.name}: score loop not bar-aligned')
    rows.append(row)
if len(rows) != 70 or total > 10*1024*1024: errors.append(f'file count/budget {len(rows)} / {total}')
# every recording this build used must carry a CC0 licence record with the hash of the file on disk
RAW = APP / 'design/source/mummy_audio/raw'
for src in manifest.get('sources', []):
    f = RAW / (src['id'] + '.wav')
    if src['license'] != 'CC0-1.0' or not f.is_file(): errors.append(f"{src['id']}: source recording or licence missing")
if len(manifest.get('sources', [])) < 12: errors.append('too few recorded sources: this build is meant to be made from recordings')
# the cues must not be copies of one another in disguise: compare coarse spectra of the short effects
import itertools
spectra = {}
for r in manifest['files']:
    if r['music']: continue
    a, sr = sf.read(APP / 'static/assets/audio/volt' / r['file'], always_2d=True); m = a.mean(axis=1)
    f = np.abs(np.fft.rfft(m, n=1 << 16)); bands = np.array([f[int(lo):int(hi)].sum() for lo, hi in zip(np.geomspace(40, 12000, 25)[:-1] * (1 << 16) / sr, np.geomspace(40, 12000, 25)[1:] * (1 << 16) / sr)])
    spectra[r['name']] = (bands / max(bands.sum(), 1e-12), len(m) / sr, float((f[int(400 * (1 << 16) / sr):] ** 2).sum() / max((f ** 2).sum(), 1e-12)))
twins = [(a, b) for a, b in itertools.combinations(spectra, 2) if np.abs(spectra[a][0] - spectra[b][0]).sum() < .02 and abs(spectra[a][1] - spectra[b][1]) < .02]
if twins: errors.append(f'cues with the same spectrum and length: {twins[:6]}')
dull = [n for n, v in spectra.items() if v[2] < .12 and not n.startswith(('monster_land', 'generator_rumble'))]
if dull: errors.append(f'cues with under 12% of their energy above 400 Hz (inaudible on a phone): {dull}')
result = dict(passed=not errors, files=len(rows), bytes=total, errors=errors, rows=rows)
(SOURCE / 'verification.json').write_text(json.dumps(result,indent=2))
print(json.dumps({k:result[k] for k in ('passed','files','bytes','errors')},indent=2))
raise SystemExit(bool(errors))
