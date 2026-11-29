"""Fang Frenzy's own cues, version 2: built from RECORDINGS (CC0), not oscillators.

Version 1 (build_fang_audio.py) synthesised its score, the Count's voice and the bells from sine waves and formant
filters. This one draws every pitched or struck sound from the same CC0 recordings Volt Monster's v2 uses
(design/source/mummy_audio/raw: VCSL psaltery, recorder, timpani, frame drum, darbuka, tambourine, shaker, finger
cymbal; BigSoundBank stones, blade on stone, cloth, cat calls), through the toolkit in
apps/VoltMonster科學怪人/design/build_volt_audio_v2.py (imported, not copied).

Gothic palette: the recorder voiced as a pipe organ (octaves and a fifth, slow attack), the psaltery played short and
bright like a harpsichord, the finger cymbal replayed two to three octaves down as a tower bell, timpani for the
heartbeat. The Count's voice is the cat calls slowed further than the mummy cat's (deeper, a theatrical baritone
"mwa-ha-ha"). Bats are cloth snapped in quick bursts. The cape is the cloth recording swept.

Rebuild: python design/build_fang_audio_v2.py
"""
from pathlib import Path
import importlib.util, hashlib, json, math, sys
import numpy as np
import soundfile as sf
import pyloudnorm as pyln
from scipy.signal import resample_poly

ROOT = Path(__file__).resolve().parent; APP = ROOT.parent
OUT = APP / 'static/assets/audio/fang'; SRC = ROOT / 'source/fang_delivery/audio'; MASTERS = SRC / 'masters_v2'
MASTERS.mkdir(parents=True, exist_ok=True)
spec = importlib.util.spec_from_file_location('voltkit', APP.parent / 'VoltMonster科學怪人/design/build_volt_audio_v2.py')
vk = importlib.util.module_from_spec(spec); spec.loader.exec_module(vk)
SR = vk.SR; rec, note, blank, add, fade, band, soft, room, t = vk.rec, vk.note, vk.blank, vk.add, vk.fade, vk.band, vk.soft, vk.room, vk.t
RNG = np.random.default_rng(141108)
manifest = []


def organ(n, d, swell=0.12):
    """A pipe organ from the recorder: the note, its octave and the fifth above, a slow swell, a little tremulant."""
    x = vk.pipes(n, d, 0.4) + 0.32 * vk.pipes(n + 7, d, 0) + 0.28 * vk.pipes(n - 12, d, 0)
    q = t(len(x) / SR)[:len(x)]
    x = x * np.minimum(1, q / swell) * (1 + 0.06 * np.sin(2 * np.pi * 5.6 * q))
    return fade(x, 0.02, min(0.2, d * 0.3))


def harpsi(n, d):
    """Psaltery played short and bright, doubled an octave up like a harpsichord's 4' stop."""
    return fade(note('pluck', n, d, 7) + 0.45 * note('pluck', n + 12, d, 10), 0.001, min(0.05, d * 0.25))


def tower(n, d):
    """The finger cymbal two to three octaves down: a tower bell, with its hum note an octave under."""
    return fade(note('zill', n + 2, d, 0.9) + 0.5 * note('zill', n - 10, d, 0.7), 0.002, min(0.3, d * 0.3))


def count(kind):
    """The Count, from the cat calls slowed: deeper than the mummy cat, a stage villain."""
    x = blank(2.2)
    if kind == 'laugh':                      # "mwa-ha-ha-haaa": one low swell, then three falling huffs, the last held
        add(x, vk.creature('cat_cheer', -21, 0.55), 0, 0.9)
        for i, s_ in enumerate([-19, -20.5, -22]):
            add(x, vk.creature('cat_laugh', s_, 0.24 + 0.1 * (i == 2), 0.1), 0.5 + i * 0.3, 1 - 0.1 * i)
    elif kind == 'wave': add(x, vk.creature('cat_wave', -19, 0.6), 0, 1); add(x, vk.creature('cat_cheer', -21, 0.7), 0.5, 0.8)
    elif kind == 'cheer': add(x, vk.creature('cat_cheer', -18, 1.3), 0, 1)
    elif kind == 'scared': add(x, vk.creature('cat_wave', -14, 0.4), 0, 1); add(x, vk.creature('cat_disappoint', -22, 1.4), 0.32, 0.9)
    return x


def flutter(d, rate=13, seed=1):
    """Bat wings: the cloth recording, snapped in quick bursts."""
    x = blank(d); n = int(d * rate)
    for i in range(n):
        add(x, rec('cloth', float(RNG.uniform(5, 9)), 0.07, 30, float(RNG.uniform(0, 8))), i / rate + float(RNG.uniform(-0.006, 0.006)), 0.6 * (0.7 + 0.3 * math.sin(math.pi * i / max(1, n))))
    return band(x, 300, 9000)


