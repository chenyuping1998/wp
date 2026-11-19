"""Measure the Pickle Panic sound set (old vs new) - one table, one method.

    /Applications/anaconda3/bin/python3 design/measure_pickle_audio.py [--old DIR] [--new DIR] [--out PREFIX]

Defaults: old = design/_audio_backup_1118/pickle (the set Stake rejected on
2026-11-18), new = static/assets/audio/pickle. Writes PREFIX.json and PREFIX.md
(default design/audio_measure_2026-11-18).

Method (docs/stake-submission-rules.md "Measurement gotchas"):
  * Loudness is ITU-R BS.1770-4: K-weighting per channel, channel POWERS summed
    (G = 1 for L and R). That is a power sum, not a sample average, so a
    Haas-widened file does not comb-filter the number.
  * RMS and spectral centroid are measured on the LEFT channel only, never on
    (L+R)/2 - averaging a Haas pair comb-filters it.
  * I    = integrated (gated) loudness
    Mmax = momentary (400 ms) maximum; clips shorter than 400 ms are
           zero-padded to one full block (comparable across lengths)
    Smax = short-term (3 s) maximum (shorter clips zero-padded likewise)
    TP   = true peak, 4x oversampled, max over both channels (dBTP)
  * .m4a files are decoded with afconvert to 48 kHz 16-bit WAV in a temp dir.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np
from scipy import signal

APP = Path(__file__).resolve().parents[1]
SR = 48000


def read_any(p: Path) -> np.ndarray:
    """-> float64 (2, n) at 48 kHz."""
    if p.suffix == '.m4a':
        with tempfile.TemporaryDirectory() as d:
            w = Path(d) / 'x.wav'
            subprocess.run(['afconvert', '-f', 'WAVE', '-d', 'LEI16@48000', str(p), str(w)], check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return read_any(w)
    with wave.open(str(p)) as w:
        ch, sw, sr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        raw = w.readframes(n)
    assert sw == 2, (p, sw)
    a = np.frombuffer(raw, dtype='<i2').astype(np.float64).reshape(-1, ch).T / 32768.0
    if ch == 1:
        a = np.vstack([a, a])
    if sr != SR:
        a = signal.resample_poly(a, SR, sr, axis=1)
    return a


def _kw(x):
    b1, a1 = [1.53512485958697, -2.69169618940638, 1.19839281085285], [1.0, -1.69065929318241, 0.73248077421585]
    b2, a2 = [1.0, -2.0, 1.0], [1.0, -1.99004745483398, 0.99007225036621]
    return signal.lfilter(b2, a2, signal.lfilter(b1, a1, x, axis=-1), axis=-1)


def _blocks(y, blk, hop):
    # a clip shorter than the window is zero-padded to it, so a 60 ms tick
    # and a 1 s cue are measured on one scale
    if y.shape[1] < blk:
        y = np.pad(y, ((0, 0), (0, blk - y.shape[1])))
    n = y.shape[1]
    return np.array([np.mean(y[:, i:i + blk] ** 2, axis=1).sum() for i in range(0, n - blk + 1, hop)])


def loud(x: np.ndarray) -> dict:
    y = _kw(x)
    zm = _blocks(y, int(0.4 * SR), int(0.1 * SR))
    zs = _blocks(y, int(3.0 * SR), int(0.1 * SR))
    lm = -0.691 + 10 * np.log10(zm + 1e-20)
    ls = -0.691 + 10 * np.log10(zs + 1e-20)
    g1 = zm[lm > -70]
    if len(g1):
        rel = -0.691 + 10 * np.log10(g1.mean()) - 10
        g2 = zm[(lm > -70) & (lm > rel)]
        integ = -0.691 + 10 * np.log10(g2.mean())
    else:
        integ = -70.0
    return {'I': float(integ), 'Mmax': float(lm.max()), 'Smax': float(ls.max())}


def true_peak(x: np.ndarray) -> float:
    up = signal.resample_poly(x, 4, 1, axis=1)
    return float(20 * np.log10(np.max(np.abs(up)) + 1e-12))


def left_stats(x: np.ndarray) -> dict:
    l = x[0]
    rms = float(20 * np.log10(np.sqrt(np.mean(l ** 2)) + 1e-12))
    f, pxx = signal.welch(l, SR, nperseg=min(4096, len(l)))
    cen = float((f * pxx).sum() / (pxx.sum() + 1e-20))
    r = x[1]
    corr = float(np.corrcoef(l, r)[0, 1]) if np.std(l) > 0 and np.std(r) > 0 else 1.0
    return {'rmsL': rms, 'centroidL': cen, 'corrLR': corr}


_PHONE = signal.butter(4, 350, 'highpass', fs=SR, output='sos')


def measure(p: Path) -> dict:
    x = read_any(p)
    d = {'file': p.name, 'seconds': round(x.shape[1] / SR, 3)}
    d.update({k: round(v, 1) for k, v in loud(x).items()})
    # what a phone speaker reproduces (nothing much under 350 Hz)
    d['Mphone'] = round(loud(signal.sosfilt(_PHONE, x, axis=1))['Mmax'], 1)
    d['TP'] = round(true_peak(x), 2)
    s = left_stats(x)
    d['rmsL'] = round(s['rmsL'], 1)
    d['centroidL'] = int(round(s['centroidL']))
    d['corrLR'] = round(s['corrLR'], 2)
    return d


def table(old: dict, new: dict) -> str:
    names = sorted(set(old) | set(new))
    out = ['| file | old s | old I | old Mmax | old Mphone | old TP | new s | new I | new Mmax | new Mphone | new Smax | new TP | new centroid L (Hz) | L/R corr |',
           '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for n in names:
        o, w = old.get(n), new.get(n)
        f = lambda r, k: '' if r is None else f'{r[k]}'
        out.append(f"| {n} | {f(o,'seconds')} | {f(o,'I')} | {f(o,'Mmax')} | {f(o,'Mphone')} | {f(o,'TP')} | {f(w,'seconds')} | {f(w,'I')} | "
                   f"{f(w,'Mmax')} | {f(w,'Mphone')} | {f(w,'Smax')} | {f(w,'TP')} | {f(w,'centroidL')} | {f(w,'corrLR')} |")
    return '\n'.join(out)


# ── composites: what actually plays together, at the runtime volumes ──────────
# (file, gain, start seconds). Gains are the volumes Sound.svelte applies: the
# old ones from design/_audio_backup_1118/Sound.svelte.orig, the new ones from
# the current Sound.svelte. Music stems: (file, gain) over one loop, pad cut.
_TIER_OLD = {'big': ('win_big.m4a', 0.8), 'superwin': ('win_super.m4a', 0.8), 'mega': ('win_mega.m4a', 0.82),
             'epic': ('win_epic.m4a', 0.85), 'max': ('win_max.m4a', 0.88)}
_TIER_NEW = {'big': ('win_big.m4a', 1.0), 'superwin': ('win_super.m4a', 1.0), 'mega': ('win_mega.m4a', 1.0),
             'epic': ('win_epic.m4a', 1.0), 'max': ('win_max.m4a', 1.0)}
_COUNT = {'big': 1.8, 'superwin': 3.6, 'mega': 3.6, 'epic': 7.0, 'max': 9.0}
STACKS = {}
for tier in ('big', 'superwin', 'mega', 'epic', 'max'):
    STACKS[f'stack: {tier} win (slam + fanfare + count bed)'] = {
        'old': [('bigwin_slam.wav', 1.0, 0.0), (_TIER_OLD[tier][0], _TIER_OLD[tier][1], 0.0), ('bill_counter.wav', 0.7, 0.0)],
        # the new bed is a loop Sound.svelte stops at the end of the tier's count
        'new': [('bigwin_slam.wav', 1.0, 0.0), (_TIER_NEW[tier][0], _TIER_NEW[tier][1], 0.0),
                ('bill_counter.wav', 1.0, 0.0, _COUNT[tier] + 0.15)],
    }
STACKS['stack: paying spin (small win + wake ticks)'] = {
    'old': [('win_small.m4a', 1.0, 0.0)],
    'new': [('win_small.m4a', 1.0, 0.0)] + [('win_tick.wav', 0.75, 0.09 * i) for i in range(5)],
}
STACKS['stack: free-game end, no tier (register + outro)'] = {
    'old': [('cash_register.wav', 1.0, 0.0), ('fs_outro.wav', 0.9, 0.0)],
    'new': [('cash_register.wav', 1.0, 0.0), ('fs_outro.wav', 1.0, 0.0)],
}
STACKS['stack: Cook smash cut-in (slice + chop)'] = {
    'old': [('sack_throw.wav', 0.9, 0.0), ('shutter_slam.wav', 0.9, 0.25), ('collect_stamp.wav', 0.6, 0.25)],
    'new': [('sack_throw.wav', 1.0, 0.0), ('cook_chop.wav', 1.0, 0.25)],
}
MUSIC_MIX = {
    'music: base, spinning (bed+percussion+lead)': {
        'old': ([('bgm_main_bed.m4a', 1), ('bgm_main_percussion.m4a', 1), ('bgm_main_lead.m4a', 1)], 60.952381),
        'new': ([('bgm_main_bed.m4a', 1), ('bgm_main_percussion.m4a', 1), ('bgm_main_lead.m4a', 1)], 64.8)},
    'music: base, idle (bed + percussion 0.45)': {
        'old': ([('bgm_main_bed.m4a', 1), ('bgm_main_percussion.m4a', 0.45)], 60.952381),
        'new': ([('bgm_main_bed.m4a', 1), ('bgm_main_percussion.m4a', 0.45)], 64.8)},
    'music: free spins, start (bed + l2 0.65)': {
        'old': ([('bgm_fs_bed.m4a', 1), ('bgm_fs_l2.m4a', 0.65)], 64.0),
        'new': ([('bgm_fs_bed.m4a', 1), ('bgm_fs_l2.m4a', 0.65)], 66.0)},
    'music: free spins, rung 2+ (all stems)': {
        'old': ([('bgm_fs_bed.m4a', 1), ('bgm_fs_l2.m4a', 1), ('bgm_fs_l3.m4a', 1)], 64.0),
        'new': ([('bgm_fs_bed.m4a', 1), ('bgm_fs_l2.m4a', 1), ('bgm_fs_l3.m4a', 1)], 66.0)},
}
_CACHE: dict = {}


def _load(d: Path, name: str) -> np.ndarray:
    key = (str(d), name)
    if key not in _CACHE:
        _CACHE[key] = read_any(d / name)
    return _CACHE[key]


def compose(d: Path, parts) -> np.ndarray:
    sigs = []
    for part in parts:
        f, g, at = part[:3]
        x = _load(d, f)
        if len(part) > 3:  # played for this long, then a 0.25 s fade (a stopped loop)
            k, fo = int(part[3] * SR), int(0.25 * SR)
            x = np.concatenate([x] * (1 + k // x.shape[1]), axis=1)[:, :k + fo].copy()
            x[:, k:] *= np.linspace(1, 0, x.shape[1] - k)
        sigs.append((x, g, int(round(at * SR))))
    n = max(x.shape[1] + i for x, _, i in sigs)
    out = np.zeros((2, n))
    for x, g, i in sigs:
        out[:, i:i + x.shape[1]] += g * x
    return out


def compose_music(d: Path, stems, loop: float) -> np.ndarray:
    pad, n = int(0.5 * SR), int(round(loop * SR))
    return sum(g * _load(d, f)[:, pad:pad + n] for f, g in stems)


def composites(old_dir: Path, new_dir: Path) -> dict:
    out = {}
    for label, spec in STACKS.items():
        out[label] = {}
        for tag, d in (('old', old_dir), ('new', new_dir)):
            x = compose(d, spec[tag])
            L = loud(x)
            out[label][tag] = {'seconds': round(x.shape[1] / SR, 2), 'I': round(L['I'], 1), 'Mmax': round(L['Mmax'], 1),
                               'TP': round(true_peak(x), 2)}
    for label, spec in MUSIC_MIX.items():
        out[label] = {}
        for tag, d in (('old', old_dir), ('new', new_dir)):
            stems, loop = spec[tag]
            x = compose_music(d, stems, loop)
            L = loud(x)
            out[label][tag] = {'seconds': round(loop, 2), 'I': round(L['I'], 1), 'Mmax': round(L['Mmax'], 1),
                               'TP': round(true_peak(x), 2)}
    return out


def comp_table(c: dict) -> str:
    rows = ['| what plays together | old s | old I | old Mmax | old TP | new s | new I | new Mmax | new TP |',
            '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for label, v in c.items():
        o, w = v['old'], v['new']
        rows.append(f"| {label} | {o['seconds']} | {o['I']} | {o['Mmax']} | {o['TP']} | {w['seconds']} | {w['I']} | {w['Mmax']} | {w['TP']} |")
    return '\n'.join(rows)


def main():
    args = sys.argv[1:]
    old_dir = Path(args[args.index('--old') + 1]) if '--old' in args else APP / 'design/_audio_backup_1118/pickle'
    new_dir = Path(args[args.index('--new') + 1]) if '--new' in args else APP / 'static/assets/audio/pickle'
    prefix = Path(args[args.index('--out') + 1]) if '--out' in args else APP / 'design/audio_measure_2026-11-18'
    res = {}
    for tag, d in (('old', old_dir), ('new', new_dir)):
        res[tag] = {}
        for p in sorted(d.iterdir()):
            if p.suffix in ('.wav', '.m4a') and not p.name.startswith('_'):
                res[tag][p.name] = measure(p)
        print(f'{tag}: {len(res[tag])} files from {d}')
    res['composites'] = composites(old_dir, new_dir)
    prefix.with_suffix('.json').write_text(json.dumps(res, indent=1))
    md = ['# Pickle Panic audio — measured old vs new (2026-11-18)', '',
          'Generated by `design/measure_pickle_audio.py`. BS.1770-4 (channel powers summed), '
          'TP = 4x oversampled true peak, RMS/centroid on the LEFT channel only. Mphone = Mmax after a 4th-order 350 Hz high-pass (roughly a phone speaker). '
          'I = integrated, Mmax = momentary max (400 ms), Smax = short-term max (3 s). '
          'File levels; the runtime volume per cue in Sound.svelte is applied on top.', '',
          '## What plays together (runtime volumes applied)', '',
          'Stacks are the cues one game moment fires on the same frame, at the volumes Sound.svelte gives them '
          '(old volumes from the backed-up Sound.svelte). Music rows are one full loop of the summed stems at the '
          'stem levels the engine sets for that state.', '',
          comp_table(res['composites']), '',
          '## Every file', '',
          table(res['old'], res['new']), '']
    prefix.with_suffix('.md').write_text('\n'.join(md))
    worst = max((v['TP'] for v in res['new'].values()), default=-99)
    print('new max true peak', worst)


if __name__ == '__main__':
    main()
