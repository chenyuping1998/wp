"""Mixes three hands over the music (game gains) and writes the listening page: proposals/HotLap地下賽車/音效試聽.html (self-contained)."""
import sys, json, base64, subprocess, imageio_ffmpeg
from pathlib import Path
import numpy as np, soundfile as sf
sys.path.insert(0, str(Path(__file__).parent)); import build_hotlap_audio as h
G = json.loads((h.SRC / "manifest.json").read_text("utf-8"))
S = {n: sf.read(h.OUT / f"{n}.ogg", always_2d=True)[0] for n in G}
PEN = [0, 3, 5, 7, 10]; MUSIC_GAIN, SFX_BUS, LEVEL = .62, 1.4, .72     # as Sound.svelte
def hand(bar, beats, ev, music="bgm_main", late=0):
    B = G[music]["beat"]; n = int(beats * B * h.SR); m = np.roll(S[music], -int(bar * 4 * B * h.SR), 0); b = np.resize(m, (n, 2)) * MUSIC_GAIN; b[:int(late * B * h.SR)] = 0
    for t, name, *s in ev:
        x = S[name] if not s else np.stack([h.semi(c, s[0]) for c in S[name].T], 1); k = int(t * B * h.SR); x = x[:n - k]; b[k:k + len(x)] += x * G[name]["gain"] * SFX_BUS
    b *= LEVEL; b[-9000:] *= np.linspace(1, 0, 9000)[:, None]; return b
stops = lambda t: [(t, "spin")] + [(t + 1.5 + i * .5, f"reel_stop_{i + 1}") for i in range(5)]
lines = lambda t, act: [(t, "line_lights"), (t, act)] + [(t + i * .25, "line_draw", PEN[i]) for i in range(5)]
roll = lambda t, k: [(t, "coin_shimmer")] + [(t + 2 * i, "win_rollup_loop") for i in range(k)] + [(t + 2 * k, "win_rollup_end")]
mixes = {
 "Roxy：停輪 → 紅燈重轉 → 燒胎 5 格 → Full Burn → 連線": hand(8, 24, stops(0) + [(4, "red_lock"), (5.7, "red_respin")] + [(7.5 + i * .5, f"reel_stop_{i + 3}") for i in range(3)] + [(9.5, "act_roxy")] + [e for i in range(5) for e in ((10 + i * .33, "burn_run", PEN[i]), (10 + i * .33, "burn_wild"))] + [(12.2, "full_burn")] + lines(15, "act_w_roxy") + [(15, "win_medium"), (16, "driver_win_roxy")]),
 "Jade：停輪 → 氮氣瓶 2×／3×／5× → 連線中獎": hand(24, 16, stops(0) + [(4.5, "act_jade"), (5, "nitro_throw"), (5.7, "nitro_hit_2"), (6, "nitro_throw"), (6.7, "nitro_hit_3"), (7, "nitro_throw"), (7.7, "nitro_hit_5")] + lines(10, "act_h2") + [(10, "win_small"), (11, "nitro_win"), (12, "driver_win_jade")]),
 "Scatter 逐顆落地、期待 → 觸發 → 過場": hand(12, 26, [(0, "spin")] + [(1.5 + i * .5, f"reel_stop_{i + 1}") for i in range(3)] + [(1.5 + i * .5, f"scatter_{i + 1}") for i in range(3)] + [(3, "reel_tension"), (7, "reel_tension"), (7, "reel_stop_4"), (11, "reel_stop_5"), (11, "scatter_4"), (13, "fg_trigger"), (19, "transition"), (20, "fg_intro")]),
 "Jade 免費遊戲：氮氣瓶疊加 → 過熱": hand(0, 20, stops(0) + [(5, "nitro_throw"), (5.7, "nitro_hit_5"), (6, "nitro_stack"), (6.5, "nitro_throw"), (7.2, "nitro_hit_3"), (7.5, "nitro_stack", 3), (8.5, "overheat"), (9.3, "nitro_stack", 5), (10, "overheat"), (10.8, "nitro_stack", 7)] + lines(12, "act_h1") + [(12, "win_medium")], "bgm_fs_jade"),
 "Roxy 免費遊戲：蔓延 → 鎖住 → Full Burn": hand(8, 20, [(0, "burn_spread"), (1, "burn_wild"), (1.3, "sticky_lock")] + stops(2) + [(7, "sticky_lock"), (8, "full_burn")] + lines(11, "act_h4") + [(11, "win_medium")], "bgm_fs_roxy"),
 "大獎：BIG → SUPER → MEGA → EPIC → MAX": hand(12, 44, [(0, "bigwin_hit"), (2, "win_big"), (9, "win_super"), (16, "win_mega"), (23, "win_epic"), (31, "win_max"), (39, "win_cap")] + roll(2, 18))}