def sweep(d, up=True):
    """The cape: cloth dragged fast, with air."""
    x = rec('cloth', 2 if up else -2, d, 0, 3.0)
    q = t(len(x) / SR)[:len(x)]
    return fade(band(x, 200, 8000) * np.sin(np.pi * np.minimum(1, q / d)) ** 0.8 * 2.2, 0.01, 0.08)


def save(name, x, loop=False, bgm=False, wet=0.12, hall=False):
    x = np.asarray(x, np.float64); x = x - x.mean(axis=0)
    x = room(x, wet, vk.IR_HALL if hall else vk.IR_SMALL, cyclic=loop)
    if not loop:
        level = np.abs(x).max(axis=1) if x.ndim == 2 else np.abs(x)
        x = x[:min(len(x), np.flatnonzero(level > level.max() * 0.002)[-1] + round(0.03 * SR))]
        x = np.pad(fade(x, 0.002, min(0.06, len(x) / SR * 0.15)), ((0, round(0.07 * SR)), (0, 0)) if x.ndim == 2 else (0, round(0.07 * SR)))
    else: x = fade(x, 0.002, 0.002)
    x = x / max(float(np.max(np.abs(x))), 1e-9)
    if bgm:
        for _ in range(3):
            loud = pyln.Meter(SR).integrated_loudness(x); x = x * 10 ** ((-20 - loud) / 20)
            if float(np.max(np.abs(x))) <= 0.7: break
            x = soft(x / 0.7, 1.5) * 0.7
    else:
        rms = 0.11 if name.startswith('count_') else 0.09
        x = x * min(0.6 / max(float(np.max(np.abs(x))), 1e-9), rms / max(float(np.sqrt(np.mean(x * x))), 1e-8))
    x = x.astype(np.float32)
    master = MASTERS / (name + '.wav'); sf.write(master, resample_poly(x, 160, 147, axis=0), 48000, subtype='PCM_24')
    out = OUT / (name + '.ogg')
    with sf.SoundFile(out, 'w', SR, 1 if x.ndim == 1 else 2, format='OGG', subtype='VORBIS') as f:
        for i in range(0, len(x), SR): f.write(x[i:i + SR])
    manifest.append(dict(file=out.name, loop=loop, bgm=bgm, sha256=hashlib.sha256(out.read_bytes()).hexdigest(),
                         source_file=str(master.relative_to(APP)).replace('\\', '/'),
                         provenance='CC0 instrument and foley recordings (VCSL, BigSoundBank), arranged for this game; reverb computed'))
    print(name, round(len(x) / SR, 2), flush=True)


