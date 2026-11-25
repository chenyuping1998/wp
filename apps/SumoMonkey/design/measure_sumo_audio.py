"""Measure the Sumo Monkey sound set as shipped - every file re-read from disk
(.m4a decoded with afconvert), never the generator's in-memory arrays - and
write design/audio_sumo_report.json.

    /Applications/anaconda3/bin/python3 design/measure_sumo_audio.py

Method (docs/stake-submission-rules.md, "Measurement gotchas"):
  * Loudness is ITU-R BS.1770-4: K-weighting per channel, channel POWERS
    summed. I = integrated (gated), M = momentary (400 ms) max, S = short-term
    (3 s) max; clips shorter than a window are zero-padded to it.
  * TP = true peak, 4x oversampled, max over both channels (dBTP).
  * RMS (dBFS) and spectral centroid (Hz) on the LEFT channel only - never
    (L+R)/2, which comb-filters anything with inter-channel delay.
  * phone_M = momentary max after a 350 Hz high-pass (what a phone speaker keeps).

Fails (exit 1) when:
  * any decoded file has TP > -1.5 dBTP, or two files are byte-identical;
  * the scatter ladder (1..5) or the win ladder (small, mid, big, super, mega,
    epic, max) does not rise strictly in BOTH duration and momentary max, or
    the runtime win stacks (fanfare + count bed) do not rise;
  * cues the game fires together (COINCIDENCES) sum past -1.5 dBTP;
  * a music loop's padded wrap does not match its start (seam), or the loop
    lengths disagree with Sound.svelte's MUSIC table;
  * any audio file under static/assets/audio is byte-identical to a file in
    SushiMonkey's static audio, any other app's static audio in this worktree,
    or any staged upload/<Game>/frontend package (preflight B10).
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np
from scipy import signal

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sumo_audio_dsp import loudness, true_peak  # noqa: E402

APP = Path(__file__).resolve().parents[1]
AUDIO = APP / 'static/assets/audio'
SUMO = AUDIO / 'sumo'
REPORT = APP / 'design/audio_sumo_report.json'
SOUND_SVELTE = APP / 'src/components/Sound.svelte'
WORKTREE_APPS = APP.parent
UPLOAD = Path('/Users/stone/stake-engine/upload')
SR = 48000
AUDIO_EXT = {'.wav', '.m4a', '.mp3', '.ogg', '.webm'}

SCATTER_LADDER = [f'scatter_{k}.wav' for k in range(1, 6)]
WIN_LADDER = ['win_small.wav', 'win_mid.m4a', 'win_big.m4a', 'win_super.m4a', 'win_mega.m4a', 'win_epic.m4a',
              'win_max.m4a']
TIER_COUNT_S = {'big': 1.8, 'superwin': 3.6, 'mega': 3.6, 'epic': 7.0, 'max': 9.0}
TIER_FILE = {'big': 'win_big.m4a', 'superwin': 'win_super.m4a', 'mega': 'win_mega.m4a', 'epic': 'win_epic.m4a',
             'max': 'win_max.m4a'}

# Cues the game fires together, at the offsets the code produces (seconds).
# A symbol's landing cue comes BOUNCE after its reel's stop (landOnImpact is
# off: 0.12 cell x 140 px at 0.22 px/ms); reels stop ~STOP_GAP apart. Entries
# are (file, at[, ducks]) - ducks: times at which Sound.svelte halves that
# voice (a reel stop or the cast's stomp under 150 ms old when a landing, the
# DOSUKOI strike or the free-spin confirm hit starts; a time <= at means it
# STARTED under one of those and starts at half gain). A repeat
# of the same file fades the earlier one (retrigger, 15 ms).
BOUNCE = 0.076
STOP_GAP = 0.1
B2 = STOP_GAP + BOUNCE
COINCIDENCES = {
    'reel stop, then a Rikishi lands': [('reel_stop_e.wav', 0, (BOUNCE,)), ('rikishi_land.wav', BOUNCE)],
    'reels 4+5 both land a Rikishi': [('reel_stop_d.wav', 0, (BOUNCE,)), ('rikishi_land.wav', BOUNCE),
                                      ('reel_stop_e.wav', STOP_GAP, (STOP_GAP, B2)), ('rikishi_land.wav', B2)],
    'reels 4+5 both land a medallion': [('reel_stop_d.wav', 0, (BOUNCE,)), ('medal_land.wav', BOUNCE),
                                        ('reel_stop_e.wav', STOP_GAP, (STOP_GAP, B2)), ('medal_land_b.wav', B2)],
    'torii 4 and 5 on reels 4+5': [('reel_stop_d.wav', 0, (BOUNCE,)), ('scatter_4.wav', BOUNCE),
                                   ('reel_stop_e.wav', STOP_GAP, (STOP_GAP, B2)), ('scatter_5.wav', B2)],
    'five reels stopping, no landings': [(f, STOP_GAP * i) for i, f in enumerate(
        ['reel_stop.wav', 'reel_stop_b.wav', 'reel_stop_c.wav', 'reel_stop_d.wav', 'reel_stop_e.wav'])],
    'throw, door slide, clack': [('throw_whoosh.wav', 0), ('door_slide.wav', 0.58), ('door_clack.wav', 1.062)],
    'rung, windup, DOSUKOI': [('meter_rung.wav', 0), ('rikishi_windup.wav', 0.75), ('dosukoi_hit.wav', 1.0)],
    'row rises, then rung': [('ladder_up.wav', 0), ('meter_rung.wav', 0.95)],
    'drum call, then its hit': [('drum_call.m4a', 0), ('drum_call_hit.wav', 3.0)],
    'win small + medium': [('win_small.wav', 0), ('win_mid.m4a', 0.6)],
    'FS total panel + MAX fanfare': [('kensho_panel.wav', 0), ('win_max.m4a', 0)],
    'FS total panel + BIG fanfare': [('kensho_panel.wav', 0), ('win_big.m4a', 0)],
    'stomp + crowd cheer': [('shiko_stomp.wav', 0), ('crowd_cheer.wav', 0)],
    'salt + crowd cheer': [('salt_throw.wav', 0), ('crowd_cheer.wav', 0)],
    # the cast's cues on the beats the code gives the mascot: mascotAcknowledge
    # with the collect's Rikishi and with winInfo's small win; mascotChestBeat
    # with the drum call (bookEventHandlerMap)
    'collect: Rikishi + stomp + cheer': [('rikishi_land.wav', 0), ('shiko_stomp.wav', 0, (0,)), ('crowd_cheer.wav', 0)],
    'small win + stomp + salt': [('win_small.wav', 0), ('shiko_stomp.wav', 0), ('salt_throw.wav', 0)],
    'small win + pops + cheer': [('win_small.wav', 0), ('crowd_cheer.wav', 0)] + [('win_pop.wav', 0.09 * i) for i in range(5)],
    'drum call + stomp + cheer': [('drum_call.m4a', 0), ('shiko_stomp.wav', 0), ('crowd_cheer.wav', 0)],
    'DOSUKOI + stomp': [('dosukoi_hit.wav', 0), ('shiko_stomp.wav', 0, (0,))],
}

# Other spin profiles, recorded for information (the output limiter at -1 dB
# is what covers them): base-game turbo lands every reel on one frame (one
# gated stop, then every landing 47 ms later: 7 px at 0.15 px/ms), free-spin
# turbo bounces 126 ms with reels 90 ms apart, so a landing follows the NEXT
# reel's stop.
OTHER_PROFILES = {
    'base turbo: 3 torii + Rikishi + medallion on one frame': [
        ('reel_stop_e.wav', 0, (0.047,)), ('scatter_1.wav', 0.047), ('scatter_2.wav', 0.047), ('scatter_3.wav', 0.047),
        ('rikishi_land.wav', 0.047), ('medal_land.wav', 0.047)],
    'free-spin turbo: reels 4+5 both land a Rikishi': [
        ('reel_stop_d.wav', 0, (0.126,)), ('reel_stop_e.wav', 0.09, (0.216,)), ('rikishi_land.wav', 0.126),
        ('rikishi_land.wav', 0.216)],
}


def ducked(x: np.ndarray, at: float, ducks=(), until: float | None = None) -> np.ndarray:
    """What Sound.svelte does to a voice: halve it at each duck time (a 10 ms
    ramp; a duck at or before `at` = started at half gain), and a 15 ms fade
    to silence at `until` (retrigger)."""
    y = x.copy()
    n = y.shape[1]
    g = np.ones(n)
    for d in ducks:
        i = int((d - at) * SR)
        if i <= 0:
            g *= 0.5
            continue
        if i < n:
            r = min(int(0.01 * SR), n - i)
            step_ = np.ones(n)
            step_[i:i + r] = np.linspace(1, 0.5, r)
            step_[i + r:] = 0.5
            g *= step_
    if until is not None:
        i = max(0, int((until - at) * SR))
        if i < n:
            r = min(int(0.015 * SR), n - i)
            g[i:i + r] *= np.linspace(1, 0, r)
            g[i + r:] = 0
    return y * g[None, :]


def together(parts) -> np.ndarray:
    placed = []
    for k, part in enumerate(parts):
        f, at = part[0], part[1]
        ducks = part[2] if len(part) > 2 else ()
        # a later start of the same file retriggers (fades) this one
        later = [q[1] for q in parts[k + 1:] if q[0] == f]
        placed.append((ducked(read_any(SUMO / f), at, ducks, later[0] if later else None), at))
    return mix(placed)


_cache: dict = {}


def read_any(p: Path) -> np.ndarray:
    """-> float64 (2, n) at 48 kHz, decoded from the file on disk."""
    key = str(p)
    if key in _cache:
        return _cache[key]
    if p.suffix == '.m4a':
        with tempfile.TemporaryDirectory() as d:
            w = Path(d) / 'x.wav'
            subprocess.run(['afconvert', '-f', 'WAVE', '-d', 'LEI16@48000', str(p), str(w)], check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            x = _read_wav(w)
    else:
        x = _read_wav(p)
    _cache[key] = x
    return x


def _read_wav(p: Path) -> np.ndarray:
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


_PHONE = signal.butter(4, 350, 'highpass', fs=SR, output='sos')


def metrics(x: np.ndarray) -> dict:
    L = loudness(x)
    left = x[0]
    rms = float(20 * np.log10(np.sqrt(np.mean(left ** 2)) + 1e-12))
    spec = np.abs(np.fft.rfft(left))
    f = np.fft.rfftfreq(len(left), 1 / SR)
    cen = float(np.sum(f * spec) / (np.sum(spec) + 1e-12))
    return {'seconds': round(x.shape[1] / SR, 3), 'I': round(L['I'], 1), 'M': round(L['M'], 1), 'S': round(L['S'], 1),
            'phone_M': round(loudness(signal.sosfilt(_PHONE, x, axis=1))['M'], 1), 'TP': round(true_peak(x), 2),
            'rms_L_dbfs': round(rms, 1), 'centroid_L_hz': int(round(cen))}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def md5(p: Path) -> str:
    return hashlib.md5(p.read_bytes()).hexdigest()


def loop_play(x: np.ndarray, seconds: float, fade: float = 0.25) -> np.ndarray:
    """A circular loop played for `seconds`, then an exponential fade (stopCnLoop)."""
    k = int(seconds * SR)
    m = k + int(fade * SR)
    y = np.concatenate([x] * (1 + m // x.shape[1]), axis=1)[:, :m].copy()
    y[:, k:] *= np.exp(np.linspace(0, np.log(1e-4), m - k))[None, :]
    return y


def mix(parts) -> np.ndarray:
    n = max(x.shape[1] + int(at * SR) for x, at in parts)
    out = np.zeros((2, n))
    for x, at in parts:
        i = int(at * SR)
        out[:, i:i + x.shape[1]] += x
    return out


def main() -> int:
    fails: list[str] = []
    warns: list[str] = []
    files = sorted(p for p in SUMO.iterdir() if p.suffix in ('.wav', '.m4a'))
    rows = {}
    print('MEASURE (decoded from disk)', flush=True)
    for p in files:
        x = read_any(p)
        row = metrics(x)
        row['bytes'] = p.stat().st_size
        row['sha256'] = sha(p)
        rows[p.name] = row
        if row['TP'] > -1.5:
            fails.append(f'{p.name}: true peak {row["TP"]} dBTP > -1.5')
        print(f'  {p.name:24s} {row["seconds"]:6.2f}s  M {row["M"]:6.1f}  I {row["I"]:6.1f}  TP {row["TP"]:6.2f}'
              f'  rmsL {row["rms_L_dbfs"]:6.1f}  cenL {row["centroid_L_hz"]:5d}', flush=True)

    # duplicates inside the set (preflight B9)
    by: dict = {}
    for name, row in rows.items():
        by.setdefault(row['sha256'], []).append(name)
    dupes = [v for v in by.values() if len(v) > 1]
    if dupes:
        fails.append(f'byte-identical files inside the set: {dupes}')

    # ladders
    def ladder(names, label):
        out = []
        for a, b in zip(names, names[1:]):
            ra, rb = rows[a], rows[b]
            ok = rb['seconds'] > ra['seconds'] and rb['M'] > ra['M']
            out.append({'from': a, 'to': b, 'seconds': [ra['seconds'], rb['seconds']], 'M': [ra['M'], rb['M']], 'ok': ok})
            if not ok:
                fails.append(f'{label} does not climb {a} -> {b}: {ra["seconds"]}s/{ra["M"]} -> {rb["seconds"]}s/{rb["M"]}')
        return out

    ladders = {'scatter': ladder(SCATTER_LADDER, 'scatter ladder'), 'win': ladder(WIN_LADDER, 'win ladder')}
    stops = [f'reel_stop{s}.wav' for s in ('', '_b', '_c', '_d', '_e')]
    ladders['reel_stops_M'] = [rows[s]['M'] for s in stops]

    # runtime stacks: fanfare (its opening impact is the plaque's slam) + count
    # bed (+ the ducked score, + a crowd cheer the cast may raise)
    bed = read_any(SUMO / 'count_bed.wav')
    cheer_x = read_any(SUMO / 'crowd_cheer.wav')
    score = sum(read_any(SUMO / f'bgm_main_{s}.m4a')[:, int(0.5 * SR):int(0.5 * SR) + int(64 * SR)]
                for s in ('bed', 'percussion', 'lead'))
    stacks = {}
    prev = None
    for tier in ('big', 'superwin', 'mega', 'epic', 'max'):
        fan = read_any(SUMO / TIER_FILE[tier])
        cb = loop_play(bed, TIER_COUNT_S[tier] + 0.15)
        st_ = mix([(fan, 0), (cb, 0)])
        n = st_.shape[1]
        sc = np.concatenate([score] * (1 + n // score.shape[1]), axis=1)[:, :n] * 0.3  # duckMusic depth 0.3
        with_music = st_ + sc
        with_cheer = mix([(st_, 0), (cheer_x, 0)])
        L1, L2, L3 = loudness(st_), loudness(with_music), loudness(with_cheer)
        stacks[tier] = {'seconds': round(n / SR, 2), 'M': round(L1['M'], 1), 'S': round(L1['S'], 1),
                        'TP': round(true_peak(st_), 2), 'M_with_ducked_score': round(L2['M'], 1),
                        'TP_with_ducked_score': round(true_peak(with_music), 2),
                        'M_with_crowd_cheer': round(L3['M'], 1), 'TP_with_crowd_cheer': round(true_peak(with_cheer), 2)}
        if prev is not None and not (L1['M'] > prev):
            fails.append(f'win stack {tier} is not louder than the tier below ({L1["M"]:.1f} <= {prev:.1f})')
        prev = L1['M']
        if stacks[tier]['TP'] > -1.0:
            warns.append(f'stack {tier}: TP {stacks[tier]["TP"]} dBTP (the runtime limiter at -1 dB catches it)')
        print(f'  stack {tier:9s} {stacks[tier]}', flush=True)

    # cues the game fires together (same frame, or at the measured offsets in
    # TransitionAnimation / BanditMeter / bookEventHandlerMap)
    coinc = {}
    for label, parts in COINCIDENCES.items():
        x = together(parts)
        tp = round(true_peak(x), 2)
        coinc[label] = {'parts': [list(p_) for p_ in parts], 'TP': tp}
        if tp > -1.5:
            fails.append(f'coincidence {label}: {tp} dBTP > -1.5')
        print(f'  together {label:30s} TP {tp:6.2f}', flush=True)

    for label, parts in OTHER_PROFILES.items():
        tp = round(true_peak(together(parts)), 2)
        coinc['_profile: ' + label] = {'parts': [list(p_) for p_ in parts], 'TP': tp, 'gated': False}
        print(f'  profile  {label:52s} TP {tp:6.2f}', flush=True)
        if tp > -1.5:
            warns.append(f'{label}: {tp} dBTP (not gated; the output limiter at -1 dB covers it)')

    # information only: the same board sequences with NO runtime ducking,
    # across every landing offset 0-250 ms - what the output limiter is for
    worst = []
    for land in ('rikishi_land.wav', 'medal_land.wav', 'scatter_5.wav'):
        tps = [(true_peak(mix([(read_any(SUMO / 'reel_stop_d.wav'), 0), (read_any(SUMO / land), o),
                               (read_any(SUMO / 'reel_stop_e.wav'), STOP_GAP), (read_any(SUMO / land), STOP_GAP + o)])), o)
               for o in np.arange(0.0, 0.26, 0.02)]
        tp, o = max(tps)
        worst.append({'landing': land, 'worst_TP_without_ducking': round(tp, 2), 'at_offset_s': round(float(o), 2)})
        if tp > -1.0:
            warns.append(f'without the runtime duck, two {land} landings can reach {tp:.2f} dBTP (offset {o:.2f}s) - '
                         'the output limiter (-1 dB) catches it')
    coinc['_worst_case_scan_no_ducking'] = worst

    # loops: WAV seams and music stems
    loops = {}
    for name in ('reel_tension.wav', 'count_bed.wav'):
        x = read_any(SUMO / name)
        d = np.abs(np.diff(x[0]))
        wrap = abs(x[0, 0] - x[0, -1])
        w = int(0.02 * SR)
        e_end = np.sqrt(np.mean(x[0, -w:] ** 2)) + 1e-12
        e_start = np.sqrt(np.mean(x[0, :w] ** 2)) + 1e-12
        loops[name] = {'seconds': rows[name]['seconds'], 'wrap_step': round(float(wrap), 5),
                       'p99_step': round(float(np.percentile(d, 99)), 5),
                       'edge_rms_ratio_db': round(float(20 * np.log10(e_start / e_end)), 1)}
        if wrap > 4 * np.percentile(d, 99.9):
            fails.append(f'{name}: the loop seam jumps {wrap:.4f}, more than any ordinary step')
    svelte = SOUND_SVELTE.read_text() if SOUND_SVELTE.exists() else ''
    from generate_sumo_music import LOOPS, PAD, STEMS
    for score_name, stems in STEMS.items():
        mode = 'base' if score_name == 'bgm_main' else 'freespin'
        m = re.search(mode + r":\s*\{\s*loop:\s*([0-9.]+)", svelte)
        table = float(m.group(1)) if m else None
        if table is None or abs(table - LOOPS[score_name]) > 1e-6:
            fails.append(f'Sound.svelte MUSIC.{mode}.loop = {table}, generator loop = {LOOPS[score_name]}')
        dec_sum = None
        for s in stems:
            name = f'{score_name}_{s}.m4a'
            x = read_any(SUMO / name)
            p, L = int(PAD * SR), int(LOOPS[score_name] * SR)
            w = int(0.25 * SR)
            a = x[:, p + L - w:p + L + w]
            b = x[:, p - w:p + w]
            k = min(a.shape[1], b.shape[1])
            err = np.sqrt(np.mean((a[:, :k] - b[:, :k]) ** 2)) / (np.sqrt(np.mean(b[:, :k] ** 2)) + 1e-12)
            seam_db = float(20 * np.log10(err + 1e-12))
            # what the browser plays at the wrap is ... x[p+L-1] -> x[p] ...; what
            # the music itself does there is x[p+L-1] -> x[p+L] (the pad holds
            # the loop's start). The click, if any, is the difference.
            step_ = float(np.max(np.abs(x[:, p] - x[:, p + L])))
            d = np.abs(np.diff(x[:, p:p + L], axis=1))
            p999 = float(np.percentile(d, 99.9))
            loops[name] = {'loop_seconds': LOOPS[score_name], 'pad_seconds': PAD, 'decoded_seconds': rows[name]['seconds'],
                           'loop_seconds_in_Sound_svelte': table, 'wrap_window_mismatch_db': round(seam_db, 1),
                           'wrap_error': round(step_, 5), 'p999_step': round(p999, 5)}
            # the windows either side of the wrap hold the same music; what is
            # left is AAC noise (larger on transients). A misplaced loop point
            # would give ~0 dB here, and a click a step far above normal.
            if seam_db > -10:
                fails.append(f'{name}: the wrap at PAD+L does not hold the loop start ({seam_db:.1f} dB) - misaligned loop')
            if step_ > p999:
                fails.append(f'{name}: the jump across the wrap ({step_:.4f}) is bigger than an ordinary step ({p999:.4f})')
            body = x[:, p:p + L]
            dec_sum = body if dec_sum is None else dec_sum + body
        Lm = loudness(dec_sum)
        loops[f'{score_name}__decoded_full_mix'] = {'I': round(Lm['I'], 1), 'TP': round(true_peak(dec_sum), 2)}
        if true_peak(dec_sum) > -1.5:
            fails.append(f'{score_name} decoded full mix TP {true_peak(dec_sum):.2f} > -1.5')
        print(f'  {score_name} decoded full mix: I {Lm["I"]:.1f} TP {true_peak(dec_sum):.2f}', flush=True)

    # reuse: nothing under static/assets/audio may equal another game's file
    mine = {}
    for p in AUDIO.rglob('*'):
        if p.is_file() and p.suffix.lower() in AUDIO_EXT:
            mine[sha(p)] = str(p.relative_to(APP))
    mine_md5 = {md5(p): str(p.relative_to(APP)) for p in AUDIO.rglob('*') if p.is_file() and p.suffix.lower() in AUDIO_EXT}
    sushi = WORKTREE_APPS / 'SushiMonkey/static/assets/audio'
    sushi_md5 = {md5(p) for p in sushi.rglob('*') if p.is_file() and p.suffix.lower() in AUDIO_EXT}
    same_sushi = sorted(mine_md5[h] for h in set(mine_md5) & sushi_md5)
    if same_sushi:
        fails.append(f'md5-identical to SushiMonkey static audio: {same_sushi}')
    others: dict = {}
    roots = [d / 'static/assets/audio' for d in WORKTREE_APPS.iterdir() if d.is_dir() and d.name != APP.name]
    roots += [d / 'frontend' for d in UPLOAD.iterdir() if d.is_dir() and d.name != 'SumoMonkey' and not d.name.startswith('_')]
    for root in roots:
        if not root.is_dir():
            continue
        for p in root.rglob('*'):
            if p.is_file() and p.suffix.lower() in AUDIO_EXT and p.stat().st_size < 40_000_000:
                others.setdefault(sha(p), set()).add(('apps/' + root.parts[-4]) if root.name == 'audio' else ('upload/' + root.parts[-2]))
    same_other = sorted(f'{mine[h]} == {sorted(others[h])}' for h in set(mine) & set(others))
    if same_other:
        fails.append(f'byte-identical to another game: {same_other}')
    reuse = {'compared_against': sorted({str(r) for r in roots if r.is_dir()} | {str(sushi)}),
             'files_checked': len(mine), 'identical_to_sushi_md5': same_sushi, 'identical_to_other_games': same_other}
    print(f'  reuse: {len(mine)} files vs SushiMonkey + {len(roots)} other trees/packages -> '
          f'{len(same_sushi) + len(same_other)} identical', flush=True)

    REPORT.write_text(json.dumps({
        'method': 'decoded from disk; BS.1770-4 power-summed I/M/S; TP 4x oversampled; RMS and centroid on the left '
                  'channel only; phone_M = momentary max after a 350 Hz high-pass',
        'files': rows, 'ladders': ladders, 'win_stacks': stacks, 'together': coinc, 'loops': loops, 'reuse': reuse,
        'duplicates': dupes, 'fails': fails, 'warnings': warns}, indent=1, ensure_ascii=False) + '\n')
    for w_ in warns:
        print('WARN', w_)
    for f_ in fails:
        print('FAIL', f_)
    print('report:', REPORT, '-', 'FAIL' if fails else 'PASS', flush=True)
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
