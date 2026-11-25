"""Listening reel for the Sumo Monkey sound set (2026-11-19): every cue, in
game order, one after another, with an index of timestamps.

    /Applications/anaconda3/bin/python3 design/build_sumo_audio_preview.py

Writes design/audio_preview_sumo_2026-11-19.m4a and .md (Traditional Chinese).
The reel and the index come from one list, so they cannot drift apart.

Each item: one short blip, ~0.3 s, the cue (or the stack the game plays at
that moment), a gap. Stacks use the volumes Sound.svelte gives them (all 1);
pitch steps (medallions climbing, card pops climbing, meter rungs E/A/B) are
rendered the way Web Audio plays a playbackRate - pitch AND speed. Loops
(anticipation, count-up bed) play for the time the game holds them and fade
out over 0.25 s like stopCnLoop. Music: the stems as Sound.svelte mixes them
in each state. Nothing here is a new sound; it only arranges the files in
static/assets/audio/sumo. No ffmpeg on this Mac: encoded with afconvert.
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from measure_sumo_audio import read_any  # noqa: E402

APP = Path(__file__).resolve().parents[1]
SUMO = APP / 'static/assets/audio/sumo'
OUT_M4A = APP / 'design/audio_preview_sumo_2026-11-19.m4a'
OUT_MD = APP / 'design/audio_preview_sumo_2026-11-19.md'
SR = 48000
PAD = 0.5
LOOP = 64.0


def rate_shift(x: np.ndarray, rate: float) -> np.ndarray:
    if abs(rate - 1) < 1e-6:
        return x
    n = int(x.shape[1] / rate)
    src = np.arange(n) * rate
    return np.vstack([np.interp(src, np.arange(x.shape[1]), x[c]) for c in range(2)])


def semis(n: float) -> float:
    return 2 ** (n / 12)


def stack(parts) -> np.ndarray:
    """parts: (file, gain, at[, hold_seconds[, rate]]) - hold loops a file for
    that long and fades it out over 0.25 s (stopCnLoop)."""
    sigs = []
    for p in parts:
        f, g, at = p[:3]
        hold = p[3] if len(p) > 3 else None
        rate = p[4] if len(p) > 4 else 1.0
        x = rate_shift(read_any(SUMO / f), rate)
        if hold is not None:
            k, fo = int(hold * SR), int(0.25 * SR)
            x = np.concatenate([x] * (1 + (k + fo) // x.shape[1]), axis=1)[:, :k + fo].copy()
            x[:, k:] *= np.exp(np.linspace(0, np.log(1e-4), x.shape[1] - k))[None, :]
        sigs.append((x * g, int(round(at * SR))))
    n = max(x.shape[1] + i for x, i in sigs)
    out = np.zeros((2, n))
    for x, i in sigs:
        out[:, i:i + x.shape[1]] += x
    return out


def music(stems, seconds: float = 30.0, offset: float = 0.0) -> np.ndarray:
    p = int(PAD * SR)
    x = sum(g * read_any(SUMO / f)[:, p:p + int(LOOP * SR)] for f, g in stems)
    i0 = int(offset * SR)
    x = np.concatenate([x, x], axis=1)[:, i0:i0 + int(seconds * SR)].copy()
    f = int(1.0 * SR)
    x[:, :f] *= np.linspace(0, 1, f)
    x[:, -f:] *= np.linspace(1, 0, f)
    return x


def blip() -> np.ndarray:
    t = np.arange(int(0.06 * SR)) / SR
    b = np.sin(2 * np.pi * 880.0 * t) * np.hanning(len(t)) * 0.04
    m = np.concatenate([b, np.zeros(int(0.3 * SR))])
    return np.vstack([m, m])


STOPS_AT = [0.55, 0.8, 1.05, 1.3, 1.55]
STOPS = ['reel_stop.wav', 'reel_stop_b.wav', 'reel_stop_c.wav', 'reel_stop_d.wav', 'reel_stop_e.wav']
POP = [0, 3, 5, 7, 10, 12, 15, 17]
COIN = [0, 3, 5, 7, 10, 12, 15, 17, 19, 22]
RUNG = [0, 5, 7]
TIERS = [('BIG WIN', 'win_big.m4a', 1.8), ('SUPER WIN', 'win_super.m4a', 3.6), ('MEGA WIN', 'win_mega.m4a', 3.6),
         ('EPIC WIN', 'win_epic.m4a', 7.0), ('MAX WIN', 'win_max.m4a', 9.0)]

# (中文說明, parts) - parts None = a heading
ITEMS = [
    ('介面', None),
    ('一般按鈕（三種輪替：檜木塊敲擊）', [('btn.wav', 1, 0), ('btn_b.wav', 1, .5), ('btn_c.wav', 1, 1.0)]),
    ('按下旋轉（三種輪替：行司軍配一揮＋締太鼓「咚咔」）', [('spin.wav', 1, 0), ('spin_b.wav', 1, 1.2), ('spin_c.wav', 1, 2.4)]),
    ('按「購買」打開購買選單（拉門滑開＋門閂＋鈴）', [('buy_open.wav', 1, 0)]),
    ('在購買選單點選一個方案（軍配輕揮＋木牌）', [('buy_pick.wav', 1, 0)]),
    ('確認購買（拍子木「鏘、鏘」＋大太鼓＋場內「喔」）', [('buy_confirm.wav', 1, 0)]),
    ('轉輪', None),
    ('五輪依序停下（每輪一個太鼓音，E-G-A-B-D 往上、越來越重）', [(s, 1, a) for s, a in zip(STOPS, STOPS_AT)]),
    ('聽牌（期待）循環聲，約 6 秒（締太鼓滾奏＋心跳大太鼓＋尺八）', [('reel_tension.wav', 1, 0, 6.0)]),
    ('落地', None),
    ('力士（Wild）落地（踏土＋腰帶拍擊＋太鼓＋鉦）', [('rikishi_land.wav', 1, 0)]),
    ('獎章（P）落地（三種輪替）', [('medal_land.wav', 1, 0), ('medal_land_b.wav', 1, .7), ('medal_land_c.wav', 1, 1.4)]),
    ('鳥居（Scatter）第 1 到第 5 個依序落地（音越來越高、越來越長、越來越滿）',
     [(f'scatter_{k}.wav', 1, 1.0 * (k - 1)) for k in range(1, 6)]),
    ('得獎', None),
    ('一般中獎＋得獎牌卡一張張彈出（卡片音 E-G-A-B-D 往上爬）',
     [('win_small.wav', 1, 0)] + [('win_pop.wav', 1, 0.09 * i, None, semis(POP[i])) for i in range(5)]),
    ('中等中獎（Nice／Substantial：一般中獎後接著琴的上行＋太鼓）', [('win_small.wav', 1, 0), ('win_mid.m4a', 1, 0.6)]),
] + [(f'{label}（大獎牌落下＋本級配樂＋數錢底聲 {count:g} 秒）',
      [(f, 1, 0), ('count_bed.wav', 1, 0, count + 0.15)]) for label, f, count in TIERS] + [
    ('達到 10,000 倍上限', [('win_cap.m4a', 1, 0)]),
    ('收集（力士收走獎章）', None),
    ('力士出動→抓住→六枚獎章依序入帳（一枚比一枚高）→蓋印',
     [('rikishi_land.wav', 1, 0), ('grab.wav', 1, .5)] +
     [(['medal_in.wav', 'medal_in_b.wav', 'medal_in_c.wav'][i % 3], 1, .8 + .18 * i, None, semis(COIN[i])) for i in range(6)] +
     [('hanko.wav', 1, 2.0)]),
    ('收集的其他輪替（抓腰帶 ×3、蓋印 ×3）', [('grab.wav', 1, 0), ('grab_b.wav', 1, .7), ('grab_c.wav', 1, 1.4),
                                     ('hanko.wav', 1, 2.3), ('hanko_b.wav', 1, 3.2), ('hanko_c.wav', 1, 4.1)]),
    ('計量／期待開始的小木聲（三種輪替）', [('tick.wav', 1, 0), ('tick_b.wav', 1, .35), ('tick_c.wav', 1, .7)]),
    ('免費遊戲', None),
    ('三個鳥居觸發：太鼓櫓呼出（3 秒，拍子木越打越快）→ 確認的大鼓＋歡呼',
     [('drum_call.m4a', 1, 0), ('drum_call_hit.wav', 1, 3.0)]),
    ('轉場：丟出旋轉的獎章→木門滑動→撞上→打開',
     [('throw_whoosh.wav', 1, 0), ('door_slide.wav', 1, 0.6), ('door_clack.wav', 1, 1.08), ('door_open.wav', 1, 2.4)]),
    ('免費遊戲開場（A 調：琴由高往下、太鼓、尺八、全體落在 A）', [('fs_intro.m4a', 1, 0)]),
    ('蓋上免費次數的印章', [('fs_stamp.wav', 1, 0)]),
    ('土俵升高一排（第 1、2、3 階：E、A、B）',
     [('ladder_up.wav', 1, 0), ('ladder_up.wav', 1, 2.4, None, semis(5)), ('ladder_up.wav', 1, 4.8, None, semis(7))]),
    ('計量升級→ DOSUKOI 插畫：升級聲→蓄力→一掌拍下', [('meter_rung.wav', 1, 0), ('rikishi_windup.wav', 1, 1.0), ('dosukoi_hit.wav', 1, 1.25)]),
    ('免費遊戲結束、總額面板（懸賞金＋獎章雨＋歡呼）', [('kensho_panel.wav', 1, 0)]),
    ('新的四個 cue（給角色動作用）', None),
    ('sfx_shiko_stomp：四股踏地（兩種輪替）', [('shiko_stomp.wav', 1, 0), ('shiko_stomp_b.wav', 1, 1.0)]),
    ('sfx_salt_throw：撒鹽（兩種輪替）', [('salt_throw.wav', 1, 0), ('salt_throw_b.wav', 1, 1.5)]),
    ('sfx_crowd_cheer：場內歡呼（兩種輪替）', [('crowd_cheer.wav', 1, 0), ('crowd_cheer_b.wav', 1, 3.0)]),
    ('sfx_win_pop：牌卡彈出（連續彈出時一聲比一聲高；同一格畫面只響一聲）',
     [('win_pop.wav', 1, 0.12 * i, None, semis(POP[i])) for i in range(8)]),
]

MAIN_ALL = [('bgm_main_bed.m4a', 1), ('bgm_main_percussion.m4a', 1), ('bgm_main_lead.m4a', 1)]
MUSIC_ITEMS = [
    ('主遊戲配樂 30 秒（轉動中，全部聲部：大太鼓、締太鼓、三味線、尺八、琴）', MAIN_ALL, 30.0, 0.0),
    ('主遊戲配樂 16 秒（閒置 30 秒後：只剩鼓組與低音）', [('bgm_main_bed.m4a', 1), ('bgm_main_percussion.m4a', 0.45)], 16.0, 0.0),
    ('主遊戲配樂 20 秒（中段：尺八主旋律）', MAIN_ALL, 20.0, 16.0),
    ('免費遊戲配樂 20 秒（計量 0 階：鼓組＋三味線）', [('bgm_fs_bed.m4a', 1), ('bgm_fs_l2.m4a', 0.65)], 20.0, 0.0),
    ('免費遊戲配樂 30 秒（計量 2 階以上：全部聲部）',
     [('bgm_fs_bed.m4a', 1), ('bgm_fs_l2.m4a', 1), ('bgm_fs_l3.m4a', 1)], 30.0, 12.8),
]


def context_demo() -> np.ndarray:
    """14 s of the base game: the score (spinning) under two spins, the second
    landing a Rikishi on reel 3 and paying."""
    m = music(MAIN_ALL, 14.0, 6.0)
    parts = []
    for t0 in (1.5, 6.5):
        parts.append(('spin.wav', 1, t0))
        for s, a in zip(STOPS, STOPS_AT):
            parts.append((s, 1, t0 + a))
    parts.append(('rikishi_land.wav', 1, 6.5 + STOPS_AT[2] + 0.01))
    parts.append(('win_small.wav', 1, 8.6))
    parts += [('win_pop.wav', 1, 8.6 + 0.09 * i, None, semis(POP[i])) for i in range(4)]
    parts.append(('win_mid.m4a', 1, 9.2))
    x = stack(parts)
    out = m.copy()
    k = min(out.shape[1], x.shape[1])
    out[:, :k] += x[:, :k]
    return out


def mmss(t: float) -> str:
    return f'{int(t // 60):02d}:{t % 60:04.1f}'


def main():
    chunks = []
    lines = ['# Sumo Monkey 新音效試聽 2026-11-19', '',
             '檔案：`design/audio_preview_sumo_2026-11-19.m4a`。每一項先一聲短嗶，接著播該音效'
             '（遊戲裡同一刻會一起響的聲音一起播，音量照 Sound.svelte 的設定）。'
             '音高變化（入帳一枚比一枚高、牌卡彈出往上爬、計量 E/A/B）照 Web Audio 的播法做（變速＝變調）。'
             '全部是本款新做的合成音，沒有沿用 Sushi Monkey 或其他遊戲的檔案。', '',
             '| 時間 | 內容 |', '|---|---|']
    t = 0.0

    def put(x):
        nonlocal t
        chunks.append(x)
        t += x.shape[1] / SR

    put(np.zeros((2, int(0.5 * SR))))
    for label, parts in ITEMS:
        if parts is None:
            lines.append(f'|  | **{label}** |')
            continue
        put(blip())
        lines.append(f'| {mmss(t)} | {label} |')
        put(stack(parts))
        put(np.zeros((2, int(1.4 * SR))))
    lines.append('|  | **配樂（兩首都是 64 秒循環，接縫已量過）** |')
    for label, stems, secs, off in MUSIC_ITEMS:
        put(blip())
        lines.append(f'| {mmss(t)} | {label} |')
        put(music(stems, secs, off))
        put(np.zeros((2, int(1.4 * SR))))
    lines.append('|  | **實際情境** |')
    put(blip())
    lines.append(f'| {mmss(t)} | 主遊戲 14 秒：配樂、按旋轉、五輪停、第 3 輪出力士、中獎（牌卡彈出＋中等中獎） |')
    put(context_demo())
    put(np.zeros((2, int(1.0 * SR))))
    reel = np.concatenate(chunks, axis=1)
    peak = float(np.max(np.abs(reel)))
    scale = min(1.0, 0.89 / peak)
    reel *= scale
    lines += ['', f'總長 {mmss(reel.shape[1] / SR)}。' +
              (f'整段統一降了 {-20 * np.log10(scale):.1f} dB 以免爆音，相對音量不變。' if scale < 1 else '整段沒有調整音量（最高峰值 '
               f'{20 * np.log10(peak):.1f} dBFS）。'),
              '', '量測表（每個檔的長度、響度、真峰值、左聲道 RMS 與頻譜重心，大獎疊加後的峰值，配樂接縫）：'
              '`design/audio_sumo_report.json`。']
    with tempfile.TemporaryDirectory() as d:
        wav = Path(d) / 'reel.wav'
        from generate_sumo_audio import write_wav
        write_wav(wav, reel)
        subprocess.run(['afconvert', '-f', 'm4af', '-d', 'aac', '-b', '192000', '-q', '127', str(wav), str(OUT_M4A)], check=True)
    OUT_MD.write_text('\n'.join(lines) + '\n')
    print(f'{OUT_M4A} {reel.shape[1] / SR:.1f}s, peak {20 * np.log10(peak):.2f} dBFS, scale {scale:.3f}')


if __name__ == '__main__':
    main()
