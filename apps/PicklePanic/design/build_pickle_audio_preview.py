"""Audition reel for the v3 sound set: every cue OLD then NEW, in game order.

    /Applications/anaconda3/bin/python3 design/build_pickle_audio_preview.py

Writes design/audio_preview_2026-11-18.m4a and design/audio_preview_2026-11-18.md
(the order, with timestamps, in Traditional Chinese). The reel and the index
come from the same list, so they cannot drift apart.

Each pair: one low blip, the OLD version, ~1 s, two high blips, the NEW
version. Cues are mixed the way the game fires them (the stacks), at the
volumes each Sound.svelte gives them: old volumes from the backed-up
design/_audio_backup_1118/Sound.svelte.orig, new from src/components/Sound.svelte.
New pitch steps (coin climb, wake ticks, Cook rungs) are rendered as Web Audio
plays them (rate = pitch). The old <audio> elements time-stretched with pitch
preserved, so old rates are rendered at 1. Music: 30 s of each score (all
stems up), old then new. No ffmpeg on this Mac: encoded with afconvert.
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from measure_pickle_audio import read_any  # noqa: E402

APP = Path(__file__).resolve().parents[1]
OLD = APP / 'design/_audio_backup_1118/pickle'
NEW = APP / 'static/assets/audio/pickle'
OUT_M4A = APP / 'design/audio_preview_2026-11-18.m4a'
OUT_MD = APP / 'design/audio_preview_2026-11-18.md'
SR = 48000
_cache: dict = {}


def load(d: Path, f: str) -> np.ndarray:
    key = (str(d), f)
    if key not in _cache:
        _cache[key] = read_any(d / f)
    return _cache[key]


def rate_shift(x: np.ndarray, rate: float) -> np.ndarray:
    if abs(rate - 1) < 1e-6:
        return x
    n = int(x.shape[1] / rate)
    src = np.arange(n) * rate
    return np.vstack([np.interp(src, np.arange(x.shape[1]), x[c]) for c in range(2)])


def stack(d: Path, parts) -> np.ndarray:
    """parts: (file, gain, at[, length[, rate]]) - length cuts with a 0.25 s
    fade (a stopped loop), and loops a short file to reach it."""
    sigs = []
    for p in parts:
        f, g, at = p[:3]
        length = p[3] if len(p) > 3 else None
        rate = p[4] if len(p) > 4 else 1.0
        x = rate_shift(load(d, f), rate)
        if length is not None:
            k, fo = int(length * SR), int(0.25 * SR)
            x = np.concatenate([x] * (1 + (k + fo) // x.shape[1]), axis=1)[:, :k + fo].copy()
            x[:, k:] *= np.linspace(1, 0, x.shape[1] - k)
        sigs.append((x * g, int(round(at * SR))))
    n = max(x.shape[1] + i for x, i in sigs)
    out = np.zeros((2, n))
    for x, i in sigs:
        out[:, i:i + x.shape[1]] += x
    return out


def music(d: Path, stems, loop_seconds: float, seconds: float = 30.0, offset: float = 0.0) -> np.ndarray:
    pad = int(0.5 * SR)
    xs = []
    for f, g in stems:
        x = load(d, f)[:, pad:pad + int(loop_seconds * SR)]
        xs.append(g * x)
    x = sum(xs)
    i0 = int(offset * SR)
    x = np.concatenate([x, x], axis=1)[:, i0:i0 + int(seconds * SR)].copy()
    f = int(1.0 * SR)
    x[:, :f] *= np.linspace(0, 1, f)
    x[:, -f:] *= np.linspace(1, 0, f)
    return x


def blip(count: int) -> np.ndarray:
    f = 440.0 if count == 1 else 880.0
    t = np.arange(int(0.07 * SR)) / SR
    b = np.sin(2 * np.pi * f * t) * np.hanning(len(t)) * 0.05
    gap = np.zeros(int(0.06 * SR))
    one = np.concatenate([b, gap])
    m = np.concatenate([one] * count + [np.zeros(int(0.25 * SR))])
    return np.vstack([m, m])


SPIN = [0.0]
STOPS_AT = [0.55, 0.8, 1.05, 1.3, 1.55]

# (中文說明, old parts or None, new parts)
ITEMS = [
    ('介面', None, None),
    ('滑鼠移到按鈕上（三種輪替）', [('hover.wav', .5, 0), ('hover_b.wav', .5, .45), ('hover_c.wav', .5, .9)],
     [('hover.wav', 1, 0), ('hover_b.wav', 1, .45), ('hover_c.wav', 1, .9)]),
    ('一般按鈕（三種輪替）', [('btn.wav', .7, 0), ('btn_b.wav', .7, .5), ('btn_c.wav', .7, 1.0)],
     [('btn.wav', 1, 0), ('btn_b.wav', 1, .5), ('btn_c.wav', 1, 1.0)]),
    ('按下旋轉（三種輪替）', [('spin.wav', .9, 0), ('spin_b.wav', .9, 1.1), ('spin_c.wav', .9, 2.2)],
     [('spin.wav', 1, 0), ('spin_b.wav', 1, 1.1), ('spin_c.wav', 1, 2.2)]),
    ('按「購買」打開購買選單', [('safe_open.wav', .8, 0)], [('safe_open.wav', 1, 0)]),
    ('在購買選單點選一個方案（舊版無聲，新增）', None, [('buy_pick.wav', 1, 0)]),
    ('確認購買（舊版只是一般按鈕聲）', [('btn.wav', .7, 0)], [('buy_confirm.wav', 1, 0)]),
    ('轉輪', None, None),
    ('五輪依序停下（新版每輪一個音，E-G-A-B-D 往上、越來越重）',
     [('reel_stop.wav', 1, STOPS_AT[0]), ('reel_stop_b.wav', 1, STOPS_AT[1]), ('reel_stop_c.wav', 1, STOPS_AT[2]),
      ('reel_stop.wav', 1, STOPS_AT[3]), ('reel_stop_b.wav', 1, STOPS_AT[4])],
     [('reel_stop.wav', 1, STOPS_AT[0]), ('reel_stop_b.wav', 1, STOPS_AT[1]), ('reel_stop_c.wav', 1, STOPS_AT[2]),
      ('reel_stop_d.wav', 1, STOPS_AT[3]), ('reel_stop_e.wav', 1, STOPS_AT[4])]),
    ('聽牌（期待）循環聲，約 6 秒', [('reel_tension.wav', .8, 0, 6.0)], [('reel_tension.wav', 1, 0, 6.0)]),
    ('落地', None, None),
    ('廚師（Wild）落地', [('bandit_land.wav', 1, 0)], [('bandit_land.wav', 1, 0)]),
    ('醃黃瓜罐落地（三種輪替）', [('sack_land.wav', .55, 0), ('sack_land_b.wav', .55, .7), ('sack_land_c.wav', .55, 1.4)],
     [('sack_land.wav', 1, 0), ('sack_land_b.wav', 1, .7), ('sack_land_c.wav', 1, 1.4)]),
    ('點餐鈴（Scatter）第 1 到第 5 個依序落地', [(f'scatter_{k}.wav', 1, 0.9 * (k - 1)) for k in range(1, 6)],
     [(f'scatter_{k}.wav', 1, 0.9 * (k - 1)) for k in range(1, 6)]),
    ('得獎', None, None),
    ('一般中獎（新版加上逐輪亮起的小敲擊）', [('win_small.m4a', 1, 0)],
     [('win_small.m4a', 1, 0)] + [('win_tick.wav', 1, 0.09 * i, None, 2 ** ([0, 3, 5, 7, 10][i] / 12)) for i in range(5)]),
    ('中等中獎（Nice／Substantial；舊版無聲，新增收銀機）', None, [('win_mid.m4a', 1, 0)]),
    ('BIG WIN（大獎牌落下＋音樂＋數錢底聲）', [('bigwin_slam.wav', 1, 0), ('win_big.m4a', .8, 0), ('bill_counter.wav', .7, 0, 3.1)],
     [('bigwin_slam.wav', 1, 0), ('win_big.m4a', 1, 0), ('bill_counter.wav', 1, 0, 1.95)]),
    ('SUPER WIN', [('bigwin_slam.wav', 1, 0), ('win_super.m4a', .8, 0), ('bill_counter.wav', .7, 0, 4.29)],
     [('bigwin_slam.wav', 1, 0), ('win_super.m4a', 1, 0), ('bill_counter.wav', 1, 0, 3.75)]),
    ('MEGA WIN', [('bigwin_slam.wav', 1, 0), ('win_mega.m4a', .82, 0), ('bill_counter.wav', .7, 0, 4.29)],
     [('bigwin_slam.wav', 1, 0), ('win_mega.m4a', 1, 0), ('bill_counter.wav', 1, 0, 3.75)]),
    ('EPIC WIN', [('bigwin_slam.wav', 1, 0), ('win_epic.m4a', .85, 0), ('bill_counter.wav', .7, 0, 4.29)],
     [('bigwin_slam.wav', 1, 0), ('win_epic.m4a', 1, 0), ('bill_counter.wav', 1, 0, 7.15)]),
    ('MAX WIN', [('bigwin_slam.wav', 1, 0), ('win_max.m4a', .88, 0), ('bill_counter.wav', .7, 0, 4.29)],
     [('bigwin_slam.wav', 1, 0), ('win_max.m4a', 1, 0), ('bill_counter.wav', 1, 0, 9.15)]),
    ('達到 10,000 倍上限', [('win_cap.m4a', 1, 0)], [('win_cap.m4a', 1, 0)]),
    ('收集（廚師收走罐子）', None, None),
    ('廚師出動→開罐→六罐依序入帳→蓋章（新版入帳音一罐比一罐高）',
     [('bandit_land.wav', .8, 0), ('collect_grab.wav', .8, .5)] + [(['coin_in.wav', 'coin_in_b.wav', 'coin_in_c.wav'][i % 3], .7, .8 + .18 * i) for i in range(6)] + [('collect_stamp.wav', .9, 2.0)],
     [('bandit_land.wav', 1, 0), ('collect_grab.wav', 1, .5)] + [(['coin_in.wav', 'coin_in_b.wav', 'coin_in_c.wav'][i % 3], 1, .8 + .18 * i, None, 2 ** ([0, 2, 3, 5, 7, 12][i] / 12)) for i in range(6)] + [('collect_stamp.wav', 1, 2.0)]),
    ('免費遊戲', None, None),
    ('三個點餐鈴觸發：全廚房警鈴（3 秒）→ 確認的喇叭聲', [('alarm_bell.wav', 1, 0), ('alarm_trip.wav', 1, 3.0)],
     [('alarm_bell.wav', 1, 0), ('alarm_trip.wav', 1, 3.0)]),
    ('轉場鐵門：滑動→撞上→轉輪上鎖→洩氣→打開',
     [('door_slide.wav', .8, 0), ('door_clack.wav', 1, .38), ('safe_open.wav', .7, .5), ('door_steam.wav', .7, .7), ('door_open.wav', .7, 2.0)],
     [('door_slide.wav', 1, 0), ('door_clack.wav', 1, .38), ('door_lock.wav', 1, .5), ('door_steam.wav', 1, .7), ('door_open.wav', 1, 2.0)]),
    ('免費遊戲開場', [('fs_intro.m4a', 1, 0)], [('fs_intro.m4a', 1, 0)]),
    ('蓋上免費次數的印章', [('shutter_slam.wav', .9, 0)], [('shutter_slam.wav', 1, 0)]),
    ('廚師計量表升級（第 1、2、3 階）',
     [('tumbler_up.wav', .48, 0), ('tumbler_up.wav', .61, 1.6), ('tumbler_up.wav', .74, 3.2)],
     [('tumbler_up.wav', 1, 0), ('tumbler_up.wav', 1, 1.6, None, 2 ** (5 / 12)), ('tumbler_up.wav', 1, 3.2, None, 2 ** (7 / 12))]),
    ('廚師大砍（升級過場：舉刀→砍下）', [('sack_throw.wav', .9, 0), ('shutter_slam.wav', .9, .25), ('collect_stamp.wav', .6, .25)],
     [('sack_throw.wav', 1, 0), ('cook_chop.wav', 1, .25)]),
    ('免費遊戲結束、總額面板（沒達到大獎級）', [('cash_register.wav', 1, 0), ('fs_outro.wav', .9, 0)],
     [('cash_register.wav', 1, 0), ('fs_outro.wav', 1, 0)]),
    ('角色聲音（真人錄音，只重新混音）', None, None),
    ('老闆大笑', [('voice_laugh.wav', 1, 0)], [('voice_laugh.wav', 1, 0)]),
    ('老闆用力聲', [('voice_hup.wav', .8, 0)], [('voice_hup.wav', .8, 0)]),
    ('辣廚師大笑', [('voice_laugh_fg.wav', 1, 0)], [('voice_laugh_fg.wav', 1, 0)]),
    ('辣廚師用力聲', [('voice_hup_fg.wav', .8, 0)], [('voice_hup_fg.wav', .8, 0)]),
]

MUSIC_ITEMS = [
    ('主遊戲配樂 30 秒（轉動中，全部聲部）',
     ([('bgm_main_bed.m4a', 1), ('bgm_main_percussion.m4a', 1), ('bgm_main_lead.m4a', 1)], 60.952381),
     ([('bgm_main_bed.m4a', 1), ('bgm_main_percussion.m4a', 1), ('bgm_main_lead.m4a', 1)], 64.8)),
    ('免費遊戲配樂 30 秒（計量表第 2 階以上，全部聲部）',
     ([('bgm_fs_bed.m4a', 1), ('bgm_fs_l2.m4a', 1), ('bgm_fs_l3.m4a', 1)], 64.0),
     ([('bgm_fs_bed.m4a', 1), ('bgm_fs_l2.m4a', 1), ('bgm_fs_l3.m4a', 1)], 66.0)),
]


def context_demo(d: Path, new: bool) -> np.ndarray:
    """14 s of the base game as it plays: music (spinning) under two spins,
    the second paying with a Cook on reel 3."""
    loop = 64.8 if new else 60.952381
    m = music(d, [('bgm_main_bed.m4a', 1), ('bgm_main_percussion.m4a', 1), ('bgm_main_lead.m4a', 1)], loop, 14.0, 8.0)
    stops_new = ['reel_stop.wav', 'reel_stop_b.wav', 'reel_stop_c.wav', 'reel_stop_d.wav', 'reel_stop_e.wav']
    stops_old = ['reel_stop.wav', 'reel_stop_b.wav', 'reel_stop_c.wav', 'reel_stop.wav', 'reel_stop_b.wav']
    stops = stops_new if new else stops_old
    parts = []
    for t0 in (1.5, 6.5):
        parts.append(('spin.wav', 1 if new else .9, t0))
        for i, s in enumerate(stops):
            parts.append((s, 1, t0 + STOPS_AT[i]))
    parts.append(('bandit_land.wav', 1 if new else .8, 6.5 + STOPS_AT[2] + 0.01))
    parts.append(('win_small.m4a', 1, 8.6))
    if new:
        parts += [('win_tick.wav', 1, 8.6 + 0.09 * i, None, 2 ** ([0, 3, 5, 7, 10][i] / 12)) for i in range(4)]
        parts.append(('win_mid.m4a', 1, 9.2))
    x = stack(d, parts)
    out = m.copy()
    k = min(out.shape[1], x.shape[1])
    out[:, :k] += x[:, :k]
    return out


def mmss(t: float) -> str:
    return f'{int(t // 60):02d}:{t % 60:04.1f}'


def main():
    chunks = []
    lines = ['# Pickle Panic 音效試聽 2026-11-18（舊 → 新）', '',
             '檔案：`design/audio_preview_2026-11-18.m4a`。每一組先「一聲低嗶」播舊版，停約 1 秒，再「兩聲高嗶」播新版。'
             '音量照遊戲裡實際的設定混好（同一刻會一起響的聲音一起播）。新版的音高變化（入帳越來越高、逐輪敲擊、計量表升級）'
             '照新程式的播法做；舊版的 `<audio>` 播放速率只會變快慢不變音高，所以舊版一律照原速。'
             '舊版沒有聲音的時刻，只播新版（標「新增」）。', '',
             '| 時間（舊） | 時間（新） | 內容 |', '|---|---|---|']
    t = 0.0

    def put(x):
        nonlocal t
        chunks.append(x)
        t += x.shape[1] / SR

    def gap(s):
        put(np.zeros((2, int(s * SR))))

    put(np.zeros((2, int(0.5 * SR))))
    for label, old, new in ITEMS:
        if old is None and new is None:
            lines.append(f'|  |  | **{label}** |')
            continue
        t_old = '—'
        if old is not None:
            put(blip(1))
            t_old = mmss(t)
            put(stack(OLD, old))
            gap(1.0)
        put(blip(2))
        t_new = mmss(t)
        put(stack(NEW, new))
        gap(1.6)
        lines.append(f'| {t_old} | {t_new} | {label} |')
    lines.append('|  |  | **配樂** |')
    for label, (o_st, o_loop), (n_st, n_loop) in MUSIC_ITEMS:
        put(blip(1))
        t_old = mmss(t)
        put(music(OLD, o_st, o_loop))
        gap(1.0)
        put(blip(2))
        t_new = mmss(t)
        put(music(NEW, n_st, n_loop))
        gap(1.6)
        lines.append(f'| {t_old} | {t_new} | {label} |')
    lines.append('|  |  | **實際情境（配樂＋兩次旋轉，第二次第 3 輪出廚師並中獎）** |')
    put(blip(1))
    t_old = mmss(t)
    put(context_demo(OLD, False))
    gap(1.0)
    put(blip(2))
    t_new = mmss(t)
    put(context_demo(NEW, True))
    gap(1.0)
    lines.append(f'| {t_old} | {t_new} | 主遊戲 14 秒：配樂、按旋轉、五輪停、廚師落地、中獎 |')
    reel = np.concatenate(chunks, axis=1)
    peak = np.max(np.abs(reel))
    if peak > 0.89:  # the old stacks clip; keep the reel itself clean
        reel *= 0.89 / peak
    lines += ['', f'總長 {mmss(reel.shape[1] / SR)}。'
              + (f'整段統一降了 {-20 * np.log10(0.89 / peak):.1f} dB（舊版的大獎疊在一起會超過 0 dB），新舊相對音量不變。' if peak > 0.89 else ''),
              '', '量測表（響度、真峰值、長度，新舊對照）：`design/audio_measure_2026-11-18.md`。']
    with tempfile.TemporaryDirectory() as d:
        wav = Path(d) / 'reel.wav'
        from generate_pickle_audio_v3 import write_wav
        write_wav(wav, reel)
        subprocess.run(['afconvert', '-f', 'm4af', '-d', 'aac', '-b', '192000', '-q', '127', str(wav), str(OUT_M4A)], check=True)
    OUT_MD.write_text('\n'.join(lines) + '\n')
    print(f'{OUT_M4A} {reel.shape[1] / SR:.1f}s, peak scale {min(1, 0.89 / peak):.3f}')


if __name__ == '__main__':
    main()