def score(name, bpm, mode):
    """A gothic waltz in D minor, 3/4, 32 bars: the organ holds the harmony, the harpsichord plays the oom-pah-pah,
    the tower bell marks every fourth bar, timpani the downbeat. Free game: faster, the bell answers the tune.
    Battery bank / hold: sparser, the tune on the bell alone."""
    beat = 60 / bpm; bars = 32; dur = bars * 3 * beat; mix = blank(dur, True)
    prog = [(50, 'm'), (50, 'm'), (55, 'm'), (57, 'M'), (58, 'M'), (55, 'm'), (57, 'M'), (57, 'M')]
    tune = [[74, 77, 76], [74, 69, 70], [72, 70, 69], [67, 69, 73], [74, 77, 81], [79, 77, 76], [77, 76, 74], [73, 76, 69]]
    human = lambda: float(RNG.uniform(-0.008, 0.01))
    for bar in range(bars):
        root, q = prog[(bar // 2) % 8]; third = 3 if q == 'm' else 4; base = bar * 3 * beat
        add(mix, vk.bass(root - 12, beat * 1.4), base + human(), 0.5, 0, True)
        add(mix, note('timp', root - 12, beat * 1.2, 3), base + human(), 0.3 if mode != 'hold' else 0.2, 0, True)
        for k in (1, 2):
            for i, n in enumerate((root + 12, root + 12 + third, root + 19)):
                add(mix, harpsi(n, beat * 0.7), base + k * beat + i * 0.009 + human(), 0.1 if mode != 'hold' else 0.06, -0.3, True)
        if bar % 2 == 0:
            for n in (root, root + third, root + 7): add(mix, organ(n + 12, beat * 6.2), base, 0.05, 0.2, True)
        if bar % 4 == 0: add(mix, tower(root + 24, beat * 5), base, 0.12 if mode != 'hold' else 0.18, -0.15, True)
        if mode != 'hold':
            line = tune[bar % 8]
            if bar % 8 != 7 or mode == 'feature':
                for k, n in enumerate(line):
                    at = base + k * beat + human()
                    if mode == 'feature': add(mix, tower(n + 12, beat * 1.6), at, 0.12, 0.25, True); add(mix, harpsi(n + 12, beat * 0.8), at, 0.12, -0.1, True)
                    else: add(mix, organ(n + 12, beat * 0.95, 0.05), at, 0.17, 0.1, True)
        elif bar % 2 == 0:
            for k, n in enumerate((root + 24, root + 24 + third, root + 31)): add(mix, tower(n, beat * 2), base + k * beat, 0.14, (-1) ** k * 0.3, True)
        if bar % 8 == 7: add(mix, vk.timp_roll(beat * 2.6, root - 12), base + 0.3 * beat, 0.3, 0, True)
    save(name, mix, True, True, 0.09)


def jingle(d, tier):
    x = blank(d, True); phrase = [[62, 65, 69], [62, 65, 69, 74], [62, 69, 74, 77], [62, 65, 69, 74, 77, 81], [50, 62, 65, 69, 74, 77, 81, 86]][tier - 1]
    step = min(0.16, (d - 0.5) / len(phrase))
    for k, n in enumerate(phrase):
        add(x, harpsi(n + 12, 0.9), k * step, 0.45, (-1) ** k * 0.25); add(x, tower(n + 12, min(1.4, d - k * step)), k * step, 0.22, -0.2)
    for n in (62, 65, 69): add(x, organ(n, d - 0.1, 0.08), 0, 0.12, 0.1)
    add(x, note('timp', 38, min(1.2, d), 2), 0, 0.55 + 0.07 * tier)
    if tier >= 3: add(x, vk.timp_roll(min(0.9, d - 0.2), 38), 0, 0.3)
    if tier >= 4: add(x, flutter(min(1.2, d - 0.1), 15), 0.1, 0.3)
    return x


if __name__ == '__main__':
    score('bgm_main', 132, 'base'); score('bgm_freespin', 168, 'feature'); score('bgm_hold', 120, 'hold')
    for kind, name in (('wave', 'count_wave'), ('laugh', 'count_laugh'), ('cheer', 'count_cheer'), ('scared', 'count_scared')): save(name, count(kind), wet=0.14)
    save('cape_sweep', sweep(1.1), hall=True)
    save('bat_rise', flutter(0.75, 11), wet=0.1)
    save('bat_fly', flutter(0.55, 16), wet=0.1)
    x = flutter(0.6, 9); add(x, sweep(0.6, False)[:len(x)], 0, 0.4); save('bat_sink', x)
    x = blank(0.4); add(x, rec('tek', 3, 0.12, 20), 0, 0.7); add(x, flutter(0.25, 18), 0.04, 0.4); save('bat_press', x)
    for name, n, d in (('bat_tick', 90, 0.3), ('moon_tick', 98, 0.3), ('bat_stop', 74, 0.7), ('moon_stop', 86, 0.7)):
        x = blank(d + 0.1); add(x, tower(n, d), 0, 0.8); add(x, rec('tap', 8, 0.05, 30), 0, 0.3); save(name, x)
    x = blank(1.0, True)
    for i, n in enumerate([74, 77, 81, 86, 89]): add(x, harpsi(n, 0.5), i * 0.12, 0.4, -0.5 + i * 0.25)
    save('moon_line', x)
    for i, name in enumerate(('moon_intro', 'moon_level1', 'moon_level2', 'moon_level3')):
        x = blank(1.6, True); add(x, tower(74 + i * 3, 1.5), 0, 0.6); add(x, organ(62 + i * 3, 1.4, 0.1), 0, 0.25); save(name, x, hall=True, wet=0.16)
    x = blank(1.5, True); add(x, fade(rec('zill', -14, 1.0)[::-1].copy(), 0.25, 0.02), 0, 0.5); add(x, tower(62, 1.2), 0.9, 0.6); save('sun_show', x, hall=True)
    x = blank(1.4, True); add(x, vk.timp_roll(1.2, 38), 0, 0.6); add(x, organ(50, 1.3, 0.3), 0, 0.3); save('sun_start', x)
    save('sun_levelup', jingle(1.5, 3), hall=True)
    for i in range(1, 5): save(f'sun_win_{i}', jingle(1.3 + i * 0.45, i), hall=True, wet=0.14)
    for i, name in enumerate(('win_big', 'win_super', 'win_mega', 'win_epic', 'win_max')): save(name, jingle(1.6 + i * 0.5, min(5, i + 1)), hall=True, wet=0.14)
    x = jingle(2.2, 3); add(x, flutter(1.4, 14), 0.3, 0.35); save('fg_trigger', x, hall=True)
    x = jingle(2.7, 4); add(x, sweep(1.1), 0, 0.5); save('fg_intro', x, hall=True)
    (SRC / 'manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    (SRC / 'PROVENANCE.md').write_text('# Fang Frenzy audio (version 2)\n\nThe cues in `static/assets/audio/fang/` are built from CC0 recordings of real instruments and objects (VCSL; BigSoundBank), the same bank as Mummy Mayhem and Volt Monster (`../../source/mummy_audio/`, licences and hashes there), by `../../build_fang_audio_v2.py`. The Count is the cat calls replayed slowly. Only the reverb is computed. Version 1 (`build_fang_audio.py`) was synthesised and is kept for reference.\n', encoding='utf-8')
    print('DONE', len(manifest))