def src(x=None, f=None):
    if x is not None: f = Path("D:/AI-work/temp/hotlap/mix.ogg"); w = f.with_suffix(".wav"); sf.write(w, np.tanh(x * 1.1) * .85, h.SR); subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-i", str(w), "-c:a", "libvorbis", "-q:a", "4", str(f)], check=True)
    return "data:audio/ogg;base64," + base64.b64encode(f.read_bytes()).decode()
NAMES = [("轉輪與介面", dict(btn="一般按鈕", ui_chip="押注加減", ui_buy="確認買入", spin="轉動", **{f"reel_stop_{i}": f"停輪 {i}" for i in range(1, 6)}, **{f"scatter_{i}": f"Scatter {i}" for i in range(1, 6)}, reel_tension="期待（循環）", line_draw="連線逐軸", line_lights="連線燈亮起")),
 ("Roxy", dict(red_lock="紅燈鎖住", red_respin="重轉", burn_run="火痕前進一格", burn_wild="格子變 WILD", burn_spread="火痕蔓延", sticky_lock="WILD 鎖住", full_burn="Full Burn")),
 ("Jade", dict(nitro_throw="氮氣瓶飛出", nitro_hit_2="落格 2×", nitro_hit_3="落格 3×", nitro_hit_5="落格 5×", nitro_stack="倍數疊加", overheat="過熱", nitro_win="倍數中獎")),
 ("中獎", dict(win_small="小獎", win_medium="中獎", bigwin_hit="大獎牌落下", win_big="BIG WIN", win_super="SUPER", win_mega="MEGA", win_epic="EPIC", win_max="MAX", win_cap="滿倍", win_panel="結算牌", win_rollup_loop="跑分（循環）", win_rollup_end="跑分結束", coin_shimmer="金屬灑落")),
 ("免費遊戲", dict(fg_trigger="觸發：三燈、起跑", transition="過場：車子經過", fg_intro="開場")),
 ("獎圖演出", dict(act_h1="H1", act_h2="H2", act_h3="H3", act_h4="H4", act_w_roxy="WILD（Roxy）", act_w_jade="WILD（Jade）", act_s="Scatter", act_low="低獎")),
 ("車手（無人聲）", dict(pick_roxy="選 Roxy", pick_jade="選 Jade", act_roxy="Roxy 出手", act_jade="Jade 出手", driver_win_roxy="Roxy 贏", driver_win_jade="Jade 贏")),
 ("環境", dict(amb_bed="雨夜高架橋底噪", amb_car="遠處車", amb_drip="滴水", amb_tool="遠處工具", amb_chain="鐵鍊", amb_steam="洩氣", amb_radio_static="電台雜訊"))]
assert {k for _, d in NAMES for k in d} | set(h.MUSIC) == set(G), "a cue is missing from the page"
row = lambda t, n, s: f'<div class="r"><span>{t}<small>{n}</small></span><audio controls preload="none" src="{s}"></audio></div>'
html = '''<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>HOT LAP 音效試聽</title><style>body{font:16px/1.5 "Microsoft JhengHei",sans-serif;background:#15181c;color:#eee;max-width:860px;margin:0 auto;padding:24px 16px}h1{font-size:24px}h2{font-size:18px;margin:28px 0 6px;color:#ff9a3c}.r{display:flex;gap:16px;align-items:center;justify-content:space-between;padding:8px 0;border-top:1px solid #30353c;flex-wrap:wrap}small{color:#9aa3ad;margin-left:10px}audio{width:380px;max-width:100%;height:36px}</style><h1>HOT LAP 音效試聽：全部</h1><p>先聽三首音樂和六段模擬牌局，再聽單支。模擬牌局的音量比例跟遊戲一樣。哪支不對，回報右邊的英文名稱就好。</p><h2>音樂</h2>'''
html += "".join(row(n, k, src(f=h.OUT / f"{k}.ogg")).replace("controls", "controls loop") for k, n in (("bgm_main", "主遊戲（112 BPM）"), ("bgm_fs_roxy", "Roxy 免費遊戲（126 BPM）"), ("bgm_fs_jade", "Jade 免費遊戲（126 BPM）"))) + "<h2>模擬牌局</h2>" + "".join(row(k, "", src(v)) for k, v in mixes.items())
for t, d in NAMES: html += f"<h2>{t}</h2>" + "".join(row(v, k, src(f=h.OUT / f"{k}.ogg")) for k, v in d.items())
P = h.APP.parents[2] / "proposals/HotLap地下賽車/音效試聽.html"; P.write_text(html, "utf-8"); print(P, P.stat().st_size // 1024, "KB")
for k, v in mixes.items(): print(k, "peak", round(float(np.abs(v).max()), 2), "over full scale", int((np.abs(v) > 1).sum()))
