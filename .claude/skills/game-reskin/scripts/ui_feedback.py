#!/usr/bin/env python3
"""下注列按下去看得出、聽得到嗎（house-rules D12、D13、D14；preflight B23）。約 30 秒一款，開一個無頭 Chrome。

    ui_feedback.py --dir upload/<Game>/frontend --stub dist/<game>-playtest --out <app>/design/qa/ui-feedback.json --shots <資料夾>
                   [--turbo x,y --plus x,y --minus x,y --buy x,y] [--pick x,y] [--intro 3]

Stone 2026-12-26 看 Here Be Snails 的四點回饋，其中三點在這裡量（第四點「面板同一套」是下面的 panel_style，preflight B24 直接讀打包版截圖）：
  turbo   開著和平常比，換了顏色的鈕面要夠大片（不到 30% 就擋）。只有滑鼠停在鈕上時看不出來、開著反而比較暗、
          一二階同色：警告，看截圖決定。
  加減鈕  每按一下都有聲音，而且比主遊戲音樂突出：把按下後新開始的聲音乘上實際音量，逐頻段和音樂比。
  BUY     牌面和旁邊的顏色差（只警告：顏色好不好看要人看）。
下注列沒掛 bar:… 標籤的款，用 --turbo／--plus／--minus／--buy 給位置（畫面比例），寫進 <app>/design/verify.json 的 feedback_args。
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

# 門檻（唯一來源；preflight B23 讀這裡）。校準見 house-rules D12–D14；只有一款退件樣本，有新樣本要重調。
# face＝平常和開著比，鈕面（半徑八成的圓）有多少面積真的換了顏色。一點算不算換色：√(色彩差² ＋ (明暗差/2)²) ≥ CHANGED，
# 色彩差是 Lab 的 a、b；明暗只算一半，因為只壓暗不算變色（Snails v1 全面壓暗，Stone 說「沒有變色看不出來」）。
# 12-26 量 12 包：看不出來的 0–24%，看得出的 35% 以上。
MIN = {"face": 0.30, "sound": 2.0, "buy": 25.0}
CHANGED = 20.0
FORMAT = 2  # 紀錄檔格式；改了欄位就加一，preflight 會要求重量
DARKER = 10.0  # 開著比平常暗這麼多（Lab 明度）就警告：看起來像關掉或不能按
PANEL_SHARE = 0.08  # 設定卡的底色在 INFO／PAYTABLE 的中央要佔到這個比例
FACE_SAME = 4.0  # 兩張鈕面平均差不到這個＝同一個狀態（用來認出只有一階的款）


def lab(im):
    import numpy as np
    a = np.asarray(im.convert("RGB"), dtype=float) / 255
    a = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    xyz = a @ np.array([[0.4124, 0.2126, 0.0193], [0.3576, 0.7152, 0.1192], [0.1805, 0.0722, 0.9505]]) / np.array([0.9505, 1.0, 1.089])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def main_colour(px):
    """最常見的顏色（Lab，6 單位一格的眾數附近取平均）：字和小裝飾不會拉走。"""
    import numpy as np
    q = np.round(px / 6).astype(int)
    keys, inv, n = np.unique(q, axis=0, return_inverse=True, return_counts=True)
    near = np.abs(q - keys[n.argmax()]).max(1) <= 1
    return px[near].mean(0)


def judge_turbo(raw: dict, d: Path) -> dict:
    import numpy as np
    from PIL import Image
    t = raw["turbo"]
    pics = {k: lab(Image.open(d / f"turbo_{k}.png")) for k in ("off", "off_hover", "1", "1_hover", "2", "2_hover", "3")}
    h, w = pics["off"].shape[:2]
    k = 2  # deviceScaleFactor
    yy, xx = np.mgrid[:h, :w]
    face = (xx + 0.5 - t["cx"] * k) ** 2 + (yy + 0.5 - t["cy"] * k) ** 2 < (t["r"] * k * 0.8) ** 2
    out = {n: changed(pics[p][face], pics[q][face]) for n, (p, q) in
           {"off_1": ("off", "1"), "off_2": ("off", "2"), "1_2": ("1", "2"), "off_1_hover": ("off_hover", "1_hover"),
            "off_2_hover": ("off_hover", "2_hover"), "1_2_hover": ("1_hover", "2_hover")}.items()}
    diff = lambda a, b: float(np.linalg.norm(pics[a][face] - pics[b][face], axis=1).mean())  # noqa: E731
    # 只有一階的款：按第二下回到平常、第三下又亮
    single = diff("off", "2") < FACE_SAME and diff("1", "3") < FACE_SAME and diff("off", "3") >= FACE_SAME
    return {"tiers": 1 if single else 2, "changed": out, "pairs": ["off_1", "off_1_hover"] if single else list(out),
            "light": {n: round(float(pics[n][face][:, 0].mean()), 1) for n in ("off", "1", "2")}}


def changed(a, b) -> float:
    """兩張鈕面換了顏色的面積比例。"""
    import numpy as np
    d = a - b
    return round(float((np.sqrt(d[:, 1] ** 2 + d[:, 2] ** 2 + (d[:, 0] / 2) ** 2) >= CHANGED).mean()), 2)


def judge_buy(raw: dict, d: Path) -> dict:
    import numpy as np
    from PIL import Image
    b, k = raw["buy"], 2
    px = lab(Image.open(d / "buy.png"))
    h, w = px.shape[:2]
    yy, xx = np.mgrid[:h, :w]
    x0, y0, x1, y1 = b["x"] * k, b["y"] * k, (b["x"] + b["w"]) * k, (b["y"] + b["h"]) * k
    cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
    plate = (abs(xx - cx) < rx * 0.7) & (abs(yy - cy) < ry * 0.7)
    around = (xx < x0 - 2) | (xx > x1 + 2) | (yy < y0 - 2) | (yy > y1 + 2)
    a, rest, best = main_colour(px[around]), px[plate], None
    for _ in range(3):  # 牌面上占兩成以上的顏色裡，和旁邊差最多的那個（字牌和背景同色、但有大塊底色的牌不算貼在一起）
        c = main_colour(rest)
        near = np.linalg.norm(rest - c, axis=1) < 14
        if near.sum() < plate.sum() * 0.2:
            break
        d = float(np.linalg.norm(c - a))
        best = max(best or (d, c), (d, c), key=lambda v: v[0])
        rest = rest[~near]
        if len(rest) < plate.sum() * 0.2:
            break
    d, c = best or (float(np.linalg.norm(main_colour(px[plate]) - a)), main_colour(px[plate]))
    return {"plate": [round(float(v)) for v in c], "around": [round(float(v)) for v in a], "diff": round(d, 1)}


def judge_bet(raw: dict) -> dict:
    b = raw["bet"]
    silent = [i + 1 for i, p in enumerate(b["presses"]) if not p["sounds"]]
    music = (b.get("music") or {}).get("p90")
    out = {"presses": len(b["presses"]), "silent": silent, "margin": None}
    if music:
        floor = max(music) - 25  # 音樂幾乎沒有的頻段，也要到得了聽得見的響度才算
        out["margins"] = [round(max(p - max(m, floor) for p, m in zip(x["peak"], music)), 1) for x in b["presses"] if x["sounds"]]
        out["margin"] = min(out["margins"]) if out["margins"] else None
    return out


NAME = {"off_1": "平常↔一階", "off_2": "平常↔二階", "1_2": "一階↔二階", "off_1_hover": "平常↔一階（滑鼠在鈕上）",
        "off_2_hover": "平常↔二階（滑鼠在鈕上）", "1_2_hover": "一階↔二階（滑鼠在鈕上）"}


def warnings_of(rec: dict) -> list[str]:
    """不擋、但要人看過才算的。"""
    out, t, b = [], rec.get("turbo"), rec.get("buy")
    if t:
        dark = [n for n in ("1", "2")[:t["tiers"]] if t["light"]["off"] - t["light"][n] > DARKER]
        if dark:
            out.append("turbo 開著的鈕面比平常暗（" + "、".join(f"{n} 階" for n in dark) + "），像關掉或不能按：D12 要換成亮的主題色")
        hover = [f"{NAME[p]} {t['changed'][p]:.0%}" for p in t["pairs"] if p.startswith("off") and p.endswith("hover") and t["changed"][p] < MIN["face"]]
        if hover:
            out.append("turbo 剛按完、滑鼠還在鈕上時看不出開了沒（hover 色蓋掉開著的顏色）：" + "、".join(hover))
        if t["tiers"] == 2 and t["changed"]["1_2"] < MIN["face"]:
            out.append("turbo 一階和二階的鈕面同色，只差圖示")
    if b and b["diff"] < MIN["buy"]:
        out.append(f"BUY BONUS 牌面和旁邊顏色太接近（色差 {b['diff']}，要 ≥ {MIN['buy']:.0f}；D13）")
    return out


def problems_of(rec: dict) -> list[str]:
    """量到的數字 → 不過的理由（preflight 用現在的門檻重判）。"""
    bad = []
    t, s = rec.get("turbo"), rec.get("bet")
    if t:
        low = [f"{NAME[p]} {t['changed'][p]:.0%}" for p in t["pairs"] if p in ("off_1", "off_2") and t["changed"][p] < MIN["face"]]
        if low:
            bad.append(f"turbo 開著看不出來，換了顏色的鈕面面積要 ≥ {MIN['face']:.0%}：" + "、".join(low))
    if s and s["silent"]:
        bad.append(f"押注加減 {s['presses']} 下裡第 {'、'.join(map(str, s['silent']))} 下沒有聲音")
    if s and s["margin"] is not None and s["margin"] < MIN["sound"]:
        bad.append(f"押注加減的聲音被音樂蓋住：最突出的頻段只比音樂高 {s['margin']} dB，要 ≥ {MIN['sound']:.0f}")
    return bad


def panel_style(shots: Path) -> dict | None:
    """INFO、PAYTABLE 是不是和 SETTINGS 同一套（house-rules D15；preflight B24）：設定卡的底色，另外兩張上也要找得到。
    讀 package_ui_shots.mjs 的截圖，不開瀏覽器。缺圖回 None。框線和字型要人並排看。"""
    import numpy as np
    from PIL import Image
    for size in ("1440x900", "1000x452"):
        files = {n: shots / f"{size}_{n}.png" for n in ("settings", "rules", "paytable")}
        if all(f.exists() for f in files.values()):
            break
    else:
        return None
    px = {}
    for n, f in files.items():
        with Image.open(f) as im:
            w, h = im.size
            px[n] = lab(im.crop((int(w * .32), int(h * .22), int(w * .68), int(h * .78))).resize((260, 252))).reshape(-1, 3)
    base = main_colour(px["settings"])
    share = {n: round(float((np.linalg.norm(px[n] - base, axis=1) < 12).mean()), 3) for n in ("rules", "paytable")}
    return {"size": size, "settings": [round(float(v)) for v in base], "main": {n: [round(float(v)) for v in main_colour(px[n])] for n in ("rules", "paytable")},
            "share": share, "odd": [n for n, v in share.items() if v < PANEL_SHARE]}


def sheet(d: Path, out: Path) -> None:
    from PIL import Image
    rows = [["off", "1", "2"], ["off_hover", "1_hover", "2_hover"]]
    ims = {k: Image.open(d / f"turbo_{k}.png").convert("RGB") for r in rows for k in r if (d / f"turbo_{k}.png").exists()}
    side = 200
    canvas = Image.new("RGB", (side * 3 + 40, side * 2 + 30), "#808080")
    for y, r in enumerate(rows):
        for x, k in enumerate(r):
            if k in ims:
                canvas.paste(ims[k].resize((side, side), Image.LANCZOS), (10 + x * (side + 10), 10 + y * (side + 10)))
    canvas.save(out / "turbo_states.png")
    for n in ("buy", "screen"):
        if (d / f"{n}.png").exists():
            shutil.copy(d / f"{n}.png", out / f"{n}.png")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", type=Path, required=True)
    ap.add_argument("--stub", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--shots", type=Path)
    a, extra = ap.parse_known_args()
    from phone_memory_probe import tree_hash
    with tempfile.TemporaryDirectory(prefix="ui-feedback-") as tmp:
        d = Path(tmp)
        r = subprocess.run(["arch", "-arm64", "node", str(HERE / "ui_feedback.mjs"), "--dir", str(a.dir), "--stub", str(a.stub), "--out", str(d), *extra],
                           capture_output=True, text=True)
        if r.returncode or not (d / "raw.json").exists():
            print(r.stdout[-800:], r.stderr[-1500:], file=sys.stderr)
            return 3
        raw = json.loads((d / "raw.json").read_text())
        rec = {"tool": "ui_feedback.py", "format": FORMAT, "measured_at": datetime.now(timezone.utc).isoformat(), "frontend_tree_sha256": tree_hash(a.dir.resolve()),
               "turbo": judge_turbo(raw, d) if raw["turbo"] else None, "buy": judge_buy(raw, d) if raw["buy"] else None,
               "bet": judge_bet(raw) if raw["bet"] else None, "music": (raw.get("bet") or {}).get("music"), "missing": raw["missing"], "page_errors": raw["errors"][:5]}
        if a.shots:
            a.shots.mkdir(parents=True, exist_ok=True)
            sheet(d, a.shots)
    bad = problems_of(rec)
    rec["ok"] = not bad
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(rec, ensure_ascii=False, indent=1))
    t = rec["turbo"]
    print("PASS" if not bad else "FAIL", f"turbo 換色 {min(t['changed'][p] for p in t['pairs'] if p.startswith('off')):.0%}（{t['tiers']} 階）" if t else "turbo 沒量到",
          f"加減聲 {rec['bet'] and rec['bet']['margin']} dB", f"BUY {rec['buy'] and rec['buy']['diff']}", "；".join(bad),
          "｜要看：" + "；".join(warnings_of(rec)) if warnings_of(rec) else "", f"沒量到：{'、'.join(rec['missing'])}" if rec["missing"] else "")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
