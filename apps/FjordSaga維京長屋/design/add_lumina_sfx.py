"""Bring Lumina SFX renders into this game's audio package (2026-11-28, user: use the new Lumina sound pack).

    python design/add_lumina_sfx.py <dir with wa-<lumina-id>.wav renders>

Lumina (wp/library/sounds/lumina-sfx, sound licence: Lumina Open Game Audio License 1.0 — rendered sounds may
ship in a game, no attribution; the recordings under each recipe are CC0) renders a recipe to WAV with
    node --experimental-strip-types scripts/remix.mjs <id> --id wa-<id> --format wav --dest <dir>

What this does, for the theme in src/game/theme.json:
  1. the theme's own cues (each game different, the user's rule) → static/assets/audio/wild_alchemy/sfx/theme_*.wav:
     trimmed to the moment, leading silence cut, faded out, peak −3 dBFS, 44.1 kHz stereo 16-bit; the raw render
     is kept in design/source/<theme>_audio/lumina/ and both are listed in LICENSES.json and ARRANGEMENT.json
  2. room for them: the long cues that need no sample-exact start (big-win tiers, the cap, free-spin intro/outro,
     the feature bell, the transition, the tension bed) go from PCM WAV to AAC .m4a like the music (≈10× smaller);
     the short timed ones (reel stops, button, conversion, scatter, lines) stay WAV — AAC's priming would delay them
Re-running the v3 audio builder (build_engine_v3.py) writes the WAVs again: run this after it.
"""
import hashlib, json, shutil, subprocess, sys
from pathlib import Path
import numpy as np
from scipy import signal
from scipy.io import wavfile
import imageio_ffmpeg

ROOT = Path(__file__).resolve().parents[1]
FF = imageio_ffmpeg.get_ffmpeg_exe()
SR = 44100
theme = json.loads((ROOT / 'src/game/theme.json').read_text(encoding='utf-8'))['id']
src_dir = Path(sys.argv[1])
out = ROOT / 'static/assets/audio/wild_alchemy'
source = ROOT / 'design/source' / f'{theme}_audio'
(source / 'lumina').mkdir(parents=True, exist_ok=True)

# per theme: output name → (layers, fade-out seconds); a layer is (lumina id, gain, offset s, keep s or None).
# 11-28 second pass: the low-only renders were near silent on a phone speaker (thunder and campfire had 0 %
# of their energy above 1 kHz, the cartoon pop 10 %), so each gets a bright layer from Lumina on top:
# the rune lightning an electrical arc snap, the hearth birch kindling snapping, the sticker a palm slap.
CUES = {
    'spray': {'theme_cast': ([('garden-mist-trigger', 1, 0, None)], 0.08),
              'theme_exit': ([('paper-parcel-torn-open-at-seam', 1, 0, None)], 0.12),
              'theme_banner': ([('arcade-cracker-pop', 0.75, 0, None), ('close-palm-slap-with-wet-tail', 0.9, 0.004, None)], 0.06)},
    'gallery': {'theme_exit': ([('clockwork-prop-wind-and-unlatch', 1, 0, None)], 0.1),
                'theme_banner': ([('cupboard-door-creak', 1, 0, 1.4)], 0.35),
                # 11-29: the lamp's light reaching each converting card from the board's centre — a chandelier crystal
                'theme_link': ([('crystal-pickup-tick', 1, 0, None), ('glass-edge-title-rise', 0.4, 0, 0.5)], 0.15)},
    'fjord': {'theme_cast': ([('close-lightning-thunder', 0.55, 0.03, 1.5), ('electrical-arc-snap', 1, 0, None)], 0.6),
              'theme_banner': ([('blacksmith-anvil-strike', 1, 0, None)], 0.12),
              # 11-29: a rune bolt jumping from the board's centre to each converting card
              'theme_link': ([('electrical-arc-snap', 1, 0, None), ('spark-shower-across-steel-grating', 0.5, 0.02, 0.6)], 0.2),
              'theme_big': ([('campfire-crackle-loop', 0.55, 0, 2.6), ('birch-kindling-splitting', 0.8, 0.12, None), ('birch-kindling-splitting', 0.6, 1.25, None)], 0.9)},
}[theme]
LOWCUT = {'close-lightning-thunder': 150, 'campfire-crackle-loop': 150}
TO_M4A = ['win_tier_big', 'win_tier_super', 'win_tier_mega', 'win_tier_epic', 'win_tier_max', 'win_cap', 'fs_intro', 'fs_outro', 'feature_bell', 'transition', 'reel_tension']

licenses = json.loads((source / 'LICENSES.json').read_text(encoding='utf-8'))
arr = json.loads((source / 'ARRANGEMENT.json').read_text(encoding='utf-8'))
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load(lid, keep):
    raw = src_dir / f'wa-{lid}.wav'
    kept = source / 'lumina' / raw.name
    if raw.resolve() != kept.resolve():
        shutil.copyfile(raw, kept)
    sr, d = wavfile.read(raw)
    x = d.astype(np.float32) / (32768 if d.dtype == np.int16 else 1)
    if x.ndim == 1:
        x = np.stack([x, x], 1)
    if sr != SR:
        raise SystemExit(f'{raw.name}: {sr} Hz, expected {SR}')
    on = np.where(np.max(np.abs(x), 1) > 0.002)[0]
    x = x[max(0, on[0] - int(0.004 * SR)):] if len(on) else x
    if keep:
        x = x[: int(keep * SR)]
    if lid in LOWCUT:
        # sub-bass a phone cannot play only eats the peak the bright layer needs
        sos = signal.butter(4, LOWCUT[lid], 'highpass', fs=SR, output='sos')
        x = signal.sosfilt(sos, x, axis=0).astype(np.float32)
    x /= max(1e-6, np.max(np.abs(x)))
    return x, kept


# 1. the theme's cues
for name, (layers, fade) in CUES.items():
    parts = []
    rel = f'sfx/{name}.wav'
    licenses = [r for r in licenses if r['output_filename'] != rel]
    for lid, gain, offset, keep in layers:
        x, kept = load(lid, keep)
        parts.append((x * gain, int(offset * SR)))
        if not any(r['output_filename'] == rel and r['original_filename'] == kept.name for r in licenses):
            licenses.append({'output_filename': rel, 'source_url': 'https://github.com/LuminaBench/lumina-sfx', 'author': f'Lumina SFX recipe {lid} (recordings CC0)', 'license': 'LuminaOGAL-1.0', 'original_filename': kept.name, 'source_file': f'lumina/{kept.name}', 'sha256': sha(kept)})
    n_total = max(len(x) + o for x, o in parts)
    x = np.zeros((n_total, 2), np.float32)
    for p_, o in parts:
        x[o:o + len(p_)] += p_
    n = int(fade * SR)
    x[-n:] *= np.linspace(1, 0, n)[:, None] ** 2
    x[-int(0.06 * SR):] = 0  # a clean silent tail (the checker wants < −42 dBFS)
    x *= 10 ** (-3 / 20) / max(1e-6, np.max(np.abs(x)))
    wavfile.write(out / 'sfx' / f'{name}.wav', SR, (x * 32767).astype(np.int16))
    arr['files'][name] = {'duration': round(len(x) / SR, 4), 'recordings': [f'lumina:{l[0]}' for l in layers], 'arrangement': '2026-11-28 Lumina SFX renders, layered for phone speakers'}
    print(name, [l[0] for l in layers], round(len(x) / SR, 3), 's')

# 2. room: long cues to AAC
for name in TO_M4A:
    wav = out / 'sfx' / f'{name}.wav'
    if not wav.exists():
        continue
    m4a = out / 'sfx' / f'{name}.m4a'
    subprocess.run([FF, '-y', '-v', 'error', '-i', str(wav), '-c:a', 'aac', '-b:a', '128k', '-ar', str(SR), '-ac', '2', str(m4a)], check=True)
    wav.unlink()
    for r in licenses:
        if r['output_filename'] == f'sfx/{name}.wav':
            r['output_filename'] = f'sfx/{name}.m4a'
    print(name, '→ m4a', m4a.stat().st_size)

# 3. the scene's own bed under the music (11-28, user: sounds in each theme's style): a quiet seamless loop of
#    the place itself — Spray Monkey's street with a metro passing on the far side, Gallery Night's crickets
#    through a half-open window at night, Fjord Saga's hearth with the gale outside and a log snapping now and
#    then. AAC like the music; looped over the core only (loop_windows), a short post-roll for the codec.
AMB = {
    'spray': ([('electric-metro-far-side-of-street-loop', 1.0)], 8.0, []),
    'gallery': ([('crickets-beneath-a-half-open-window-loop', 1.0)], 4.0, []),
    'fjord': ([('campfire-crackle-loop', 0.8), ('coastal-gale-loop', 0.45)], 6.5, [('birch-kindling-splitting', 0.35, 1.1), ('birch-kindling-splitting', 0.25, 4.3)]),
}[theme]
layers, L, snaps = AMB
X = 0.5
core = np.zeros((int(L * SR), 2), np.float32)
for lid, gain in layers:
    y, kept = load(lid, None)
    n, nx = int(L * SR), int(X * SR)
    if len(y) < n + nx:
        y = np.concatenate([y] * (2 + (n + nx) // len(y)))
    c = y[:n].copy()
    t = np.linspace(0, np.pi / 2, nx)[:, None]
    c[:nx] = y[:nx] * np.sin(t) + y[n:n + nx] * np.cos(t)
    core += c * gain
    if not any(r['output_filename'] == 'amb_scene.m4a' and r['original_filename'] == kept.name for r in licenses):
        licenses.append({'output_filename': 'amb_scene.m4a', 'source_url': 'https://github.com/LuminaBench/lumina-sfx', 'author': f'Lumina SFX recipe {lid} (recordings CC0)', 'license': 'LuminaOGAL-1.0', 'original_filename': kept.name, 'source_file': f'lumina/{kept.name}', 'sha256': sha(kept)})
for lid, gain, at in snaps:
    y, kept = load(lid, None)
    o = int(at * SR)
    idx = (np.arange(len(y)) + o) % len(core)
    np.add.at(core, idx, y * gain)
    if not any(r['output_filename'] == 'amb_scene.m4a' and r['original_filename'] == kept.name for r in licenses):
        licenses.append({'output_filename': 'amb_scene.m4a', 'source_url': 'https://github.com/LuminaBench/lumina-sfx', 'author': f'Lumina SFX recipe {lid} (recordings CC0)', 'license': 'LuminaOGAL-1.0', 'original_filename': kept.name, 'source_file': f'lumina/{kept.name}', 'sha256': sha(kept)})
core = signal.sosfilt(signal.butter(2, 60, 'highpass', fs=SR, output='sos'), np.concatenate([core, core]), axis=0)[len(core):].astype(np.float32)
core *= 10 ** (-30 / 20) / max(1e-9, np.sqrt(np.mean(core ** 2)))
pk = np.max(np.abs(signal.resample_poly(core, 4, 1, axis=0)))
if pk > 10 ** (-3 / 20):
    core *= 10 ** (-3 / 20) / pk
post = core[: int(0.12 * SR)].copy()
post *= np.linspace(1, 0, len(post))[:, None] ** 2
post[-int(0.055 * SR):] = 0
full = np.concatenate([core, post])
tmp = out / 'amb_scene.tmp.wav'
wavfile.write(tmp, SR, (full * 32767).astype(np.int16))
subprocess.run([FF, '-y', '-v', 'error', '-i', str(tmp), '-c:a', 'aac', '-b:a', '96k', '-ar', str(SR), '-ac', '2', str(out / 'amb_scene.m4a')], check=True)
tmp.unlink()
win = {'start': 0, 'end': len(core) / SR, 'frames': len(core), 'sample_rate': SR, 'postroll': 0.12}
for lw in [out / 'loop_windows.json', ROOT / 'src/game/audioLoopWindows.json']:
    d = json.loads(lw.read_text(encoding='utf-8'))
    d['amb_scene'] = win
    lw.write_text(json.dumps(d, indent=2), encoding='utf-8')
arr['files']['amb_scene'] = {'duration': round(len(full) / SR, 4), 'recordings': [f'lumina:{l[0]}' for l in layers] + [f'lumina:{s_[0]}' for s_ in snaps], 'arrangement': '2026-11-28 scene ambience bed, Lumina loops crossfaded circular'}
print('amb_scene', round(L, 2), 's loop,', (out / 'amb_scene.m4a').stat().st_size, 'bytes')

(source / 'LICENSES.json').write_text(json.dumps(licenses, indent=1, ensure_ascii=False), encoding='utf-8')
(source / 'ARRANGEMENT.json').write_text(json.dumps(arr, indent=1, ensure_ascii=False), encoding='utf-8')
size = sum(p.stat().st_size for p in (ROOT / 'static/assets/audio').rglob('*') if p.is_file())
print(theme, 'audio package', size, 'bytes')
