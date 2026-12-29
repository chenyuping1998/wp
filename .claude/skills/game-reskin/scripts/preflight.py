#!/usr/bin/env python3
"""製程閘門一次跑完：打包前、上傳前各跑一次。

    preflight.py APP_DIR [--upload upload/<Game>] [--source-names Old1,Old2]
                 [--palette HEX,HEX] [--docs DIR ...]

    APP_DIR         遊戲 app，例如 wp-banandit/apps/SumoMonkey
    --upload        已 stage 的上傳包（frontend/ math/ thumbnail/ cover/ README.md；network 遊戲另有 media/）
    --source-names  來源遊戲的名稱（換皮殘留檢查），逗號分隔，例如 SushiMonkey,Sushi
    --palette       來源遊戲的招牌色（傳給 check_review_tags.py）
    --docs          額外要掃「未成年用字」的需求單資料夾（例如 new-games/<game>）

它把 skill 裡散在各處、每條都退過件的機械檢查集中成一個指令，並在最後列出
「只能人工看」的閘門。FAIL 擋打包／上傳；WARN 要有人看過並說明。

這支不取代遊戲自己的 build 閘門（package.json 的 build 鏈）、官方 self-check
（stake-engine-slot references/engine-self-check.md）與實機試玩；它只保證
那些「每次都忘、每次都被退」的項目不會再漏。規則出處見 SKILL.md「製程總表」。

Exit 1 if any FAIL.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS: list[tuple[str, str, str, str]] = []  # (level, id, title, detail)

TEXT_EXT = {".svelte", ".ts", ".js", ".mjs", ".css", ".html", ".json", ".md", ".txt", ".po"}
MINOR_WORDS = re.compile(
    r"學徒|小徒弟|徒弟|少女|少年|男孩|女孩|小孩|孩童|孩子|幼|嬰兒|青少年|學生|"
    r"\b(apprentice|girl|boy|child|children|kid|kids|teen|teenager|baby|schoolgirl|schoolboy|young)\b",
    re.IGNORECASE,
)
MINOR_NEGATION = re.compile(
    r"not a (child|teen)|no minors|成年|不畫|不寫|不用|不要|不可|不得|禁止|避免|\b(never|avoid|without|no)\b", re.IGNORECASE)


_LOCAL = threading.local()


def add(level: str, cid: str, title: str, detail: str = "") -> None:
    sink = getattr(_LOCAL, "sink", None)
    (RESULTS if sink is None else sink).append((level, cid, title, detail))


def run_ordered(calls: list) -> list:
    """Run checks at the same time, keep their results in call order (2026-12-14, Stone「整體要加速、品質要不變」).

    The slow checks are subprocesses (check_code_drawn.py twice, check_review_tags.py, the review gate,
    check_swap_pose.py), so threads overlap them; every check's lines land in RESULTS in the order the calls
    are listed, so the printout is the same as running them one after another (36 s → about 12 s on Hairpin Heat)."""
    def one(call):
        fn, *args = call
        _LOCAL.sink = out = []
        try:
            return out, fn(*args)
        finally:
            _LOCAL.sink = None
    with ThreadPoolExecutor(max_workers=min(8, len(calls) or 1)) as ex:
        done = list(ex.map(one, calls))
    rets = []
    for out, ret in done:
        RESULTS.extend(out)
        rets.append(ret)
    return rets


def read(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def walk(root: Path, exts: set[str] | None = None):
    skip = {"node_modules", ".svelte-kit", "build", "dist", ".git", "__pycache__"}
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in skip]
        for f in filenames:
            p = Path(dirpath) / f
            if exts is None or p.suffix in exts:
                yield p


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


# ───────────────────────── app (source) checks ─────────────────────────


def check_build_chain(app: Path) -> None:
    pkg = app / "package.json"
    if not pkg.exists():
        add("FAIL", "A1", "package.json 不存在", str(pkg))
        return
    build = json.loads(read(pkg)).get("scripts", {}).get("build", "")
    must = {
        "check_undefined_refs": "模板引用未宣告識別字 → 整台黑畫面（stake-engine-slot「static guards」）",
        "check_social_words": "social 模式禁用字（Go Bananas 第 3、5 輪）",
        "check_assets": "資產路徑不存在",
    }
    should = {
        "check_symbol_idle": "每個符號要有自己的待機表演（Turf 10-27 5.3「too static」）",
        "sync_math_config": "config.ts 由數學設定同步（Capo 系放在 ship.sh 也可）",
    }
    for token, why in must.items():
        if token in build:
            add("PASS", "A1", f"build 鏈含 {token}")
        else:
            add("FAIL", "A1", f"build 鏈缺 {token}", why)
    for token, why in should.items():
        if token in build:
            add("PASS", "A1", f"build 鏈含 {token}")
        elif token == "sync_math_config" and "sync_math_config" in read(app / "design" / "ship.sh"):
            add("PASS", "A1", "sync_math_config 在 ship.sh")
        else:
            add("WARN", "A1", f"build 鏈缺 {token}", why)


def check_ship(app: Path) -> None:
    ship = app / "design" / "ship.sh"
    if not ship.exists():
        add("WARN", "A2", "沒有 design/ship.sh", "打包流程第一次就寫成腳本（packaging.md），不要每次手打")
        return
    text = read(ship)
    if re.search(r"^\s*zip\s+-", text, re.M) and "--zip" not in text:
        add("FAIL", "A2", "ship.sh 預設就壓 zip", "打包＝stage 到 upload/<Game>/ 就停；zip 只在 --zip 時做（Stone 09-20）")
    else:
        add("PASS", "A2", "ship.sh 不預設壓 zip")
    if app.name not in text:
        add("FAIL", "A2", f"ship.sh 裡找不到「{app.name}」", "是不是還是來源遊戲的打包腳本？（相撲猴用了好幾週壽司猴的 ship.sh）")
    if re.search(r"(^|[\s(|;])rg\s", text, re.M) and not shutil.which("rg"):
        add("WARN", "A2", "ship.sh 用到 rg，但這個 shell 找不到 rg", "檢查工具不在時不可以印 all clean（壽司猴 10-07）")


def check_assets_same_src(app: Path) -> None:
    hits = []
    for reg in list((app / "src").rglob("assets.ts")) + list((app / "src").rglob("assets/*.ts")):
        by_src: dict[str, list[str]] = {}
        for m in re.finditer(r"^\s*([A-Za-z0-9_]+)\s*:\s*\{[^\n]*?new URL\(\s*['\"]([^'\"]+)['\"]", read(reg), re.M):
            by_src.setdefault(m.group(2), []).append(m.group(1))
        for src, keys in by_src.items():
            # Same-state aliases (SoundOn / MonoSoundOn) are legitimate; they
            # say nothing about hover. Still reject On sharing with Off/rest.
            if all(re.search(r"(?:_on|On)$", k) for k in keys):
                continue
            if len(keys) > 1 and any(re.search(r"(Lit|Hover|Active|_on$|On$|_lit|_hover|Pressed)", k) for k in keys):
                hits.append(f"{', '.join(keys)} → {src}")
    if hits:
        add("FAIL", "A3", "hover／lit／on 資產和靜止圖是同一個檔", "游標移上去不會亮（Sushi 10-06）：" + "；".join(hits[:6]))
    else:
        add("PASS", "A3", "沒有 hover/lit 鍵與靜止鍵共用同一張圖")


def check_hover(app: Path) -> None:
    src = app / "src"
    blob = "\n".join(read(p) for p in walk(src, {".ts", ".svelte"}) if "heme" in p.name or "Bar" in p.name or "UI" in p.name)
    if re.search(r"hoverPlateLight|hoverRimOnly|customLayout", blob):
        add("PASS", "A4", "hover 有設定自己的亮法（hoverPlateLight／hoverRimOnly／自訂下注列）")
    else:
        add("WARN", "A4", "uiTheme 沒設 hoverPlateLight／hoverRimOnly", "共用 hoverHighlight 的白框＝反灰（Stone 10-01，所有遊戲）")
    def uses_grey(text: str) -> bool:
        for line in text.splitlines():
            m = re.search(r"(0x|#)e4e4e4", line, re.I)
            if not m:
                continue
            head = line[:m.start()]
            if "//" in head or head.lstrip().startswith(("*", "/*", "<!--")):
                continue  # 註解裡提到舊值（催眠猴的修正說明）不算
            return True
        return False
    grey = [str(p.relative_to(app)) for p in walk(src, {".ts", ".svelte"}) if uses_grey(read(p))]
    if grey:
        add("WARN", "A4", "hover 灰色 e4e4e4 還在", "v3／v4 下注列範本的 hover 灰（改主題色）：" + ", ".join(grey[:5]))


def check_review_tags(app: Path, palette: str) -> None:
    script = HERE / "check_review_tags.py"
    cmd = [sys.executable, str(script), str(app)] + (["--palette", palette] if palette else [])
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    except Exception as e:  # noqa: BLE001
        add("WARN", "A5", "check_review_tags.py 沒跑成", str(e))
        return
    lines = (out.stdout + out.stderr).splitlines()
    fails = [l.strip() for l in lines if re.match(r"\s+FAIL\s", l)]
    warns = [l.strip() for l in lines if re.match(r"\s+WARN\s", l)]
    if out.returncode != 0 or fails:
        add("FAIL", "A5", f"check_review_tags.py：{len(fails)} FAIL／{len(warns)} WARN", " ｜ ".join(fails[:5]))
    elif warns:
        add("WARN", "A5", f"check_review_tags.py：{len(warns)} WARN（要逐條決定）", " ｜ ".join(warns[:4]))
    else:
        add("PASS", "A5", "check_review_tags.py（字型／emoji／漸層／setInterval／FG 開場…）")


def check_background_life(app: Path) -> None:
    # 各系列的命名：BackgroundFx（Pickle）、StudioLife／StreetLife／SumoArenaLife／SceneLife、
    # backgroundMotion.ts／backgroundScene.ts（Hypno 系）；或 build 鏈有 check_background。
    pat = re.compile(r"Life\.svelte$|BackgroundFx|[bB]ackground(Motion|Scene|Life)|bg_?[fF]x")
    found = sorted({p.name for p in walk(app / "src", {".svelte", ".ts"}) if pat.search(p.name)})
    if "check_background" in read(app / "package.json"):
        found.append("check_background（build 鏈）")
    if found:
        add("PASS", "A6", "背景有會動的元件", ", ".join(found[:5]))
    else:
        add("WARN", "A6", "找不到背景動態元件", "MG、FG 背景都要有自己會動的東西，不只平移（Stone 10-20）")


def check_on_twos_motion(app: Path) -> None:
    """A23（Tunnel Teller v35 12-16 退件 Poor animations＋Performance issues）：移動不可以整片按格。
    v29–v35 把位置、大小、震動、飛行、淡出都改成每 2／3 格才動（每秒 12／8 個位置），評審看成掉格。
    手繪格（換圖）可以按格；位移要每格動。擋兩個已知寫法：drawnTime.ts 的 SMOOTH_MOTION 關掉、
    下注列用 UiCutContainer 硬切（12-16 改回共用 UiFadeContainer）。house-rules G6a。"""
    probs = []
    for p in walk(app / "src", {".ts"}):
        if p.name == "drawnTime.ts":
            m = re.search(r"SMOOTH_MOTION\s*=\s*(true|false)", read(p))
            if m is None or m.group(1) == "false":
                probs.append(f"{p.relative_to(app)}：SMOOTH_MOTION 不是 true")
    for p in walk(app / "src", {".svelte"}):
        if p.name != "UiCutContainer.svelte" and re.search(r"<UiCutContainer\b", read(p)):
            probs.append(f"{p.relative_to(app)}：用了 UiCutContainer（下注列硬切）")
    if probs:
        add("FAIL", "A23", "移動整片按格（Tunnel v35 12-16 Poor animations＋Performance issues）",
            "；".join(probs[:6]) + "。換圖可以按格，位置／大小／震動／淡出要每格動（house-rules G6a）")
    else:
        add("PASS", "A23", "移動沒有整片按格", "drawnTime.SMOOTH_MOTION 沒關、下注列沒有硬切")


def check_symbol_frames(app: Path) -> None:
    # house-rules C1b（11-19）：大圖騰與 feature 圖騰的招牌動作用逐格畫。
    found = sorted({p.name for p in walk(app / "src", {".svelte", ".ts"}) if re.search(r"symbolFrame", p.name)})
    idle = read(app / "src/game/symbolIdleMotion.ts")
    # 分層零件做圖騰的遊戲（Pickle Panic）沒有 symbolIdleMotion.ts：規格表在 symbolFrameAct.ts 的 FRAME_ACTS，
    # 由 build 鏈的 check_symbol_frames 把關。
    spec = read(app / "src/game/symbolFrameAct.ts")
    gated = "check_symbol_frames" in read(app / "package.json")
    if found and "frames: true" in idle:
        add("PASS", "A14", "圖騰有逐格招牌動作", f"{', '.join(found[:3])}；symbolIdleMotion 有 {idle.count('frames: true')} 個 frames 規格")
    elif found and "FRAME_ACTS" in spec and gated:
        add("PASS", "A14", "圖騰有逐格招牌動作", f"{', '.join(found[:3])}；FRAME_ACTS 規格表＋build 鏈 check_symbol_frames")
    else:
        add("WARN", "A14", "圖騰沒有逐格招牌動作",
            "大圖騰與 feature 圖騰每個都要一個 8 張的逐格動作（house-rules C1b，Stone 11-19）；做法 references/frame-animation.md「圖騰也可以用」")


LOW_SYM = re.compile(r"^(L[1-6]|A|K|Q|J|10|T)$", re.IGNORECASE)
HIGH_SYM = re.compile(r"^H[1-6]$", re.IGNORECASE)


def _ink(p: Path):
    """(墨跡像素數, 墨跡佔外框的比例)；alpha > 128 算墨跡。"""
    try:
        from PIL import Image
        import numpy as np
    except ImportError:
        return None
    a = np.asarray(Image.open(p).convert("RGBA"))[..., 3] > 128
    if not a.any():
        return None
    ys, xs = np.where(a)
    box = (ys.max() - ys.min() + 1) * (xs.max() - xs.min() + 1)
    return int(a.sum()), float(a.sum() / box)


def check_low_symbols(app: Path) -> None:
    """A22（house-rules C7，Hairpin Heat 12-14，Stone「盤面圖騰太亂了 小圖騰可以不用那麼動那麼醒目」）：
    小圖騰是光字母，不放在牌子／告示板／徽章上，也不比大圖騰大。"""
    dirs = [d for d in (app / "static").rglob("symbols") if d.is_dir()] if (app / "static").exists() else []
    low, high = {}, {}
    src = "\n".join(read(p) for p in walk(app / "src", {".ts", ".svelte", ".js", ".json"}))
    for d in dirs:
        for p in d.iterdir():
            # 只量遊戲真的有引用的檔（換皮常留著來源遊戲的整包舊圖騰）
            if p.suffix.lower() not in {".png", ".webp"} or f"{d.parent.name}/symbols/{p.name}" not in src:
                continue
            if LOW_SYM.match(p.stem):
                low[p] = _ink(p)
            elif HIGH_SYM.match(p.stem):
                high[p] = _ink(p)
    low = {p: v for p, v in low.items() if v}
    high = {p: v for p, v in high.items() if v}
    if not low:
        add("INFO", "A22", "找不到小圖騰檔（symbols/ 下的 L1–L6 或 A K Q J 10）", "人工看：小圖騰是光字母、比大圖騰小、不放底板（house-rules C7）")
        return
    baked = [p for p, v in low.items() if v[1] > 0.98]
    if baked:
        add("INFO", "A22", "小圖騰檔是整張不透明（格子烤在圖裡），量不到字身",
            f"{'、'.join(sorted(p.stem for p in baked))}：人工看盤面截圖，小圖騰是光字母、比大圖騰小、不放底板（house-rules C7）")
        low = {p: v for p, v in low.items() if p not in baked}
        high = {p: v for p, v in high.items() if v[1] <= 0.98}
        if not low:
            return
    plated = [f"{p.stem} {v[1]:.0%}" for p, v in sorted(low.items()) if v[1] > 0.75]
    detail = "、".join(f"{p.stem} {v[1]:.0%}" for p, v in sorted(low.items()))
    if plated:
        add("WARN", "A22", "小圖騰像放在底板上（墨跡佔外框 > 75 %）",
            f"{'、'.join(plated)}：光字母約 35–60 %；字母放牌子／告示板會讓整盤每格都搶眼（house-rules C7，Stone 12-14）")
    else:
        add("PASS", "A22", "小圖騰是光字母", f"墨跡佔外框 {detail}")
    if high:
        lo = sum(v[0] for v in low.values()) / len(low)
        hi = sum(v[0] for v in high.values()) / len(high)
        # Bounty Blade（Stone 12-14 指定的樣子）小／大 = 1.01；Hairpin Heat v18 告示板 = 1.9
        if lo > 1.2 * hi:
            add("WARN", "A22", "小圖騰墨跡面積比大圖騰大",
                f"小圖騰平均 {lo:.0f} px、大圖騰 {hi:.0f} px（{lo / hi:.2f} 倍，同畫布比）：小圖騰不可比大圖騰大、顏色低一階（house-rules C7；Bounty 1.01）")
        else:
            add("PASS", "A22", "小圖騰不比大圖騰大", f"墨跡面積 小／大 = {lo / hi:.2f}")


def check_interim(app: Path) -> None:
    f = app / "design" / "INTERIM.md"
    if not f.exists():
        return
    open_items = [l.strip() for l in read(f).splitlines()
                  if re.match(r"\s*[-*]\s+(?!\[[xX]\])", l) and "~~" not in l]
    if open_items:
        add("WARN", "A7", f"design/INTERIM.md 還有 {len(open_items)} 項過渡資產", "送審前要清空（Turf 的轉場佔位圖放了三週）：" + " ｜ ".join(open_items[:4]))
    else:
        add("PASS", "A7", "過渡資產清單已清空")


def check_minor_words(app: Path, docs: list[Path]) -> None:
    files: list[Path] = []
    for root in [app] + docs:
        if root.is_file():
            files.append(root)
            continue
        for p in walk(root, {".md", ".txt"}):
            n = p.name.upper()
            if "_REFERENCE" in n or "LEGACY" in n:
                continue  # 別款遊戲留下來對照用的舊單
            if any(k in n for k in ("ART_REQUEST", "ART_BRIEF", "需求單", "PROMPT", "生圖", "補畫")) or "prompt" in str(p).lower():
                files.append(p)
    hits = []
    for p in files:
        for i, line in enumerate(read(p).splitlines(), 1):
            if re.search(r"\.(png|jpg|webp|json|svelte|ts)\b", line):
                continue  # 檔名、路徑
            if MINOR_WORDS.search(line) and not MINOR_NEGATION.search(line):
                hits.append(f"{p.name}:{i} {line.strip()[:60]}")
    if hits:
        add("WARN", "A8", f"需求單／提示詞有可能畫出未成年的字（{len(hits)} 處）",
            "Engine [217] 禁未成年形象；改寫成年齡＋成人特徵（Wild Alchemy 11-10）：" + " ｜ ".join(hits[:5]))
    elif files:
        add("PASS", "A8", f"需求單／提示詞沒有未成年用字（掃了 {len(files)} 檔）")


def check_source_names(app: Path, upload: Path | None, names: list[str]) -> None:
    if not names:
        add("SKIP", "A9", "沒給 --source-names，略過來源遊戲殘留檢查", "換皮一定要給，例如 --source-names HardTime,\"Hard Time\"")
        return
    pat = re.compile("|".join(re.escape(n) for n in names), re.IGNORECASE)
    src_hits = [str(p.relative_to(app)) for p in walk(app / "src", TEXT_EXT) if pat.search(read(p))]
    if src_hits:
        add("WARN", "A9", f"src 還有來源遊戲名稱（{len(src_hits)} 檔）",
            "內部識別字可留，玩家看得到的字不行；逐檔確認：" + ", ".join(src_hits[:6]))
    else:
        add("PASS", "A9", "src 沒有來源遊戲名稱")
    if upload and (upload / "frontend").exists():
        # 玩家看得到的：<title>、meta content、manifest 的 name。行內程式碼裡的內部識別字不算。
        vis, internal = [], 0
        for p in walk(upload / "frontend", {".html", ".json", ".webmanifest"}):
            t = read(p)
            if not pat.search(t):
                continue
            shown = " ".join(re.findall(r"<title>(.*?)</title>", t, re.S | re.I)
                             + re.findall(r"<meta[^>]+content=[\"']([^\"']*)", t, re.I)
                             + re.findall(r"\"(?:name|short_name|description)\"\s*:\s*\"([^\"]*)", t))
            if pat.search(shown):
                vis.append(str(p.relative_to(upload)))
            else:
                internal += 1
        if vis:
            add("FAIL", "A9", "staged frontend 的標題／meta／manifest 有來源遊戲名稱", ", ".join(vis[:6]))
        elif internal:
            add("INFO", "A9", f"staged frontend 有來源名稱的內部識別字（{internal} 檔）", "標題／meta 乾淨；畫面上的字用 social_text_audit.js 的 __textAudit.all() 再確認一次")
        else:
            add("PASS", "A9", "staged frontend 沒有來源遊戲名稱")


def check_social_guard(app: Path) -> None:
    """龍潮 11-18：規則「pay-anywhere」在社交版被退，因為 check_social_words.mjs 的
    (?<![\\w-])…(?![\\w-]) 把連字號當成字的一部分，複合字裡的 pay 永遠抓不到。"""
    f = app / "design" / "check_social_words.mjs"
    if not f.exists():
        return   # build 鏈的 A1 已經會報缺 check_social_words
    code = "\n".join(l for l in read(f).splitlines() if not l.lstrip().startswith(("//", "*", "/*")))
    if "(?<![\\\\w-])" in code or "(?![\\\\w-])" in code:
        add("FAIL", "A13", "check_social_words.mjs 跳過連字號複合字（pay-anywhere、buy-in 抓不到）",
            "換成 wp-pearl/apps/PearlStorm/design/check_social_words.mjs 的 (?<!\\w)…(?!\\w)（house-rules E5）")
    else:
        add("PASS", "A13", "check_social_words.mjs 把連字號當斷字")


def check_km(app: Path) -> None:
    hits = []
    for p in walk(app / "src", {".ts", ".svelte"}):
        t = read(p)
        if re.search(r"notation\s*:\s*['\"]compact", t) or re.search(r"toFixed\([0-9]\)\s*\+\s*['\"][KMkm]['\"]", t):
            hits.append(str(p.relative_to(app)))
    if hits:
        add("WARN", "A12", "金額可能縮寫成 K／M", "任何金額都不可縮寫（Sushi 10-20）：" + ", ".join(hits[:5]))
    else:
        add("PASS", "A12", "沒有 K／M 金額縮寫寫法")


def check_shared_drift(app: Path) -> None:
    # app = <worktree>/apps/<Game>; main tree = sibling "wp"
    wt = app.parent.parent
    main = wt.parent / "wp"
    if not main.exists() or wt.resolve() == main.resolve() or not (wt / "packages").exists():
        return
    try:
        out = subprocess.run(
            ["diff", "-rq", str(main / "packages"), str(wt / "packages"),
             "-x", "node_modules", "-x", "dist", "-x", ".svelte-kit", "-x", ".DS_Store"],
            capture_output=True, text=True, timeout=120).stdout.splitlines()
    except Exception:  # noqa: BLE001
        return
    if not out:
        add("PASS", "C1", "共用 packages 與主 wp 相同")
        return
    add("INFO", "C1", f"共用 packages 與主 wp 有 {len(out)} 處不同",
        "審核修正常只做在某一棵樹（Deadwood→Banandit 10-05）。送審前對照 review-log 最新一輪逐條確認這棵樹有："
        f"diff -rq {main}/packages {wt}/packages -x node_modules -x dist")



# ───────── 幣別表＋中獎小數（Sumo 12-04 issue 219／172；WA 11-17、Delft 12-03 同一題又被開）─────────

CURRENCY_REF = HERE.parent / "references" / "stake-currencies.json"
_TS_ROW = re.compile(r"\b([A-Z]{3,5}):\s*\{\s*symbol:\s*'((?:[^'\\]|\\.)*)',\s*decimals:\s*(\d+)([^}]*)\}")
_JS_ROW = re.compile(r'\b([A-Z]{3,5}):\{symbol:"((?:[^"\\]|\\.)*)",decimals:(\d+)([^}]*)\}')


def _unescape(sym: str) -> str:
    try:
        return json.loads(f'"{sym}"')
    except Exception:  # noqa: BLE001
        return sym


def _currency_rows(text: str, js: bool) -> dict[str, tuple[str, bool]]:
    rows: dict[str, tuple[str, bool]] = {}
    for code, sym, _dec, rest in (_JS_ROW if js else _TS_ROW).findall(text):
        after = ("symbolAfter:!0" in rest) if js else bool(re.search(r"symbolAfter:\s*true", rest))
        rows[code] = (_unescape(sym) if js else sym.replace("\\'", "'"), after)
    return rows


def _currency_diff(rows: dict[str, tuple[str, bool]]) -> list[str]:
    ref = json.loads(read(CURRENCY_REF))["currencies"]
    bad = []
    for code, r in ref.items():
        got = rows.get(code)
        if got is None:
            bad.append(f"{code} 缺")
        elif got[0] != r["symbol"] or got[1] != r["after"]:
            bad.append(f"{code} 是「{got[0]}」{'後' if got[1] else '前'}，官方「{r['symbol']}」{'後' if r['after'] else '前'}")
    return bad


def check_currency_source(app: Path) -> None:
    """A18：這棵樹的 amount.ts 要和官方幣別表（references/stake-currencies.json）逐列一致。"""
    if not CURRENCY_REF.exists():
        add("FAIL", "A18", "官方幣別表 references/stake-currencies.json 不見了", str(CURRENCY_REF))
        return
    srcs = [app.parent.parent / "packages" / "utils-shared" / "amount.ts"]
    srcs += [f for f in walk(app / "src", {".ts", ".svelte"}) if "CURRENCY_META" in read(f)]
    found = False
    for f in srcs:
        if not f.exists():
            continue
        text = read(f)
        rows = _currency_rows(text, js=False)
        if not rows:
            continue
        found = True
        bad = _currency_diff(rows)  # 只比表裡的列：註解裡寫到舊的 ج.م 不算
        if bad:
            add("FAIL", "A18", f"幣別表和官方不一致 {len(bad)} 項（{f.relative_to(app.parent.parent)}）",
                "；".join(bad[:8]) + "。整份換成 wp-banandit/packages/utils-shared/amount.ts（12-04 對過官方 85 列），"
                "改完重建＋重新打包＋發布（review-findings §3e）")
        else:
            add("PASS", "A18", "幣別表和官方 85 種一致", str(f.relative_to(app.parent.parent)))
    if not found:
        add("FAIL", "A18", "找不到幣別表 CURRENCY_META", "金額要照官方表顯示（不要用 Intl 的 currency 樣式），見 review-findings §3")


def check_win_decimals(app: Path) -> None:
    """A19：中獎金額（含重播卡 Total Win）最多四位、需要才多；押注才是固定兩位（house-rules E3）。
    掃 app/src 和這棵樹的 packages（共用元件也會顯示中獎）。"""
    one_arg = re.compile(r"numberToCurrencyString\(\s*([^(),]*(?:\([^()]*\))?[^(),]*)\)")
    roots = [app / "src"] + sorted((app.parent.parent / "packages").glob("components-*/src"))
    hits = []
    for root in roots:
        for f in walk(root, {".svelte", ".ts"}):
            text = read(f)
            for m in one_arg.finditer(text):
                if re.search(r"win|payout", m.group(1), re.IGNORECASE):
                    line = text.count("\n", 0, m.start()) + 1
                    hits.append(f"{f.relative_to(app.parent.parent)}:{line} {m.group(0)[:70]}")
    if hits:
        add("FAIL", "A19", f"中獎金額用兩位小數顯示 {len(hits)} 處（0.005 會變 0.01）",
            "；".join(hits[:6]) + "。改成 numberToCurrencyString(x, WIN_MAX_FRACTION_DIGITS)（Sumo 12-04 issue 172）")
    else:
        add("PASS", "A19", "中獎金額沒有被兩位小數截掉")


def check_replay_card(app: Path) -> None:
    """A20：重播要有 Stake 範例那張六列卡（Mode／Base Bet／Cost Multiplier／Total Bet Cost／Payout Multiplier／
    Total Win，▶ Start Replay），重播中也看得到（Delft 12-03，review-findings §3d）。"""
    roots = [app / "src"] + sorted((app.parent.parent / "packages").glob("components-*/src"))
    cards = []
    for root in roots:
        for f in walk(root, {".svelte"}):
            text = read(f)
            if "stateReplay" in text and re.search(r"totalWin|Total Win", text) and re.search(r"payoutMultiplier|Payout Multiplier", text) \
                    and re.search(r"costMultiplier|Cost Multiplier", text):
                cards.append(str(f.relative_to(app.parent.parent)))
    if cards:
        add("PASS", "A20", "有六列重播卡", ", ".join(cards[:2]))
    else:
        add("FAIL", "A20", "沒有六列重播卡（Mode／Base Bet／Cost Multiplier／Total Bet Cost／Payout Multiplier／Total Win）",
            "Delft 12-03 被開過（review-findings §3d）；照 wp-banandit/apps/SumoMonkey/src/components/ui/ReplayIntro.svelte 移植，"
            "重播中下注列也要顯示（stateReplay.summary），社交版用 Base Play／Feature Multiplier／Total Play Worth／Final Multiplier")


def _strip_comments(text: str) -> str:
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    return "\n".join(re.sub(r"(^|[^:'\"])//.*$", r"\1", l) for l in text.splitlines())


_URL_REPLAY = re.compile(r"config\.mode\s*===?\s*['\"]replay['\"]|stateUrlDerived\.replay\(\)")


def _guard_names(code: str, url_replay: bool = False) -> set[str]:
    """const X = … whose expression (one level of other consts expanded) reads BOTH the open dialog
    (stateModal.modal) and replay (stateReplay.enabled; with url_replay also the replay URL mode)."""
    defs = dict(re.findall(r"const\s+(\w+)\s*=\s*([^;\n]+)", code))
    def expand(expr: str) -> str:
        return expr + " " + " ".join(v for k, v in defs.items() if re.search(rf"\b{k}\b", expr))
    return {k for k, v in defs.items()
            if "stateModal.modal" in expand(v) and "stateReplay.enabled" in expand(v)
            and (not url_replay or _URL_REPLAY.search(expand(v)))}


def check_shortcut_guards(app: Path) -> None:
    """A24（Static Shift 官方 self-check 12-17，H1c）：
    [222] 購買確認框開著時 Shift+↑ 把下注加倍，CONFIRM 送出餘額不夠的購買；
    [171] 重播後 Shift+B／Shift+A 還能開購買選單與自動轉。
    鍵盤快捷鍵裡會改價（stepBet）、開購買（buyBonus）、開自動轉（autoSpin）的那幾行，都要看「視窗開著」與「重播中」；
    newGame 送出前要用模式的全價（betAmount × costMultiplier）比餘額。"""
    tree = app.parent.parent
    files = [f for f in [tree / "packages" / "components-ui-pixi" / "src" / "components" / "EnableShortcuts.svelte",
                         *walk(app / "src", {".svelte", ".ts"})]
             if f.exists() and re.search(r"addEventListener\(\s*['\"]keydown", read(f)) and "stepBet(" in read(f)]
    # a game that plays a replay on its own bar (customLayoutOwnsReplay) without ever setting stateReplay.enabled
    # (Hypno, Fishnet 12-17) mounts the shortcuts in replay with that flag false: its gate must read the URL mode too
    app_code = "\n".join(_strip_comments(read(f)) for f in walk(app / "src", {".svelte", ".ts"}))
    url_replay = bool(re.search(r"customLayoutOwnsReplay\s*:\s*true", app_code)) and \
        not re.search(r"stateReplay\.enabled\s*=\s*true", app_code)
    bad = []
    for f in files:
        code = _strip_comments(read(f))
        guards = _guard_names(code, url_replay)
        def guarded(line: str) -> bool:
            return any(re.search(rf"\b{g}\b", line) for g in guards) or \
                ("stateModal.modal" in line and "stateReplay.enabled" in line)
        acts = [(i + 1, l.strip()) for i, l in enumerate(code.splitlines())
                if re.search(r"\bstepBet\(\s*-?1\s*\)|[=:]\s*\{\s*name:\s*['\"](buyBonus|autoSpin)['\"]", l)]
        rel = f.relative_to(tree)
        if not acts:
            continue
        miss = [f"{rel}:{n} {l[:60]}" for n, l in acts if not guarded(l)]
        if miss and url_replay and _guard_names(code):
            miss = [m + "（這款重播不設 stateReplay.enabled，要加 stateUi.config.mode === 'replay'）" for m in miss]
        bad += miss
    cpm = tree / "packages" / "utils-xstate" / "src" / "createPrimaryMachines.ts"
    sb = tree / "packages" / "state-shared" / "src" / "stateBet.svelte.ts"
    cost_ok = None
    if cpm.exists():
        code = _strip_comments(read(cpm))
        direct = re.search(r"betAmount\s*\*\s*\([^;]*costMultiplier[^;]*\)", code) and re.search(r">\s*stateBet\.balanceAmount", code)
        full_mult = re.search(r"const\s+betCostMultiplier\s*=\s*\(\)\s*=>\s*stateBetDerived\.activeBetMode\(\)\??\.costMultiplier",
                              _strip_comments(read(sb))) if sb.exists() else None
        cost_ok = bool(direct or (full_mult and "isBetCostAvailable()" in code))
    if bad:
        add("FAIL", "A24", f"快捷鍵在視窗開著或重播中還能改價／開購買／開自動轉 {len(bad)} 處",
            "；".join(bad[:6]) + "。照 wp-banandit/packages/components-ui-pixi/src/components/EnableShortcuts.svelte 的 betKeysLive"
            "（isIdle && stateModal.modal == null && !stateReplay.enabled）；Static Shift 12-17 官方自查 [222]／[171] FAIL")
    elif files:
        add("PASS", "A24", "快捷鍵改價／開購買／開自動轉都看視窗與重播", ", ".join(str(f.relative_to(tree)) for f in files[:2]))
    if cost_ok is False:
        add("FAIL", "A24", "送出前沒有用購買模式的全價比餘額（isBetCostAvailable 對 buy 只算 1 倍）",
            f"{cpm.relative_to(tree)} newGame：加 stateBet.betAmount * (activeBetMode()?.costMultiplier ?? 1) > balanceAmount 就跳餘額不足，"
            "照 wp-banandit 同檔 playCost；不要改 betCostMultiplier（那是下注列顯示金額）")
    elif cost_ok:
        add("PASS", "A24", "送出前用模式全價比餘額", str(cpm.relative_to(tree)))


# ───────── 地區社交用字＋lingui compiler（Tan Lines 官方自查 12-18，Engine [77]；H1c）─────────



def _instance_script(text: str) -> str:
    """the component's own <script> (not context="module"), or ''; blank lines in front keep the file's line numbers"""
    for m in re.finditer(r"<script\b([^>]*)>(.*?)</script>", text, flags=re.S):
        if "module" not in m.group(1):
            return "\n" * text[:m.start(2)].count("\n") + m.group(2)
    return ""


def _top_level_statements(code: str):
    """(first line no., statement text) for each statement that starts at brace depth 0; strings are blanked first
    so a brace inside one does not count (multi-line template literals are rare at a script's top level)"""
    blank = re.sub(r"'(?:[^'\\\n]|\\.)*'|\"(?:[^\"\\\n]|\\.)*\"|`(?:[^`\\]|\\.)*`",
                   lambda m: m.group(0)[0] + re.sub(r"[^\n]", " ", m.group(0)[1:-1]) + m.group(0)[-1], code)
    lines, blines = code.splitlines(), blank.splitlines()
    depth, cur, start = 0, [], 0
    for i, (l, bl) in enumerate(zip(lines, blines)):
        if depth == 0 and not cur:
            start = i + 1
        cur.append(l)
        depth += sum(bl.count(c) for c in "([{") - sum(bl.count(c) for c in ")]}")
        if depth <= 0:
            depth = 0
            yield start, "\n".join(cur)
            cur = []
    if cur:
        yield start, "\n".join(cur)


def _social_readers(script: str) -> list[str]:
    """names this script imports from the game's socialTerms module (pick, getSocialTerms, socialTerms, modeLabel…)"""
    names = []
    for m in re.finditer(r"import\s*\{([^}]*)\}\s*from\s*['\"][^'\"]*socialTerms['\"]", script):
        for part in m.group(1).split(","):
            part = part.strip()
            if part:
                names.append(part.split(" as ")[-1].strip())
    return names


def _once_reads(script: str) -> list[tuple[int, str]]:
    """top-level declarations that call a social reader right away (not $derived, not inside an arrow function)"""
    readers = _social_readers(script)
    call = re.compile(r"\bstateUrlDerived\.social\(\)" + "".join(rf"|(?<![\w.]){re.escape(n)}\s*\(" for n in readers))
    out = []
    for n, stmt in _top_level_statements(_strip_comments(script)):
        m = re.match(r"\s*(?:export\s+)?(?:const|let|var)\s+[\w{}\[\],\s]+?(?::[^=]+)?=(?!=)\s*(.*)", stmt, flags=re.S)
        if not m:
            continue
        rhs = m.group(1)
        if re.match(r"\$derived\b", rhs):
            continue
        eager = re.split(r"=>|\bfunction\b|\bget\s+\w+\s*\(", rhs, maxsplit=1)[0]
        if call.search(eager):
            out.append((n, stmt.strip().splitlines()[0][:90]))
    return out


def _keyed_on_social(app: Path, stem: str) -> bool:
    """every place that mounts <stem …> sits inside {#key …social()…} … {/key}"""
    uses = 0
    for p in walk(app / "src", {".svelte"}):
        text = _strip_comments(read(p))
        for m in re.finditer(rf"<{re.escape(stem)}\b", text):
            uses += 1
            before = text[:m.start()]
            k = before.rfind("{#key")
            if k < 0 or before.rfind("{/key}") > k or "social()" not in before[k:before.find("}", k) + 1]:
                return False
    return uses > 0


def _pre_auth_components(app: Path) -> set[str] | None:
    """component names that can mount before authenticate has answered: whatever src/routes/+layout.svelte and
    +page.svelte mount outside <Authenticate>…</Authenticate>, and what those mount in turn. The shared Authenticate
    only renders its children once authenticate (and so jurisdiction.socialCasino) is in — everything inside it,
    Game and the modals included, reads social play already settled. None = that gate is not there (every
    component then counts as early)."""
    auth = app.parent.parent / "packages" / "components-shared" / "src" / "components" / "Authenticate.svelte"
    if not auth.exists() or not re.search(r"\{#if\s+authenticated\s*\}", read(auth)):
        return None
    files = {p.stem: p for p in walk(app / "src", {".svelte"})}
    tags = lambda text: set(re.findall(r"<([A-Z]\w*)\b", text))
    roots: set[str] = set()
    for name in ("+layout.svelte", "+page.svelte"):
        f = app / "src" / "routes" / name
        if not f.exists():
            continue
        text = _strip_comments(read(f))
        text = re.sub(r"<script\b.*?</script>", "", text, flags=re.S)
        text = re.sub(r"<Authenticate\b.*?</Authenticate>", "", text, flags=re.S)
        roots |= tags(text)
    seen, todo = set(), [r for r in roots if r in files]
    while todo:
        n = todo.pop()
        if n in seen:
            continue
        seen.add(n)
        todo += [t for t in tags(re.sub(r"<script\b.*?</script>", "", _strip_comments(read(files[n])), flags=re.S))
                 if t in files and t not in seen]
    return seen


def check_jurisdiction_social(app: Path) -> None:
    """A26（Tan Lines 官方自查 12-18、Rap Sheet 12-24，Engine [77]）：每一款都要開地區社交，沒開就 FAIL。stateConfig.useJurisdictionSocial = true 的遊戲，社交模式要等
    authenticate 回來（地區是社交賭場）才打開。元件在那之前 mount，又在 <script> 頂層只讀一次
    （const T = getSocialTerms()、const social = stateUrlDerived.social()），之後一直是一般用字。
    「之前」＝掛在 +layout／+page 的 <Authenticate> 外面（Tan Lines 的開場卡 IntroFeatures），或被那些元件掛載；
    共用 Authenticate 等登入回來才畫 children，Game 裡的規則、賠率表、讀取畫面已經讀得到地區（12-20 各款實機
    ?qa_juris=social 驗過）。修法：改 $derived，或在掛載處用 {#key stateUrlDerived.social()} 包住。"""
    code = "\n".join(_strip_comments(read(p)) for p in walk(app / "src", {".svelte", ".ts"}))
    # 開關在主 wp／wp-aurum／wp-bounty 叫 useRgsSocialCasino，其他樹叫 useJurisdictionSocial（同一件事）
    if not re.search(r"use(?:JurisdictionSocial|RgsSocialCasino)\s*=\s*true", code):
        add("FAIL", "A26", "沒開地區社交：伺服器只用 jurisdiction.socialCasino 指定社交模式時，畫面仍是 BET、BUY",
            "在 game/context.ts 或 uiTheme.ts 加 stateConfig.useRgsSocialCasino = true（wp／wp-aurum／wp-bounty）或 "
            "useJurisdictionSocial = true（其他樹；樹裡沒有這個開關要先移植 state-shared 的 stateUrl／stateConfig），"
            "<Authenticate> 外的開場卡改 $derived，再用 ?qa_juris=social 實機掃（Rap Sheet v34 官方自查 12-24 [77]）")
        return
    fails, warns, exempt = [], [], []
    early = _pre_auth_components(app)
    for p in walk(app / "src", {".svelte"}):
        text = read(p)
        reads = _once_reads(_instance_script(text))
        if not reads:
            continue
        rel = str(p.relative_to(app))
        where = "、".join(f"{n} 行 {s}" for n, s in reads[:2])
        if p.stem.startswith("Replay"):
            exempt.append(f"{rel}（重播不走 authenticate，社交照網址）")
        elif re.search(r"social-once-ok\s*:", text):
            exempt.append(f"{rel}（social-once-ok）")
        elif _keyed_on_social(app, p.stem):
            exempt.append(f"{rel}（掛在 {{#key …social()}} 裡）")
        elif early is None:
            warns.append(f"{rel}：{where}（共用 Authenticate 沒有 {{#if authenticated}}，看不出何時 mount）")
        elif p.stem in early:
            fails.append(f"{rel}：{where}")
        else:
            exempt.append(f"{rel}（在 <Authenticate> 裡，登入回來才 mount）")
    fix = ("照 wp-tanlines ff0925cd：在 <Authenticate> 外面的開場卡改 $derived；"
           "或在掛載處用 {#key stateUrlDerived.social()} 包住；確定沒問題的寫 `social-once-ok: 理由`")
    if fails:
        add("FAIL", "A26", f"開了地區社交，登入前就 mount 的元件只讀一次社交用字 {len(fails)} 個",
            "；".join(fails[:6]) + "。" + fix + "（Tan Lines 官方自查 12-18 [77]）")
    if warns:
        add("WARN", "A26", f"開了地區社交，頂層只讀一次社交用字的元件 {len(warns)} 個（看不出何時 mount）",
            "；".join(warns[:8]) + "。登入前會 mount 的要改；實機用 ?qa_juris=social 掃（social_text_audit.js）")
    if not fails and not warns:
        add("PASS", "A26", "開了地區社交，沒有登入前只讀一次社交用字的元件",
            ("豁免：" + "；".join(exempt[:4])) if exempt else "")


_LINGUI_SET = re.compile(r"\.setMessagesCompiler\(\s*\(?\s*(\w+)\s*(?::\s*string\s*)?\)?\s*=>\s*\1\s*\)")


def check_lingui_compiler(app: Path) -> None:
    """A25（Tan Lines／Fishnet 官方自查 12-18）：沒設 message compiler，每次 translate() 主控台都印
    lingui「Uncompiled message detected」（自查一頁 50–100 則）。+layout.svelte 加
    stateI18n.i18n.setMessagesCompiler((message: string) => message)。"""
    hits = [p for p in walk(app / "src", {".svelte", ".ts"}) if _LINGUI_SET.search(_strip_comments(read(p)))]
    if hits:
        add("PASS", "A25", "lingui 有設 message compiler（主控台沒有 Uncompiled message）", str(hits[0].relative_to(app)))
    else:
        add("FAIL", "A25", "lingui 沒設 message compiler：主控台每次 translate() 印 Uncompiled message detected",
            "src/routes/+layout.svelte 加 stateI18n.i18n.setMessagesCompiler((message: string) => message)"
            "（wp-tanlines 6db384ef、wp-fishnet 13422b1c）")


def check_lingui_bundle(upload: Path) -> None:
    """B20（A25 的上傳包那一條）：包裡要有 .setMessagesCompiler(x=>x) 的呼叫（lingui 本身的方法定義不算）。"""
    fe = upload / "frontend"
    if not fe.exists():
        return
    lingui = called = False
    for f in sorted((fe / "_app").rglob("*.js")):
        text = read(f)
        lingui = lingui or "Uncompiled message detected" in text
        called = called or bool(_LINGUI_SET.search(text))
    if not lingui:
        add("PASS", "B20", "上傳包沒有 lingui")
    elif called:
        add("PASS", "B20", "上傳包有設 lingui message compiler")
    else:
        add("FAIL", "B20", "上傳包沒設 lingui message compiler（主控台會印大量 Uncompiled message detected）",
            "原始碼照 A25 修好後重建、重新打包")


def _code_drawn(arg: str, target: Path) -> tuple[list[str], list[str]] | None:
    try:
        r = subprocess.run([sys.executable, str(HERE / "check_code_drawn.py"), arg, str(target)],
                           capture_output=True, text=True, timeout=120)
    except Exception:
        return None
    lines = r.stdout.splitlines()
    return [l[5:] for l in lines if l.startswith("FAIL ")], [l[5:] for l in lines if l.startswith("WARN ")]


# Stone 12-11: games that already had a bare × / white CSS cards / code-drawn plates when A21/B18 arrived only get a WARN until their
# next round of rework replaces them with painted pieces (then take the game out of this set). Every other game,
# new ones included, FAILs. Measured 12-11: new-games/tunnel-teller/review-1211/ship/crossgame_code_drawn.md.
CODE_DRAWN_LEGACY = {"PicklePanic", "StaticShift", "SumoMonkey", "HypnoMonkey", "HardTime"}  # YachtParty out 12-14 (all painted)
CODE_DRAWN_LEGACY_NOTE = "（Stone 12-11：這款先只提醒，下一輪改版時換手繪件，換好就把它從 preflight.py CODE_DRAWN_LEGACY 拿掉）"


def check_code_drawn_source(app: Path) -> None:
    """A21：玩家看得到的程式畫 UI（Tunnel v22 12-11 Low quality assets：轉場整片純色、roundRect 牌、描邊圈、
    白底 CSS 卡、系統字 ×）。house-rules H1c；check_code_drawn.py。不涵蓋 Poor animations。"""
    r = _code_drawn("--src", app / "src")
    if r is None:
        add("WARN", "A21", "check_code_drawn.py 沒跑成")
        return
    fails, warns = r
    if fails and app.name in CODE_DRAWN_LEGACY:
        add("WARN", "A21", f"程式畫的 UI {len(fails)} 處" + CODE_DRAWN_LEGACY_NOTE, " ｜ ".join(fails[:6]))
    elif fails:
        add("FAIL", "A21", f"程式畫的 UI {len(fails)} 處（Tunnel v22 被開 Low quality assets）",
            " ｜ ".join(fails[:6]) + "。換成手繪件（圖層 sprite／CSS border-image），真的要程式畫就在那段加 paint-ok: 理由")
    elif warns:
        add("WARN", "A21", f"程式畫的小圖示或線 {len(warns)} 處（有手繪件時換掉）", " ｜ ".join(warns[:5]))
    else:
        add("PASS", "A21", "沒有程式畫的牌面／圈／白卡／轉場純色，關閉鈕是手繪")


# Unreleased games whose pay lines were still code-drawn strokes when A36 arrived (12-27): WARN until their next round of rework.
# HairpinHeat ships the painted WinRope; its stroked version is a dev comparison only (?line=code).
WIN_LINE_LEGACY = {"HardTime", "TanLines", "HairpinHeat"}


def check_win_lines(app: Path) -> None:
    """A36（Sold to the Swan v5 退件 12-27「The line win animations are too simple and could be improved」；house-rules H1c）：
    贏線不可以是程式畫的線（Graphics 描邊），要手繪的帶子走網格／sprite。只量這一件機械事；有沒有起頭、過程、收尾要看錄影。"""
    names = re.compile(r"^(Win\w*(Line|Rope|Path|Ribbon|Runner)|Pay[Ll]ine)\w*\.svelte$")
    files = [f for f in sorted((app / "src/components").glob("*.svelte")) if names.match(f.name)]
    if not files:
        add("INFO", "A36", "沒有贏線元件（非連線玩法就不用管；連線玩法要人工確認贏線是不是手繪件）")
        return
    strip = lambda t: re.sub(r"/\*.*?\*/|<!--.*?-->|(?<!:)//[^\n]*", "", t, flags=re.S)
    bad = []
    for f in files:
        t = strip(read(f))
        n = len(re.findall(r"\.stroke\(", t))
        if n:
            bad.append(f"{f.name} 用程式描邊畫線 {n} 處")
    if not bad:
        add("PASS", "A36", "贏線不是程式描的線", "、".join(f.name for f in files) + "；演出夠不夠仍要看錄影（review-findings「Sold to the Swan 12-27」）")
    elif app.name in WIN_LINE_LEGACY:
        add("WARN", "A36", f"贏線是程式描的線 {len(bad)} 處（這款先只提醒，下一輪改版時換手繪帶子，換完從 WIN_LINE_LEGACY 拿掉）", " ｜ ".join(bad))
    else:
        add("FAIL", "A36", f"贏線是程式描的線 {len(bad)} 處（Sold to the Swan v5 被評「line win animations are too simple」）",
            " ｜ ".join(bad) + "。做法：手繪帶子鋪在網格上、有東西帶頭畫線、一條一條出、價牌掛上去、收尾再一拍（EarlyBid 的 WinRibbon／WinLines）")


def check_resting_controls(app: Path) -> None:
    """A37（同一次退件的 Poor bet UI bar，評審沒說原因，這是我們查到最像的一項，過審的款也有同樣寫法，所以只提醒）：停用的按鈕不可以變半透明，後面的場景會透出來。"""
    f = app / "src/components/ui/MummyBar.svelte"
    if not f.exists():
        return
    hits = re.findall(r"alpha=\{[^}\n]*\?\s*0\.[2-6]\d*\s*:\s*1\s*\}", read(f))
    if hits:
        add("INFO", "A37", f"下注列有 {len(hits)} 個控制項停用時變半透明", " ｜ ".join(h[:70] for h in hits[:5]) + "。改成實心變暗（tint，EarlyBid barKit 的 colors.resting）")
    else:
        add("PASS", "A37", "下注列停用的按鈕是實心的")


# Games whose winning cell still wears code-drawn brackets when A28 arrived (12-22): WARN until their next round of rework.
WIN_MARK_LEGACY = {"PicklePanic", "HardTime"}  # Hypno Monkey (wp-hypno) passes


def check_win_mark(app: Path) -> None:
    """A28（Tan Lines v8 退件 12-22「The symbol animations could be improved」；house-rules H1c）：中獎格的記號要是手繪件
    （金框、爆光），而且中獎格要畫在不裁切的那一層。只量這兩件機械事；動作夠不夠大、亂不亂要看錄影。"""
    f = app / "src/components/SymbolWinAnim.svelte"
    if not f.exists():
        add("SKIP", "A28", "沒有 SymbolWinAnim.svelte，中獎記號要人工看")
        return
    bad = []
    if re.search(r"<Graphics\b", read(f)):
        bad.append("SymbolWinAnim.svelte 用 Graphics 畫中獎記號（四角框），換成手繪金框＋爆光")
    # the same frame one file further on (Here Be Snails 12-27: a group's outline as roundRects in WinBursts.svelte)
    for g in sorted((app / "src/components").glob("*.svelte")):
        if re.search(r"^(Win(Burst|Frame|Mark|Ring|Outline|Cell)|Cluster(Win|Frame|Outline))", g.name) and re.search(r"<Graphics\b", read(g)):
            bad.append(f"{g.name} 用 Graphics 畫中獎格的框，換成手繪邊的圖")
    reel = app / "src/components/ReelSymbol.svelte"
    m = re.search(r"animating=\{(.*?)\}\s*\n", read(reel), re.S) if reel.exists() else None
    layer_known = False
    if m and re.match(r"\s*'animationName' in symbolInfo\s*&&", m.group(1)):
        bad.append("ReelSymbol.svelte 的中獎格留在有遮罩的那層，彈起來會被盤面邊緣切掉")
    elif m and re.search(r"symbolState === 'win'|isOverflowState\(|inWinLayer", m.group(1)):
        layer_known = True
    if not bad and layer_known:
        add("PASS", "A28", "中獎記號不是程式畫的，中獎格走不裁切的那層")
    elif not bad:
        add("INFO", "A28", "中獎記號不是程式畫的；中獎格走哪一層認不出來", "人工看錄影：邊排中獎彈起時有沒有被盤面切掉")
    elif app.name in WIN_MARK_LEGACY:
        add("WARN", "A28", f"圖騰中獎演出是舊做法 {len(bad)} 處（這款先只提醒，下一輪改版時移植，移完從 WIN_MARK_LEGACY 拿掉）", " ｜ ".join(bad))
    else:
        add("FAIL", "A28", f"圖騰中獎演出是舊做法 {len(bad)} 處（Tan Lines v8 被開 Poor animations）", " ｜ ".join(bad) + "。做法見 review-findings「Tan Lines 12-22」")


def check_replay_order(app: Path) -> None:
    """A29（Tan Lines v9 官方自查 12-22，[171]／[187]；house-rules H1c）：重播和恢復的事件清單前面多一個 createBonusSnapshot，
    位置≠牌本編號。handler 用 bookEvent.index 當清單位置去找「下一個事件」或「這一轉的盤面」，重播就會演成別一轉的盤面。"""
    f, u = app / "src/game/bookEventHandlerMap.ts", app / "src/game/utils.ts"
    if not f.exists() or not u.exists():
        add("SKIP", "A29", "沒有 bookEventHandlerMap.ts／utils.ts，重播的盤面要人工對牌本")
        return
    if "createBonusSnapshot" not in read(u):
        add("PASS", "A29", "重播／恢復的事件清單沒有另外塞事件")
        return
    text = re.sub(r"/\*.*?\*/|//[^\n]*", lambda m: "\n" * m.group(0).count("\n"), read(f), flags=re.S)
    bad = [f"第 {i} 行 {line.strip()[:90]}" for i, line in enumerate(text.split("\n"), 1)
           if re.search(r"[bB]ookEvents\s*\[[^\]]*\bindex\b|[bB]ookEvents\s*\.slice\([^)]*\bindex\b", line)
           # Hypno v33（12-23）：快照也是 0 號，只比編號會找到快照，每局重播的第一盤讀不到自己的事件；要連 type 一起比
           or re.search(r"[bB]ookEvents\s*\.find\w*\(\s*\(?\w+\)?\s*=>\s*\w+\.index\s*===\s*[\w.]*\bindex\s*\)", line)]
    # Hard Time（12-23）：拿清單位置和牌本編號互比，重播時永遠差一格；影響要看那一行決定什麼
    mixed = [f"第 {i} 行 {line.strip()[:110]}" for i, line in enumerate(text.split("\n"), 1)
             if re.search(r"find(?:Last)?Index\(.*\)\s*[!=<>]==?\s*[\w.]*\.index\b", line)]
    if mixed:
        add("WARN", "A29", f"拿清單位置和牌本編號互比 {len(mixed)} 處：重播／恢復時差一格，寫明那一行影響什麼", " ｜ ".join(mixed))
    if bad:
        add("FAIL", "A29", f"用牌本編號當事件清單的位置 {len(bad)} 處：重播會演成別一轉的盤面", " ｜ ".join(bad)
            + "。照 TanLines src/game/bookOrder.ts 用 eventAfter／revealOf，並把 design/check_replay_order.mjs 接進 build")
    else:
        add("PASS", "A29", "重播／恢復時照事件在清單裡的位置找盤面")


def check_held_space(app: Path) -> None:
    """A30（Sold to the Swan 官方自查 12-24，[228]；house-rules H1c）：選單或自動轉面板開著時長按空白鍵，第一下關掉面板，
    鍵盤自己的重複（keydown repeat）就下注——玩家沒要下注卻被扣款。三個地方要一起對：EnableHotkey 把 e.repeat 傳出去、
    OnHotkey 不把重複當新的一下、EnableSpaceHold 在下注列選單開著時不連轉。"""
    base = app.parent.parent / "packages/components-shared/src/components"
    files = {n: base / f"{n}.svelte" for n in ("EnableHotkey", "OnHotkey", "EnableSpaceHold")}
    missing = [n for n, p in files.items() if not p.exists()]
    if missing:
        add("WARN", "A30", f"找不到共用的 {'、'.join(missing)}，長按空白鍵要人工試", str(base))
        return
    code = {n: _strip_comments(read(p)) for n, p in files.items()}
    bad = []
    if not re.search(r"action:\s*'keyDown'[^}]*\brepeat:\s*\w+\.repeat\b", code["EnableHotkey"]):
        bad.append("EnableHotkey 沒有把 e.repeat 傳出去")
    if not re.search(r"if\s*\(\s*repeat\s*\)\s*return", code["OnHotkey"]) or not re.search(r"keyDown\([^)]*\.repeat\b", code["OnHotkey"]):
        bad.append("OnHotkey 把鍵盤的重複當成新按下的一下")
    if "menuOpen" not in code["EnableSpaceHold"]:
        bad.append("EnableSpaceHold 沒看 stateUi.menuOpen：選單開著長按會在後面一直轉")
    if bad:
        add("FAIL", "A30", f"選單開著長按空白鍵會下注 {len(bad)} 處", "；".join(bad)
            + "。照 wp-earlybid 的 packages/components-shared 移植（types.ts 的 EmitterEventHotKey 也要加 repeat）")
    else:
        add("PASS", "A30", "長按空白鍵：只有新按下的那一下算數，選單開著不連轉")


def check_error_on_top(app: Path) -> None:
    """A31（Rap Sheet 官方自查 12-24，[274]；house-rules H1c）：疊在彈窗上面的畫面（開場卡、選角）沒有讓開錯誤訊息，
    登入失敗時玩家看不到錯誤，像連上了一樣。遊戲自己的 ModalError 疊得更高也算解決。"""
    code = {f: _strip_comments(read(f)) for f in sorted((app / "src").rglob("*.svelte"))}

    def level(t: str) -> int:
        return max((int(n) for n in re.findall(r"zIndex\.modal\s*\+\s*(\d+)", t)), default=0)

    def aware(t: str) -> bool:
        return bool(re.search(r"modal\??\.name\s*[!=]==?\s*['\"]error['\"]", t))

    notice = max((level(t) for f, t in code.items() if f.stem == "ModalError"), default=0)
    hidden = []
    for f, t in code.items():
        if f.stem == "ModalError" or level(t) <= notice or aware(t):
            continue
        mounts = [m for g, u in code.items() if g != f for m in re.findall(r"\{#if ([^}]*)\}\s*<" + f.stem + r"\b", u)]
        if mounts and all(aware(m) for m in mounts):
            continue
        hidden.append(f)
    if not hidden:
        add("PASS", "A31", "登入失敗時錯誤訊息不會被開場卡或選角畫面蓋住")
        return
    detail = ("、".join(str(f.relative_to(app)) for f in hidden)
              + "。掛載的 {#if} 加 stateModal.modal?.name !== 'error'（照 HardTime +layout.svelte、Game.svelte），再跑 held_space.mjs --only connect")
    if all(f.stem.startswith("Intro") for f in hidden):
        add("WARN", "A31", "登入失敗時要點過開場卡才看得到錯誤訊息", detail)
    else:
        add("FAIL", "A31", "登入失敗時錯誤訊息被蓋住，看起來像連上了", detail)


def check_card_waits(app: Path) -> None:
    """A35（Tan Lines v12／v13 平台實看 12-25）：開場卡過一段時間就放人進去，不管圖載完沒有——第一次來、線路慢的玩家
    點完看到全黑。載完才放人；多久沒動靜改用錯誤訊息講，不是放人。"""
    hits = []
    for f in sorted((app / "src").rglob("Intro*.svelte")):
        m = re.search(r"const ready = \$derived\((.*)\);", _strip_comments(read(f)))
        if m and re.search(r"loaded\b.*\|\|", m.group(1)):
            hits.append(f"{f.relative_to(app)}: ready = {m.group(1)}")
    if hits:
        add("WARN", "A35", "開場卡時間到就放人進去，圖沒載完會看到黑畫面或空畫面", " ｜ ".join(hits)
            + "。照 TanLines v14 IntroFeatures.svelte：ready 只看載完、顯示進度、20 秒沒動靜跳錯誤訊息；用 slow_first_visit.mjs 量")
    else:
        add("PASS", "A35", "開場卡等圖載完才放人")


def check_rounds_panel_space(app: Path) -> None:
    """A33（Rap Sheet、Tunnel Teller 官方自查 12-24／12-25，[104][228]；house-rules H1c）：自動轉面板開著時按一下空白鍵，
    走的是 Spin 的快捷鍵，等於按 START，直接開始自動轉。面板開著時 Spin 的快捷鍵要停用，另掛一個只關面板的。"""
    bars = [f for f in sorted((app / "src").rglob("*.svelte")) if re.search(r"\bautoPanel\b", read(f)) and 'hotkey="Space"' in read(f)]
    if not bars:
        add("SKIP", "A33", "找不到有自動轉面板和空白鍵的下注列", "人工試：held_space.mjs --only auto --auto x,y")
        return
    bad = []
    for f in bars:
        code = re.sub(r"<!--.*?-->", "", _strip_comments(read(f)), flags=re.S)
        rules = re.findall(r'<OnHotkey\s+hotkey="Space"\s+disabled=\{(.*?)\}\s*onpress', code, flags=re.S)
        spin_off = any(re.search(r"(?<!!)\bautoPanel\b", r) for r in rules)
        closes = any(re.search(r"!autoPanel\b", r) for r in rules)
        if not (spin_off and closes):
            bad.append(str(f.relative_to(app)))
    if bad:
        add("FAIL", "A33", "自動轉面板開著時按一下空白鍵就開始自動轉", "、".join(bad)
            + "。照 wp-banandit/apps/TunnelTeller 的 MummyBar.svelte、GameUI.svelte（v42）；修完跑 held_space.mjs --only auto")
    else:
        add("PASS", "A33", "自動轉面板開著時空白鍵只關面板")


def check_bet_list_one_line(app: Path) -> None:
    """A34（Tunnel Teller 官方自查 12-25，[219]；house-rules H1c）：下注選單用 overflow-wrap: anywhere，長金額會從數字中間斷行。"""
    lists = sorted((app / "src").rglob("InlineBetMenu.svelte"))
    if not lists:
        add("SKIP", "A34", "沒有 InlineBetMenu.svelte", "人工看：MXN、GC 的 1,000,000 在 425×812、400×225 的下注選單要單行")
        return
    code = re.sub(r"<!--.*?-->", "", _strip_comments("\n".join(read(f) for f in lists)), flags=re.S)
    where = "、".join(str(f.relative_to(app)) for f in lists)
    if re.search(r"overflow-wrap:\s*anywhere|word-break:\s*break-all", code):
        add("FAIL", "A34", "下注選單的長金額會從數字中間斷行", where + "。照 TunnelTeller（v42）的 fitAmounts＋white-space: nowrap")
    elif "nowrap" not in code:
        add("WARN", "A34", "下注選單沒有鎖單行，長金額（1,000,000.00 GC）可能斷行或超出格子", where + "：用 MXN、GC 開 425×812、400×225 看過")
    else:
        add("PASS", "A34", "下注選單的金額一律單行")


def check_held_space_bundle(upload: Path) -> None:
    """B21（A30 的上傳包那一條）：包裡的 keyDown 廣播要帶 repeat，接的那一頭也要讀它。"""
    fe = upload / "frontend"
    if not fe.exists():
        return
    texts = [t for t in (read(f) for f in sorted((fe / "_app").rglob("*.js"))) if re.search(r"type:[\"']hotKey[\"']", t)]
    if not texts:
        add("WARN", "B21", "上傳包裡認不出按鍵廣播（hotKey），長按空白鍵要人工試")
        return
    text = "\n".join(texts)
    sent = re.search(r"type:[\"']hotKey[\"'],key:[\w$]+,action:[\"']keyDown[\"'],repeat:[\w$]+\.repeat\b", text)
    used = re.search(r"\.action===[\"']keyDown[\"']\)\s*return [\w$]+\(!!([\w$]+)\.repeat\)", text)
    if sent and used:
        add("PASS", "B21", "上傳包長按空白鍵：鍵盤的重複不會當成新的一下")
    else:
        add("FAIL", "B21", "上傳包在選單開著時長按空白鍵會下注（鍵盤的重複被當成新的一下）",
            "原始碼照 A30 修好後重建、重新打包（Sold to the Swan 12-24 官方自查 [228]）")


def check_code_drawn_package(upload: Path) -> None:
    """B18：上傳包裡的白底 CSS 卡與系統字 ×（A21 的包內那一半；Graphics 與轉場只能從原始碼查）。"""
    r = _code_drawn("--package", upload / "frontend")
    if r is None:
        add("WARN", "B18", "check_code_drawn.py 沒跑成")
        return
    fails, _ = r
    if fails and upload.name in CODE_DRAWN_LEGACY:
        add("WARN", "B18", f"上傳包裡有程式畫的 UI {len(fails)} 處" + CODE_DRAWN_LEGACY_NOTE, " ｜ ".join(fails[:4]))
    elif fails:
        add("FAIL", "B18", f"上傳包裡有程式畫的 UI {len(fails)} 處", " ｜ ".join(fails[:4]) + "。原始碼修好後重建、重新打包")
    else:
        add("PASS", "B18", "上傳包沒有白底 CSS 卡，關閉鈕是手繪")


def check_currency_staged(upload: Path) -> None:
    """B14：上傳包裡實際打包進去的幣別表要和官方一致（樹修好≠包修好，12-04 六款包都還是舊表）。"""
    fe = upload / "frontend"
    if not fe.exists() or not CURRENCY_REF.exists():
        return
    rows: dict[str, tuple[str, bool]] = {}
    arabic = []
    for f in [fe / "index.html", *sorted((fe / "_app").rglob("*.js"))]:
        if not f.exists():
            continue
        text = read(f)
        if "ج.م" in text:
            arabic.append(str(f.relative_to(fe)))
        got = _currency_rows(text, js=True)
        if len(got) > len(rows):
            rows = got
    if not rows:
        add("FAIL", "B14", "上傳包裡找不到幣別表", "前端要用官方幣別表（review-findings §3）")
        return
    bad = _currency_diff(rows)
    if arabic:
        bad.insert(0, "EGP 還是 ج.م（" + ", ".join(arabic[:2]) + "）")
    if bad:
        add("FAIL", "B14", f"上傳包的幣別表和官方不一致 {len(bad)} 項", "；".join(bad[:8]) + "。重建後重新打包")
    else:
        add("PASS", "B14", "上傳包的幣別表和官方 85 種一致")


def _bundle_shortcut_problems(text: str) -> list[str] | None:
    """The minified Shift-shortcut handler (EnableShortcuts): None when the bundle has none.
    Each of case "a" (autoplay), "b"/"f" (buy), "arrowup"/"arrowdown" (stake) must test a guard that was built
    from both the open dialog (.modal) and replay (.enabled)."""
    i = text.find('case"arrowup"')
    if i < 0:
        return None
    j = text.rfind("keybindThrottleMs", 0, i)
    k = text.find("default:", i)
    if j < 0 or k < 0:
        return ["找不到快捷鍵處理函式的範圍"]
    span = text[j:k]
    a, b = span.find("isIdle()"), span.find("switch(")
    if a < 0 or b < 0:
        return ["找不到 isIdle()／switch"]
    defs = dict(re.findall(r"([\w$]+)=([^,;]+)", span[a - 40:b]))
    def expand(e: str) -> str:
        return e + " " + " ".join(v for n, v in defs.items() if re.search(rf"(?<![\w$]){re.escape(n)}(?![\w$])", e))
    guards = [n for n, v in defs.items() if ".modal" in expand(v) and ".enabled" in expand(v)]
    sw = span[b:]
    cases = {m.group(1): m.start() for m in re.finditer(r'case"([a-z]+)":', sw)}
    order = sorted(cases.values()) + [len(sw)]
    seg = {c: sw[p:order[order.index(p) + 1]] for c, p in cases.items()}
    seg["b"] = seg.get("b", "") + seg.get("f", "")
    bad = []
    for c, what in (("a", "Shift+A 開自動轉"), ("b", "Shift+B／F 開購買"), ("arrowup", "Shift+↑ 改價"), ("arrowdown", "Shift+↓ 改價")):
        body = seg.get(c, "")
        if not body:
            continue
        if not any(re.search(rf"(?<![\w$.]){re.escape(g)}(&&|\))", body) for g in guards):
            bad.append(what)
    return bad


def check_shortcut_bundle(upload: Path) -> None:
    """B19（Static Shift 官方自查 12-17 [222]／[171]，H1c 上傳包那一條）：包裡的快捷鍵處理函式，改價／開購買／開自動轉
    都要看「視窗開著」與「重播中」；newGame 送出前用模式全價比餘額。"""
    fe = upload / "frontend"
    if not fe.exists():
        return
    found, problems, cost = False, [], None
    for f in sorted((fe / "_app").rglob("*.js")):
        text = read(f)
        got = _bundle_shortcut_problems(text)
        if got is not None:
            found = True
            problems += [f"{f.name}：{x}" for x in got]
        m = text.find("play request blocked")
        if m >= 0:
            near = text[max(0, m - 700):m]
            cost = bool(cost) or ("costMultiplier" in near and "balanceAmount" in near)
        if "Insufficient balance for selected play mode" in text:
            # requireAffordablePlay form: isBetCostAvailable() itself prices the full multiplier (betCostMultiplier, A24)
            cost = bool(cost) or bool(re.search(r"costMultiplier\)\?\?1[^:]", text))
    if problems:
        add("FAIL", "B19", f"上傳包的快捷鍵在視窗開著或重播中還能動 {len(problems)} 處", "；".join(problems[:6]) +
            "。原始碼照 A24 修好後重建重新打包（Static Shift 12-17 官方自查 [222]／[171]）")
    elif found:
        add("PASS", "B19", "上傳包的快捷鍵改價／開購買／開自動轉都看視窗與重播")
    if cost is False or cost is None:
        add("FAIL", "B19", "上傳包送出前沒有用模式全價比餘額", "原始碼照 A24 加全價守門後重建重新打包")
    else:
        add("PASS", "B19", "上傳包送出前用模式全價比餘額")


def check_bundle_urls(upload: Path) -> None:
    """B15：打包版裡每個相對網址（new URL("…", 打包檔) 與 CSS url(…)）都要解析到上傳包裡真的存在的檔案。
    本機伺服器在網站根目錄時瀏覽器會把多出來的 "../" 停在根目錄，看起來正常；平台把遊戲放在好幾層資料夾底下，
    多跳一層就找不到。Tunnel Teller front v10–v13 所有 HTML 彈窗沒有木框就是這樣（Modals.svelte 的 ../../../，
    Stone 12-06「這太鳥了 你根本沒檢查到」）。畫面截圖抓不到沒打開的面板，所以這條是靜態解析。"""
    import posixpath
    fe = upload / "frontend"
    if not (fe / "_app").exists():
        return
    js_url = re.compile(r'new URL\(\s*"([^"`$]+)"\s*,[^;]{0,240}?new URL\(\s*"(_app/[^"]+)"\s*,\s*document\.baseURI')
    css_url = re.compile(r'url\(\s*[\'"]?(\.{1,2}/[^\'")]+)[\'"]?\s*\)')
    bad: list[str] = []
    seen = 0
    for f in sorted((fe / "_app").rglob("*")):
        if f.suffix not in (".js", ".css") or not f.is_file():
            continue
        text = read(f)
        own = f.relative_to(fe).as_posix()
        pairs = [(m.group(1), m.group(2)) for m in js_url.finditer(text)]
        if f.suffix == ".css":
            pairs += [(m.group(1), own) for m in css_url.finditer(text)]
        for rel, base in pairs:
            # the bundle's own fallback new URL("_app/…", document.baseURI) is relative to the page, not a file
            if rel.startswith(("data:", "http:", "https:", "blob:", "/", "_app/")):
                continue
            seen += 1
            target = posixpath.normpath(posixpath.join(posixpath.dirname(base), rel.split("?")[0].split("#")[0]))
            if target.startswith(".."):
                bad.append(f"{rel} → 跳出上傳包（從 {base}）")
            elif not (fe / target).is_file():
                bad.append(f"{rel} → {target} 不存在")
    bad = sorted(set(bad))
    if bad:
        add("FAIL", "B15", f"打包版有 {len(bad)} 個相對網址找不到檔案（平台上會 404）",
            "；".join(bad[:6]) + "。網址寫在 src/ 底下第二層的檔案（像 src/game/assets.ts）才會開發版、打包版都對；"
            "重建後用 scripts/package_ui_shots.mjs 在深層子路徑打開每個面板截圖看過（house-rules D9）")
    else:
        add("PASS", "B15", f"打包版 {seen} 個相對網址都解析到上傳包裡的檔案")


def check_phone_memory(app: Path, upload: Path) -> None:
    """B16：上傳包在 iPhone 12 大小的 WebKit 裡量過記憶體，而且量的就是這一包（house-rules G10）。
    2026-12-06 Engine live test：相撲猴 front v50 在 iPhone 12（iOS 18.6.2）一開遊戲規則就當掉。Mac 的 WebKit 量到
    閒置 ~1.4 GB、開規則再加 ~150 MB；每張上過 GPU 的圖 CPU 還留一份、規則面板畫兩次＋大濾鏡＋22 層動畫。
    截圖、桌機 Chrome 都看不出來，所以要量：scripts/phone_memory_probe.py 寫 <app>/design/qa/phone-memory.json，
    這裡比對檔案指紋（＝量的是這一包）並用 probe 的 evaluate() 重判預算。"""
    fe = upload / "frontend"
    if not (fe / "index.html").exists():
        return
    sys.path.insert(0, str(HERE))
    from phone_memory_probe import BUDGET, evaluate, tree_hash, warnings  # noqa: E402

    rec_path = app / "design" / "qa" / "phone-memory.json"
    how = (f"跑 phone_memory_probe.py --frontend {upload}/frontend --stub-from <試玩版資料夾> --out {rec_path}"
           "，打開 _shots/ 五張截圖看過（house-rules G10）")
    if not rec_path.exists():
        add("FAIL", "B16", "上傳包沒量過手機記憶體（iPhone 12 一開規則就當，相撲猴 12-06）", how)
        return
    try:
        rec = json.loads(read(rec_path))
    except ValueError:
        add("FAIL", "B16", "phone-memory.json 讀不出來", how)
        return
    if rec.get("frontend_tree_sha256") != tree_hash(fe):
        add("FAIL", "B16", "手機記憶體量的不是這一包（上傳包換過）", f"量測時間 {rec.get('measured_at')}；" + how)
        return
    problems = evaluate(rec)
    live = rec.get("live") or {}
    nums = (f"回收後 閒置 {live.get('idle_mb', -1):.0f}、規則 {live.get('rules_mb', -1):.0f}、賠率表 {live.get('paytable_mb', -1):.0f}、"
            f"玩三手 {live.get('play_mb', -1):.0f}、玩後開規則 {live.get('play_rules_mb', -1):.0f} MB")
    if problems:
        add("FAIL", "B16", "手機記憶體超標或量測不完整", "；".join(problems) + f"。{nums}。"
            "相撲猴的修法：pixi-svelte setTextureMemory（上 GPU 後放掉 CPU 圖、3 倍螢幕畫 2 倍）、面板只畫一次、"
            "捲動區不用 filter、卡片不各自動畫（design/qa/memory_1206/README.md）")
    else:
        add("PASS", "B16", f"手機記憶體在預算內（{nums}；預算 {BUDGET}）",
            "截圖：" + ", ".join(Path(x).name for x in rec.get("shots", [])))
    for w in warnings(rec):
        add("WARN", "B16", "手機記憶體原始峰值偏高（含還沒回收的 JS 垃圾）", w + "；看是哪一類在長（samples 的 top），說明後可放行")
    if not rec.get("context_restore", {}).get("tested"):
        add("WARN", "B16", "沒測 GPU 掉線還原", "不是 WebGL 或頁面沒有 __PIXI_APP__；iPhone 切到背景再回來會掉線，用 Safari 實機試一次")


def check_motion_life(app: Path, upload: Path) -> None:
    """B22：上傳包的人物動作有沒有一格一格跳、背景空白區會不會動（house-rules H1c；Tunnel Teller 12-24 第六次退件：
    The character animation frame rate is too low / The background is too static）。scripts/motion_life.py 用固定 60 fps 錄這一包。"""
    fe = upload / "frontend"
    if not (fe / "index.html").exists():
        return
    sys.path.insert(0, str(HERE))
    from phone_memory_probe import tree_hash  # noqa: E402

    path = app / "design" / "qa" / "motion-life.json"
    how = f"跑 motion_life.py {app} --upload {upload} --stub <試玩版資料夾>（框寫在 design/motion_boxes.json）"
    try:
        rec = json.loads(read(path)) if path.exists() else None
    except ValueError:
        rec = None
    if rec is None:
        add("WARN", "B22", "人物動作和背景動態沒量過（12-24 起；重新打包的款都要量）", how)
        return
    if rec.get("frontend_tree_sha256") != tree_hash(fe):
        add("WARN", "B22", "人物動作和背景動態量的不是這一包", f"量測時間 {rec.get('at')}；" + how)
        return
    from motion_life import BG_FAIL, BG_WARN, GAP_FAIL, JUMP_FAIL, JUMP_WARN, MOVING_MIN  # noqa: E402

    cast, bg = rec["cast"], rec["background"]
    say = f"人物單格跳動 {cast['jumps']} 次（間隔 {cast['gap_ms']} ms）、最長不動 {cast['longest_still_ms']} ms；背景空白區 2 秒內有變化 {bg['moving_2s']}%（空白區占畫面 {bg['free']}%）"
    if (cast["jumps"] >= JUMP_FAIL and cast["gap_ms"] >= GAP_FAIL) or bg["moving_2s"] < BG_FAIL:
        add("FAIL", "B22", "人物一格一格跳，或背景太靜（Engine 12-24 就是這兩句退件）", say + "；做法見 references/frame-animation.md、house-rules B22")
    elif cast.get("moving_frames", 0) < MOVING_MIN and cast["jumps"] < JUMP_WARN:
        add("WARN", "B22", "按 Spin 後人物幾乎沒動，跳不跳格沒量到（不能算過）", say + f"；有動的只有 {cast.get('moving_frames', 0)} 格——查 motion_boxes.json 的人物框，或換一個會讓人物動作的入口")
    elif cast["jumps"] >= JUMP_WARN or bg["moving_2s"] < BG_WARN:
        add("WARN", "B22", "人物動作或背景動態偏弱", say)
    else:
        add("PASS", "B22", "人物動作連續、背景會動", say)


def check_ui_feedback(app: Path, upload: Path) -> None:
    """B23：下注列按下去看得出、聽得到（house-rules D12–D14；Stone 2026-12-26 看 Here Be Snails：「turbo按鈕一階沒有變色看不出來」
    「buybonus底板顏色感覺可以換」「壓住額加減按鈕沒有聲音」，「不可以再犯」）。scripts/ui_feedback.py 在這一包上真的按、真的錄，
    這裡比對指紋並用它現在的門檻重判。BUY 牌面色只警告。"""
    fe = upload / "frontend"
    if not (fe / "index.html").exists():
        return
    sys.path.insert(0, str(HERE))
    from phone_memory_probe import tree_hash  # noqa: E402
    from ui_feedback import FORMAT, problems_of, warnings_of  # noqa: E402

    path = app / "design" / "qa" / "ui-feedback.json"
    how = (f"跑 verify_package.py（會帶到），或 ui_feedback.py --dir {upload}/frontend --stub <試玩版資料夾> --out {path} --shots <資料夾>"
           "（約 30 秒；下注列沒掛 bar:… 標籤的款要用 --turbo／--plus／--minus／--buy 給位置）")
    try:
        rec = json.loads(read(path)) if path.exists() else None
    except ValueError:
        rec = None
    if rec is None:
        add("FAIL", "B23", "turbo 有沒有換色、押注加減聽不聽得到，這一包沒量過（12-26 起每一包都要量）", how)
        return
    if rec.get("frontend_tree_sha256") != tree_hash(fe):
        add("FAIL", "B23", "按鈕反應量的不是這一包（上傳包換過）", f"量測時間 {rec.get('measured_at')}；" + how)
        return
    if rec.get("format") != FORMAT:
        add("FAIL", "B23", "按鈕反應是舊版量測程式量的，重量一次", how)
        return
    bad, t, s = problems_of(rec), rec.get("turbo"), rec.get("bet")
    if bad:
        add("FAIL", "B23", "下注列按下去看不出或聽不到（Stone 12-26 點名過）", "；".join(bad) + "。做法見 house-rules D12、D14；截圖 design/qa/verify/feedback_shots/turbo_states.png")
    elif t and s and s.get("margin") is not None:
        add("PASS", "B23", "turbo 開著會換色、押注加減每一下都聽得到",
            f"turbo {t['tiers']} 階、開著時鈕面至少 {min(t['changed'][p] for p in t['pairs'] if p.startswith('off')):.0%} 換色；加減音比音樂突出 {s['margin']} dB")
    if rec.get("missing"):
        add("WARN", "B23", "按鈕反應有項目沒量到：" + "、".join(rec["missing"]), "認不出位置：把位置寫進 design/verify.json 的 feedback_args 再量；量不了就人工按、人工聽，寫進回報")
    for w in warnings_of(rec):
        add("WARN", "B23", w, "看截圖 design/qa/verify/feedback_shots/ 的 turbo_states.png、buy.png（上排移開、下排滑鼠在鈕上；左起平常、一階、二階）")


def check_panel_style(app: Path, upload: Path) -> None:
    """B24：INFO、PAYTABLE 和 SETTINGS 同一套（house-rules D15；Stone 2026-12-26：「選項那邊info paytable跟settings風格不符」）。
    讀這一包的打包版截圖：設定卡的底色，另外兩張上也要找得到。框線、字型要人並排看。"""
    fe = upload / "frontend"
    if not (fe / "index.html").exists():
        return
    sys.path.insert(0, str(HERE))
    from phone_memory_probe import tree_hash  # noqa: E402
    from ui_feedback import panel_style  # noqa: E402

    out = app / "design" / "qa" / "verify"
    how = "design/ui_shots.json 要有名字叫 settings、rules、paytable 的三步，跑 verify_package.py --only ui,preflight；三張並排看框、底色、字色"
    try:
        shot_of = json.loads(read(out / "stamps.json"))["ui"]["key"]["pkg"]
    except (OSError, ValueError, KeyError, TypeError):
        shot_of = None
    if shot_of != tree_hash(fe):
        add("WARN", "B24", "INFO／PAYTABLE／SETTINGS 是不是同一套沒量到（沒有這一包的打包版截圖）", how)
        return
    r = panel_style(out / "ui_shots")
    if r is None:
        add("WARN", "B24", "INFO／PAYTABLE／SETTINGS 是不是同一套沒量到（缺截圖）", how)
    elif r["odd"]:
        name = {"rules": "INFO", "paytable": "PAYTABLE"}
        add("FAIL", "B24", "、".join(name[n] for n in r["odd"]) + " 和 SETTINGS 不是同一套面板（Stone 12-26 點名過）",
            f"{r['size']}：設定卡底色 Lab {r['settings']}，" + "、".join(f"{name[n]} {r['main'][n]}（同色只佔 {r['share'][n]:.0%}）" for n in r["odd"])
            + "。照 wp-snails/apps/HereBeSnails 的 Modals.svelte `.marg-book`：三個面板用同一張卡（house-rules D15）")
    else:
        add("PASS", "B24", "INFO、PAYTABLE 和 SETTINGS 同一個底色", f"{r['size']}：設定卡底色在兩張上各佔 {r['share']['rules']:.0%}、{r['share']['paytable']:.0%}；框和字型仍要並排看")


def bar_minimums() -> dict:
    """bar_audit.mjs 的 MIN 表（唯一來源；這裡只讀，不另抄一份）。"""
    src = read(HERE / "bar_audit.mjs")
    out = {}
    for m in re.finditer(r"'(\d+x\d+)':\s*\{\s*caption:\s*([\d.]+),\s*amount:\s*([\d.]+),\s*buy:\s*([\d.]+)\s*\}", src):
        out[m.group(1)] = {"caption": float(m.group(2)), "amount": float(m.group(3)), "buy": float(m.group(4))}
    return out


def check_bar_audit(app: Path, upload: Path) -> None:
    """B17：上傳包的下注列量過字級（house-rules D10）。
    「Poor bet UI bar」：Hairpin Heat 12-03、12-06 兩次，Tunnel Teller 12-07 一次，都是同一個版型——BALANCE、中間空一大段、
    框起來的 BET 加小小的上下鍵、沒中獎就不顯示 WIN、買入鈕的名字只有幾 px。相撲猴（12-03 過）每個數字都有自己的標籤，
    WIN 一直在，買入鈕寫 BUY BONUS。截圖擋不住下一款再用舊版型，所以量：scripts/bar_audit.mjs 寫
    <app>/design/qa/bar-audit.json，這裡比對檔案指紋（＝量的是這一包）並用 bar_audit.mjs 現在的門檻重判。"""
    fe = upload / "frontend"
    if not (fe / "index.html").exists():
        return
    sys.path.insert(0, str(HERE))
    from phone_memory_probe import tree_hash  # noqa: E402

    rec_path = app / "design" / "qa" / "bar-audit.json"
    how = (f"跑 node {HERE}/bar_audit.mjs --dir {upload}/frontend --stub <試玩版資料夾> --out {rec_path} --shots <資料夾>"
           "，截圖逐張看過（house-rules D10）")
    if not rec_path.exists():
        add("FAIL", "B17", "上傳包的下注列沒量過（Poor bet UI bar：Hairpin 12-03／12-06、Tunnel 12-07）", how)
        return
    try:
        rec = json.loads(read(rec_path))
    except ValueError:
        add("FAIL", "B17", "bar-audit.json 讀不出來", how)
        return
    if rec.get("frontend_tree_sha256") != tree_hash(fe):
        add("FAIL", "B17", "下注列量的不是這一包（上傳包換過）", f"量測時間 {rec.get('measured_at')}；" + how)
        return
    mins = bar_minimums()
    results = {r.get("size"): r for r in rec.get("results", [])}
    problems = []
    for size, mn in mins.items():
        r = results.get(size)
        if not r:
            problems.append(f"{size} 沒量")
            continue
        problems += [f"{size} {x}" for x in r.get("problems", [])]
        for word in ("BALANCE", "WIN", "BET"):
            c = (r.get("captions") or {}).get(word) or {}
            if (c.get("caption") or 0) < mn["caption"]:
                problems.append(f"{size} {word} 標籤 {c.get('caption')} px < {mn['caption']}")
            if (c.get("amount") or 0) < mn["amount"]:
                problems.append(f"{size} {word} 金額 {c.get('amount')} px < {mn['amount']}")
        if rec.get("need_buy", True) and ((r.get("buy") or {}).get("cap") or 0) < mn["buy"]:
            problems.append(f"{size} 買入鈕字 {(r.get('buy') or {}).get('cap')} px < {mn['buy']}")
    problems = list(dict.fromkeys(problems))
    if not mins:
        problems.append("讀不到 bar_audit.mjs 的門檻表")
    if problems or not rec.get("ok"):
        add("FAIL", "B17", "下注列字太小或少了 BALANCE／WIN／BET／BUY",
            "；".join(problems[:12]) + "。修法照相撲猴（12-03 過）或 Tunnel Teller 12-07：每個數字有自己的標籤、WIN 沒中獎也顯示 0、"
            "買入鈕寫 BUY BONUS，字級達 bar_audit.mjs 的門檻")
    else:
        nums = "、".join(
            f"{k} 標籤 {min(((results[k].get('captions') or {}).get(w) or {}).get('caption') or 0 for w in ('BALANCE', 'WIN', 'BET')):.1f} px"
            for k in mins if k in results)
        add("PASS", "B17", f"下注列 BALANCE／WIN／BET 標籤、金額、買入鈕字都達門檻（{nums}）",
            f"量測 {rec.get('measured_at')}；門檻 {mins}")
    if not rec.get("need_buy", True):
        add("WARN", "B17", "下注列量測沒查買入鈕（--no-buy）", "這款沒有買入功能才可以；有的話拿掉 --no-buy 重量")


# ───────────────────────── upload (staged) checks ─────────────────────────


def check_upload_structure(upload: Path) -> bool:
    ok = True
    need = {
        "frontend/index.html": "前端",
        "math/index.json": "數學",
        "README.md": "README（要寫清楚平台上目前是哪一版、這包有沒有上傳）",
    }
    for rel, what in need.items():
        if (upload / rel).exists():
            add("PASS", "B1", f"upload 有 {rel}")
        else:
            add("FAIL", "B1", f"upload 缺 {rel}", what)
            ok = False
    for kind, why in (("thumbnail", "商店縮圖三個檔：BG、FG、provider logo"), ("cover", "每款都要封面 1920×1080 BG＋FG（Stone 10-04）")):
        d = upload / kind
        bg = list(d.glob("*-BG.png")) if d.exists() else []
        fg = list(d.glob("*-FG.png")) if d.exists() else []
        if bg and fg:
            add("PASS", "B1", f"upload/{kind} 有 BG＋FG")
        else:
            add("FAIL", "B1", f"upload/{kind} 缺 BG 或 FG", why)
        if kind == "thumbnail" and d.exists() and not [p for p in d.iterdir() if "logo" in p.name.lower()]:
            add("FAIL", "B1", "upload/thumbnail 缺 provider logo", "縮圖是三個檔，不是一個（Wild Party）")
    return ok


def check_upload_contamination(upload: Path) -> None:
    fe = upload / "frontend"
    if not fe.exists():
        return
    idx = read(fe / "index.html")
    bad = re.findall(r"localhost:\d+|stub\.local|127\.0\.0\.1:\d+|stub-data\.js|stub\.js", idx)
    stray = [p.name for p in fe.iterdir() if re.search(r"stub|playtest", p.name, re.I)]
    if bad or stray:
        add("FAIL", "B2", "staged frontend 混入 playtest／stub", ", ".join(sorted(set(bad)) + stray))
    else:
        add("PASS", "B2", "staged frontend 沒有 playtest／stub／localhost")


def check_staged_is_current(app: Path, upload: Path) -> None:
    b, u = app / "build" / "index.html", upload / "frontend" / "index.html"
    if not b.exists() or not u.exists():
        add("WARN", "B3", "無法比對 build 與 staged（缺 index.html）", f"{b if not b.exists() else u}")
        return
    newest_src = max((p.stat().st_mtime for p in walk(app / "src")), default=0)
    if newest_src > b.stat().st_mtime + 1:
        add("WARN", "B3", "src 比 build/ 新", "上傳包不是目前原始碼的建置；重跑 ship.sh（「同一最終版本」規則）")
    if sha(b) != sha(u):
        add("WARN", "B3", "staged frontend 的 index.html ≠ app build/", "確認 stage 的是最後一次 build；舊包會把修好的東西蓋回去")
    else:
        add("PASS", "B3", "staged frontend ＝ 目前 build")


def check_math(upload: Path) -> list[tuple[str, float, float]]:
    math = upload / "math"
    cli = shutil.which("stakecli") or str(Path.home() / ".local/bin/stakecli")
    if not math.exists() or not Path(cli).exists():
        add("WARN", "B4", "沒跑 stakecli compliance", "math/ 不存在或找不到 stakecli")
        return []
    env = dict(os.environ, STAKE_NO_UPDATE_CHECK="1")
    out = subprocess.run([cli, "compliance", str(math)], capture_output=True, text=True, env=env, timeout=300)
    text = out.stdout + out.stderr
    fails = [l.strip() for l in text.splitlines() if l.strip().startswith("FAIL")]
    if fails:
        add("FAIL", "B4", f"stakecli compliance：{len(fails)} FAIL", " ｜ ".join(fails[:4]))
    else:
        add("PASS", "B4", "stakecli compliance 0 FAIL")
    cost = {m.group(1): float(m.group(2)) for m in re.finditer(r'Mode "([^"]+)" cost: cost=([0-9.]+)', text)}
    rtp = {m.group(1): float(m.group(2)) for m in re.finditer(r'Mode "([^"]+)" RTP: ([0-9.]+)%', text)}
    modes = sorted(((m, cost.get(m, 0.0), r) for m, r in rtp.items()), key=lambda x: x[1])
    if not modes:
        add("WARN", "B4", "讀不到各模式 RTP", text[:200])
        return []
    line = "、".join(f"{m} {r:.2f}%（{c:g}×）" for m, c, r in modes)
    out_band = [m for m, _, r in modes if not (96.00 <= round(r, 2) <= 96.10)]
    if out_band:
        add("FAIL", "B4", "RTP 不在 96.00–96.10", f"{line}；超出：{', '.join(out_band)}（Stone 10-11）")
    else:
        add("PASS", "B4", "每個模式 RTP 都在 96.00–96.10", line)
    if len(modes) > 1:
        rs = [round(r, 2) for _, _, r in modes]
        if len(set(rs)) == 1:
            add("FAIL", "B4", "所有模式同一個 RTP", "主遊戲最低、購買依價格遞增（Stone 10-15）")
        # 同價（最低價）的模式都是主遊戲，可以同一個 RTP：Rap Sheet 三位囚犯，Stone 選「三位 RTP 都 96.05%」（SPEC 選角 #13）。
        # 購買仍要高過每一個主遊戲，而且越貴越高。
        elif ((mains := [round(r, 2) for _, c, r in modes if c == modes[0][1]]) and (buys := rs[len(mains):]) is not None
              and (any(b < a for a, b in zip(buys, buys[1:])) or (buys and max(mains) >= min(buys)))):
            add("FAIL", "B4", "RTP 沒有依價格遞增", f"{line}；主遊戲要最低，越貴的購買越高")
        else:
            add("PASS", "B4", "RTP 依模式價格遞增（主遊戲最低）")
        if rs[0] >= 96.10:
            add("WARN", "B4", "主遊戲 RTP 已在上限", "留空間給購買模式")
    return modes


def check_rtp_in_frontend(upload: Path, modes: list[tuple[str, float, float]]) -> None:
    fe = upload / "frontend"
    if not modes or not fe.exists():
        return
    blob = ""
    for p in walk(fe, {".js", ".html", ".json"}):
        if p.stat().st_size < 8_000_000:
            blob += read(p)
    missing = []
    for m, _, r in modes:
        pct, frac = f"{r:.2f}", f"{r / 100:.4f}".rstrip("0")
        if pct not in blob and frac not in blob and frac.lstrip("0") not in blob:
            missing.append(f"{m} {pct}%")
    if missing:
        add("FAIL", "B5", "前端找不到數學的 RTP 數字", "規則頁的 RTP 和 math 不同步（先跑 sync_math_config 再 build）：" + ", ".join(missing))
    else:
        add("PASS", "B5", "前端含每個模式的 RTP 數字（規則頁與 math 同步）")


def check_store_art(upload: Path) -> None:
    script = HERE / "check_thumbnail.py"
    try:
        out = subprocess.run([sys.executable, str(script), "--upload", str(upload)], capture_output=True, text=True, timeout=120)
    except Exception as e:  # noqa: BLE001
        add("WARN", "B6", "check_thumbnail.py 沒跑成", str(e))
        return
    text = (out.stdout + out.stderr).strip()
    if "No module named" in text:
        add("WARN", "B6", "check_thumbnail.py 需要 Pillow", "用 /Applications/anaconda3/bin/python3 跑這支")
    elif out.returncode != 0:
        add("FAIL", "B6", "商店圖太暗", text.replace("\n", " ｜ ")[:300])
    elif "WARN" in text:
        add("WARN", "B6", "商店圖亮度接近門檻", text.replace("\n", " ｜ ")[:300])
    else:
        add("PASS", "B6", "商店縮圖＋封面亮度（check_thumbnail.py）")


def check_provider_logo(upload: Path) -> None:
    d = upload / "thumbnail"
    mine = [p for p in d.glob("*.png") if "logo" in p.name.lower()] if d.exists() else []
    if not mine:
        return
    def pix(p: Path) -> str:
        # 同一張圖重新存檔位元組會不同（Dragon Tide 的 logo 就是），所以比解碼後的像素
        try:
            from PIL import Image
            im = Image.open(p).convert("RGBA")
            return hashlib.sha256(repr(im.size).encode() + im.tobytes()).hexdigest()
        except Exception:  # noqa: BLE001
            return sha(p)

    others: dict[str, int] = {}
    for p in upload.parent.glob("*/thumbnail/*.png"):
        if "logo" in p.name.lower() and p.parent.parent != upload and not p.parent.parent.name.startswith("_"):
            h = pix(p)
            others[h] = others.get(h, 0) + 1
    if not others:
        return
    common, n = max(others.items(), key=lambda kv: kv[1])
    if n >= 3 and pix(mine[0]) != common:
        add("WARN", "B7", f"provider logo（{mine[0].name}）和其他 {n} 款用的不是同一個檔",
            "這個檔是工作室 logo，不是遊戲標題（Turf 的曾經是 TURF WAR 字樣，還被複製到三款）。打開看一眼")
    else:
        add("PASS", "B7", "provider logo 和其他遊戲是同一個檔")


def check_audio_dupes(upload: Path) -> None:
    fe = upload / "frontend"
    if not fe.exists():
        return
    by: dict[str, list[str]] = {}
    for p in fe.rglob("*"):
        if p.suffix.lower() in {".wav", ".m4a", ".mp3", ".ogg", ".webm"} and p.is_file():
            by.setdefault(sha(p), []).append(p.name)
    dup = [v for v in by.values() if len(v) > 1]
    if dup:
        add("WARN", "B9", f"有 {len(dup)} 組內容完全相同的音檔", "同一個聲音當成不同 cue（酸黃瓜 win_max＝win_small）：" + " ｜ ".join("＝".join(g[:3]) for g in dup[:4]))
    elif by:
        add("PASS", "B9", f"音檔沒有重複內容（{len(by)} 檔）")


AUDIO_EXT = {".wav", ".m4a", ".mp3", ".ogg", ".webm"}


def check_audio_siblings(upload: Path) -> None:
    """Sound files byte-identical to another game's staged package (Reused assets / Bad sound design)."""
    fe = upload / "frontend"
    if not fe.exists():
        return
    mine = {sha(p): p.name for p in fe.rglob("*") if p.suffix.lower() in AUDIO_EXT and p.is_file() and p.stat().st_size < 40_000_000}
    if not mine:
        return
    worst, worst_n = "", 0
    for other in sorted(upload.parent.iterdir()):
        ofe = other / "frontend"
        if other == upload or other.name.startswith("_") or not ofe.is_dir():
            continue
        theirs = {sha(p) for p in ofe.rglob("*") if p.suffix.lower() in AUDIO_EXT and p.is_file() and p.stat().st_size < 40_000_000}
        n = len(set(mine) & theirs)
        if n > worst_n:
            worst, worst_n = other.name, n
    share = worst_n / len(mine)
    if share >= 0.5:
        add("FAIL", "B10", f"{worst_n}/{len(mine)} 個音檔和 {worst} 位元組相同",
            "這款沿用對方的音效，或對方沿用這款的（工具分不出誰是來源）。沿用＝「Reused assets」「Bad sound design」"
            "（Go Banandit 10-04，5.0/9）；佔位音要在 README 標明，送審前換掉")
    elif worst_n:
        add("WARN", "B10", f"{worst_n}/{len(mine)} 個音檔和 {worst} 位元組相同", "逐一確認是共用的 UI 音還是沒換的殘留")
    else:
        add("PASS", "B10", f"音檔沒有和其他遊戲相同的（{len(mine)} 檔）")


BUNDLE_WARN_MB = 60    # our pick (the docs give no number): staged packages of passed games top out ~58 MB (2026-11-25)
# 2026-12-16 (H1c): Tunnel Teller front v35 (79 MB, every PNG preloaded) drew "Performance issues" - the first time
# for any of our games. Over the line is now a FAIL. A PNG of 1 MB or more is listed as a WARN (a webp of the same
# plate is a fraction; design/slim_assets.py in SumoMonkey / TunnelTeller): live games passed with a few, and cast
# atlases are character-review inputs, so it is not a FAIL on its own.
BUNDLE_FAIL_MB = BUNDLE_WARN_MB
BIG_PNG_WARN_MB = 1.0
BIG_IMAGE_MB = 3.0     # one 1920 background as PNG is ~3.5 MB; the same plate as webp is a fraction
ASSET_EXT = {".png", ".webp", ".jpg", ".jpeg", ".wav", ".m4a", ".mp3", ".ogg", ".webm", ".mp4",
             ".json", ".atlas", ".ttf", ".otf", ".woff", ".woff2"}


def _frontend_bytes(fe: Path) -> int:
    return sum(p.stat().st_size for p in fe.rglob("*") if p.is_file())


def check_bundle_size(upload: Path) -> None:
    """Staged frontend weight（Engine「How games are reviewed」2026-11-25：包要小，載入太久＝體驗差）。

    量的是 upload/<Game>/frontend 在硬碟上的總量，不是首次載入量：大檔是不是開場就載，
    要在瀏覽器 network 面板看。沒被 html/js/json/css/atlas 提到的檔不會被載入，但會進包。
    """
    fe = upload / "frontend"
    if not fe.is_dir():
        return
    files = [p for p in fe.rglob("*") if p.is_file()]
    total = sum(p.stat().st_size for p in files)
    refs = "".join(read(p) for p in files if p.suffix.lower() in {".html", ".js", ".json", ".css", ".atlas"})
    unref = [p for p in files if p.suffix.lower() in ASSET_EXT and p.name not in refs and p.stem not in refs]
    unref_b = sum(p.stat().st_size for p in unref)
    big = sorted((p for p in files if p.suffix.lower() in {".png", ".webp", ".jpg", ".jpeg"}
                  and p.stat().st_size > BIG_IMAGE_MB * 1e6), key=lambda p: -p.stat().st_size)
    others = sorted(_frontend_bytes(o / "frontend") for o in upload.parent.iterdir()
                    if o != upload and not o.name.startswith("_") and (o / "frontend").is_dir())
    median = others[len(others) // 2] / 1e6 if others else 0.0
    mb = total / 1e6
    scale = f"{mb:.0f} MB（其他 {len(others)} 款中位數 {median:.0f} MB；門檻 {BUNDLE_WARN_MB} MB 是自訂的）"
    problems = []
    fails = []
    if mb > BUNDLE_FAIL_MB:
        fails.append(f"整包 {scale}")
    big_png = sorted((p for p in files if p.suffix.lower() == ".png" and p.stat().st_size >= BIG_PNG_WARN_MB * 1e6),
                     key=lambda p: -p.stat().st_size)
    if big_png:
        problems.append(f"{len(big_png)} 張 PNG ≥ {BIG_PNG_WARN_MB:.0f} MB：" + "、".join(
            f"{p.relative_to(fe)} {p.stat().st_size / 1e6:.1f}" for p in big_png[:6]) + "（改 webp：有損 q90 給大圖、無損給細線小圖）")
    if big:
        problems.append(f"{len(big)} 張圖超過 {BIG_IMAGE_MB:.0f} MB：" + "、".join(
            f"{p.relative_to(fe)} {p.stat().st_size / 1e6:.1f}" for p in big[:5]) + "（png 改 webp 或降尺寸，先並排比對畫質）")
    if unref_b > 1e6:
        problems.append(f"{len(unref)} 個檔沒被任何 html/js/json 提到（{unref_b / 1e6:.1f} MB）：" + "、".join(
            str(p.relative_to(fe)) for p in unref[:5]))
    if fails:
        add("FAIL", "B11", "上傳包太大（Tunnel v35 79 MB 被標 Performance issues，12-16）", " ｜ ".join(fails + problems) +
            " ｜ 修法：design/slim_assets.py（Sumo／Tunnel 版）；house-rules G6a；只修未上線的")
    elif problems:
        add("WARN", "B11", "上傳包偏大", " ｜ ".join(problems) +
            " ｜ Engine 審核文件把包大小列為好遊戲條件（review-log.md「Engine docs 2026-11-25」）；只修未上線的")
    else:
        add("PASS", "B11", f"上傳包 {scale}")


DISTRIBUTION_LINE = re.compile(r"(?:發行範圍|distribution)\s*[:：]\s*([^\n]+)", re.IGNORECASE)
# (相對 media/ 的 glob, 說明, 要去背, 最小寬, 最小高, 長寬比 or None)。尺寸是 Claude 12-03 自訂（公告沒給），見 packaging.md §6d
MEDIA_ITEMS = [
    ("brand/*-Logo.png", "遊戲 logo（全彩、透明底、寬 ≥ 2000）", True, 2000, 0, None),
    ("asset/tiles/*-Tile-1x1.png", "方形 tile 1080×1080", False, 1080, 1080, 1.0),
    ("asset/tiles/*-Tile-3x4.png", "直式 tile 1080×1440", False, 1080, 1440, 3 / 4),
    ("asset/tiles/*-Tile-16x9.png", "橫式 tile 1920×1080", False, 1920, 1080, 16 / 9),
    ("asset/characters/*-Character-MG.png", "MG 角色全身去背（高 ≥ 2000）", True, 0, 2000, None),
    ("asset/characters/*-Character-FG.png", "FG 角色全身去背（高 ≥ 2000）", True, 0, 2000, None),
    ("asset/backgrounds/*-Background-MG.png", "MG 背景空景 ≥ 1920×1080", False, 1920, 1080, None),
    ("asset/backgrounds/*-Background-FG.png", "FG 背景空景 ≥ 1920×1080", False, 1920, 1080, None),
]


def _luma_stats(im) -> tuple[float, float]:
    """(整張平均亮度, 外框 4% 平均亮度)，縮到 200 px 高量，Rec.709，和 check_thumbnail.py 同一把尺。"""
    g = im.convert("RGB")
    g = g.resize((max(1, round(g.width * 200 / g.height)), 200))
    px = [0.2126 * r + 0.7152 * gg + 0.0722 * b for r, gg, b in g.getdata()]
    w, h = g.size
    b = max(1, round(min(w, h) * 0.04))
    edge = [px[y * w + x] for y in range(h) for x in range(w) if x < b or y < b or x >= w - b or y >= h - b]
    return sum(px) / len(px), sum(edge) / len(edge)


def check_media_kit(upload: Path) -> None:
    """B12（house-rules G8，2026-12-03 Engine 公告）：network 遊戲沒有媒體素材包就上不了線。

    讀 README 的「發行範圍：」。只上 Stake → PASS；沒寫 → INFO；network → 檢查 upload/<Game>/media/
    與團隊 brand 包 upload/_Team/brand/。只上 Stake 的遊戲不會因為這條多出 FAIL（G4a 遇新 FAIL 會停）。
    """
    m = DISTRIBUTION_LINE.search(read(upload / "README.md"))
    if not m:
        add("INFO", "B12", "README 沒寫發行範圍",
            "加一行「發行範圍：Only on Stake」或「發行範圍：network」（house-rules G8）；Stone 12-03：目前每一款都只上 Stake")
        return
    val = m.group(1).strip()
    if re.search(r"only\s+on\s+stake|只上\s*stake", val, re.I):
        add("PASS", "B12", "發行範圍只上 Stake：不需要 network 素材包", val[:80])
        return
    if not re.search(r"network", val, re.I):
        add("INFO", "B12", f"發行範圍寫的是「{val[:40]}」，看不出是哪一種",
            "寫成「發行範圍：Only on Stake」或「發行範圍：network」（house-rules G8）")
        return
    try:
        from PIL import Image
    except ImportError:
        add("WARN", "B12", "network 素材包檢查需要 Pillow", "用 /Applications/anaconda3/bin/python3 跑這支")
        return
    media = upload / "media"
    problems: list[str] = []
    warns: list[str] = []

    def inspect(p: Path, need_alpha: bool, min_w: int, min_h: int, aspect: float | None, tile: bool) -> None:
        try:
            im = Image.open(p)
            im.load()
        except Exception as e:  # noqa: BLE001
            problems.append(f"{p.name} 打不開（{e}）")
            return
        w, h = im.size
        if w < min_w or h < min_h:
            problems.append(f"{p.name} {w}×{h} 太小（要 ≥ {min_w or '-'}×{min_h or '-'}）")
        if aspect and abs(w / h - aspect) / aspect > 0.01:
            problems.append(f"{p.name} 比例 {w}×{h} 不是 {aspect:.3f}")
        if need_alpha:
            a = im.convert("RGBA").getchannel("A")
            corners = [a.getpixel(xy) for xy in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1))]
            if im.mode not in ("RGBA", "LA", "PA") or max(corners) > 10:
                problems.append(f"{p.name} 不是真的去背（mode {im.mode}，四角 alpha {corners}）")
        if tile:
            mean, edge = _luma_stats(im)
            if mean < 80:
                problems.append(f"{p.name} 太暗（平均 {mean:.0f} < 80，G2）")
            elif mean < 100:
                warns.append(f"{p.name} 偏暗（平均 {mean:.0f}）")
            if edge < 60:
                warns.append(f"{p.name} 四邊偏暗（外框平均 {edge:.0f}；Stake：avoid dark edges）")

    for pattern, label, need_alpha, min_w, min_h, aspect in MEDIA_ITEMS:
        hits = sorted(media.glob(pattern)) if media.is_dir() else []
        if not hits:
            problems.append(f"缺 media/{pattern}：{label}")
            continue
        for p in hits:
            inspect(p, need_alpha, min_w, min_h, aspect, "/tiles/" in p.as_posix())
    symbols = sorted(media.glob("asset/symbols/*-Symbol-*.png")) if media.is_dir() else []
    for key in ("wild", "scatter"):
        if not [p for p in symbols if key in p.stem.lower()]:
            problems.append(f"缺 media/asset/symbols/<Game>-Symbol-{key.upper()}.png")
    if len(symbols) < 3:
        problems.append(f"symbols 只有 {len(symbols)} 張：WILD、SCATTER、每個大圖騰各一張")
    for p in symbols:
        inspect(p, True, 512, 512, None, False)
    team = upload.parent / "_Team" / "brand"
    if not (team.is_dir() and list(team.glob("*.svg"))):
        problems.append("團隊 brand 包不存在或沒有 SVG（upload/_Team/brand/，packaging.md §6d）")
    if problems:
        add("FAIL", "B12", f"network 遊戲的媒體素材包不齊（{len(problems)} 項）",
            " ｜ ".join(problems[:8]) + " ｜ 沒有素材包 network 遊戲上不了線（Engine 2026-12-03）")
    elif warns:
        add("WARN", "B12", "network 素材包齊了，tile 亮度要看", " ｜ ".join(warns[:6]))
    else:
        add("PASS", "B12", "network 媒體素材包齊全", "README 要寫 Media 分頁傳了沒（stakecli 不傳）")


def check_x_post(upload: Path) -> None:
    """B13（house-rules G9，2026-12-03）：每款新機核准前要有 X 宣傳包 docs/x-posts/<Game>/。

    只出 WARN／INFO，不出 FAIL（G4a 遇新 FAIL 會停，宣傳包不該擋上傳）。
    影片比 frontend 裡最新的檔舊 → INFO：片段裡的畫面有改就重錄。
    """
    kit = upload.parent.parent / "docs" / "x-posts" / upload.name
    missing = [n for n in ("post.md", "clip.mp4", "sheet.jpg") if not (kit / n).is_file()]
    if missing:
        add("WARN", "B13", f"X 宣傳包缺 {', '.join(missing)}",
            f"{kit}；送審那包定了就做，核准當天交 Stone 發（house-rules G9、scripts/promo/README.md）")
        return
    post = read(kit / "post.md")
    if "18+" not in post:
        add("WARN", "B13", "post.md 的貼文沒有「18+ | Play responsibly」結尾", str(kit / "post.md"))
    front = upload / "frontend"
    newest = max((p.stat().st_mtime for p in front.rglob("*") if p.is_file()), default=0) if front.exists() else 0
    clip_t = (kit / "clip.mp4").stat().st_mtime
    if newest > clip_t:
        add("INFO", "B13", "X 影片比 frontend 舊",
            "片段裡的畫面（期待點那一拍、名字、UI）有改就用 scripts/promo/ 重錄；沒改就在回報說一句")
        return
    add("PASS", "B13", "X 宣傳包齊全，影片不比前端舊", str(kit))


def check_readme(upload: Path) -> None:
    t = read(upload / "README.md")
    if not t:
        return
    if re.search(r"(front|math)\s*v\d+|published|未上傳|not uploaded|staged|平台", t, re.I):
        add("PASS", "B8", "README 有寫平台版本／上傳狀態")
    else:
        add("WARN", "B8", "README 沒寫平台上是哪一版", "AGENTS.md：打包更新要說明平台本身有沒有更新")


# ───────────────────────── report ─────────────────────────

MANUAL = """\
只能人工看的閘門（每條都退過件；逐條回報「看了哪一格、結果」）：
  □ 實機：桌機 1440×900、16:10、4:3、直式 390×844、320×568、pop-out S；MG、FG、購買、重播各走一次
  □ 首次載入：清快取、Chrome 網路節流 Fast 4G 開一次，記下載入畫面幾秒、開場載了幾 MB（Engine 審核文件 11-25：載入久＝體驗差）
  □ 角色零缺陷：每層亮／暗底、全部動作每 0.12 s 逐格、遊戲內桌機＋直式（AGENTS.md）
  □ 角色面向盤面、身體與所有表演都不壓盤面（16:10、4:3 最窄）
  □ 角色不被背景吃掉（MG、FG 背景各看一次）
  □ 每個符號在停輪盤面上有自己的待機表演；背景有東西自己在動
  □ 數字都在乾淨底上、不壓插圖；最暗那階也讀得清楚（不是墨字加墨邊）
  □ hover：每顆按鈕與 Buy Bonus 用真滑鼠移上去，會亮、不反灰、圖示不消失
  □ 開著的狀態：turbo 每一階、自動轉進行中，1:1 一眼看得出，滑鼠停在鈕上也一樣（D12）；BUY BONUS 牌從背景跳出來（D13）
  □ 押注加減（下注列、購買選單兩處）在音樂放著時，用喇叭每一下都聽得到（D14）
  □ INFO、PAYTABLE、SETTINGS、購買選單、確認卡、自動轉、押注選單並排：同一套框、底色、字色、字型（D15）
  □ 套了範本／新下注列：不歪、不壓道具或人物、沒有 emoji、面板不透影、FG／重播時不留孤兒按鈕
  □ 打包版畫面（house-rules D9）：scripts/package_ui_shots.mjs 把 upload/<Game>/frontend 放在深層子路徑，1000×452／1440×900／390×844
    逐張看開場頁（按繼續前）、購買視窗、購買確認、下注選單、自動轉、設定、付費表、規則、重播卡：框和底圖都在、沒有疊影、
    沒有被切到的牌／按鈕、沒有空白或佔位圖、字讀得清楚；report.json 0 個找不到的請求
  □ runtime 稽核：social_text_audit.js（?social=true&currency=GC 每個畫面，含 FS 結算、下注選單、餘額不足、重播卡；先塞「a pay-anywhere slot」反向測試要 FAIL；開了 useJurisdictionSocial 的另跑 ?qa_juris=social 不帶 ?social（A26），開場、規則各分頁捲到底、賠率表）、ui_center_audit.js
  □ 遊戲名稱：全名＋每個字在 Stake（site:stake.com）和 slotcatalog 查過同題材撞字（house-rules G7）
  □ 帶數值的符號每一階都讀得到；說明頁列出每個數值
  □ 文案對 books 驗（不是對規格）；送審描述 150–190 字
  □ 商店圖：BG＋FG 合成後 200 px 看得出主題；封面右上、左下留空
  □ 音效：新音效 Stone 試聽過；BGM 是真的音樂；大獎音效每級更長；沒有和姊妹作相同的檔
  □ 16 個語言：新字串都有；最長語言（德文）沒有溢出
  □ 這次修的問題：另一隻角色、其他尺寸、未上線的姊妹作、每棵 worktree 都查過
  □ 官方 self-check（engine-self-check.md）跑過，FAIL 修完或 Stone 明確接受
  □ 來源層／合成圖／Spine images／runtime 裁圖／烘焙／預覽／upload 是同一最終版本
"""


def _local_day(iso: str) -> str:
    from datetime import datetime
    try:
        return datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone().strftime("%m-%d %H:%M")
    except ValueError:
        return iso[:10]


def check_cast_pending(app: Path) -> None:
    """角色入口「存到遊戲」或「還原」改過人物骨架、還沒跑角色驗收 → 擋打包（Stone 11-22）。"""
    import json
    import os
    hub_dir = Path(os.environ["SPINE_QC_HUB"]).parent if os.environ.get("SPINE_QC_HUB") else Path.home() / "stake-engine" / "qc-hub"
    pend = hub_dir / "pending-acceptance.json"
    if not pend.exists():
        add("PASS", "A15", "角色入口沒有待驗收的修改", str(pend))
        return
    try:
        items = json.loads(pend.read_text(encoding="utf-8")).get("items", {})
    except Exception as e:  # noqa: BLE001
        add("FAIL", "A15", "角色入口的待驗收清單讀不懂", f"{pend}：{e}")
        return
    mine = {k: v for k, v in items.items() if Path(v.get("appDir", "")).resolve() == app}
    if not mine:
        add("PASS", "A15", "角色入口沒有這款的待驗收修改", f"{len(items)} 筆別款的待驗收" if items else "")
        return
    for key, it in mine.items():
        skel = Path(it["appDir"]) / it["skeleton"]
        base = skel.parent / "rig-backup" / it["base"] if it.get("base") else None
        add("FAIL", "A15", f"角色入口改過「{it.get('characterName', key)}」的動作，還沒驗收",
            f"{_local_day(it.get('since', ''))} 起存了 {it.get('saves', '?')} 次，改到：{'、'.join(it.get('animations', [])) or '（沒列出）'}；"
            f"跑角色驗收（全部動作逐格、關節與最大彎曲、check_limb_pose、silhouette_diff 對 {base or '上一版'}、遊戲裡桌機＋直式手機）"
            f"沒問題後：node ~/tools/spine-generator-rig/bin/spine-motion.js hub-accept {key} --note \"證據在哪\"")


def check_claude_cast_review(app: Path) -> None:
    """Read-only: verify the post-render receipt, never spend API credits while packaging."""
    import subprocess
    import sys
    hub = Path(os.environ['SPINE_QC_HUB']).parent if os.environ.get('SPINE_QC_HUB') else Path.home() / 'stake-engine/qc-hub'
    directory = hub / 'claude-review'
    if not (directory / 'pipeline-enabled.json').exists():
        return
    script = directory / 'pipeline.py'
    if not script.exists():
        add('FAIL', 'A16', 'Claude 動畫複查程式不存在', str(script))
        return
    try:
        result = subprocess.run([sys.executable, str(script), '--registry', str(hub/'games.json'), 'gate', '--app', str(app), '--json'], capture_output=True, text=True, timeout=120)
        output = json.loads(result.stdout)
        status = output.get('status')
        if status in ('live','unregistered'):
            return
        level = 'FAIL' if result.returncode or not output.get('ok') else ('WARN' if status == 'baseline' else 'PASS')
        add(level, 'A16', 'Claude 動畫複查已納入角色驗收' if level == 'PASS' else 'Claude 動畫複查驗收狀態', output.get('detail','') + ('；'+output['acceptance_note'] if output.get('acceptance_note') else ''))
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        add('FAIL', 'A16', 'Claude 動畫複查狀態讀取失敗', str(error))


def check_swap_pose(app: Path) -> None:
    """A17 (Delft 12-03, Stone「這東西修好以後不能再犯」): swap drawings only at their painted bend."""
    import subprocess
    import sys
    script = Path(__file__).resolve().parent / 'check_swap_pose.py'
    try:
        r = subprocess.run([sys.executable, str(script), str(app), '--json'], capture_output=True, text=True, timeout=300)
        out = json.loads(r.stdout)
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        add('FAIL', 'A17', 'check_swap_pose.py 跑不起來', str(error))
        return
    if not out.get('skeletons'):
        add('PASS', 'A17', '沒有 Spine 骨架 JSON 可查換圖姿勢', '人物不是 Spine JSON（相撲猴、Hard Time 等）：換圖格照 B8 逐格看')
        return
    fails = [x for x in out['results'] if x['level'] == 'FAIL']
    warns = [x for x in out['results'] if x['level'] == 'WARN']
    if fails:
        add('FAIL', 'A17', f'換圖在沒畫好的彎度出現 {len(fails)} 處（舉手／出拳圖接縫、手離開袖口）',
            '；'.join(f"{Path(x['file']).name} {x['detail']}" for x in fails[:6]) + '。修法：換圖那格骨頭一步到畫的姿勢（stepped），換圖期間關節維持畫的彎度；見 house-rules B8、obsidian-sun art/cast-delft/tools/swap_cut.py')
    elif warns:
        add('WARN', 'A17', '換圖期間有 IK 帶的關節，讀不到角度', '；'.join(x['detail'] for x in warns[:4]))
    else:
        infos = [x for x in out['results'] if x['level'] == 'INFO']
        mesh = [x for x in infos if ' mesh pair ' in x['detail']]
        drawn = [x for x in infos if ' hinged pair ' not in x['detail'] and x not in mesh]
        add('PASS', 'A17', '換圖只在畫好的彎度出現', f"{out['skeletons']} 個骨架" + (f"；{len(drawn)} 處在 design/swap_pose_overrides.json 宣告為逐格圖取代（遊戲不顯示骨架那段）" if drawn else '')
            + (f"；{len(infos) - len(drawn) - len(mesh)} 處是宣告的關節片（上下兩截圓頭相接），每個彎度都量過關節不露底" if len(infos) > len(drawn) + len(mesh) else '')
            + (f"；{len(mesh)} 處是宣告的網格手臂（跟著手肘彎），每個彎度都量過離畫的彎度、手肘厚度、不露底、不斷開" if mesh else ''))



def check_drawn_boil(app: Path) -> None:
    """A27 (Tunnel Teller v37 退件 12-20 Low quality assets + Poor animations; house-rules H1c): hand-drawn frame moves
    must not boil - the legs / skirt / boots that stand still are redrawn in every generated drawing."""
    import subprocess
    import sys
    script = Path(__file__).resolve().parent / 'check_drawn_boil.py'
    try:
        r = subprocess.run([sys.executable, str(script), str(app), '--json'], capture_output=True, text=True, timeout=600)
        if r.returncode == 2:
            add('SKIP', 'A27', '沒有 castDrawnData.ts 逐格動作可量下半身閃動', '其他逐格格式（相撲猴、Static Shift castBigWin）照 B8 逐格看')
            return
        out = json.loads(r.stdout)
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        add('FAIL', 'A27', 'check_drawn_boil.py 跑不起來', str(error))
        return
    rows = out['clips']
    fails = [x for x in rows if x['status'] == 'FAIL']
    warns = [x for x in rows if x['status'] == 'WARN']
    fmt = lambda x: f"{x['who']}/{x['clip']} 平均 {x['mean']}%／最大 {x['max']}%"
    infos = [x for x in rows if x['status'] == 'INFO']
    note = f"；{len(infos)} 段在 design/drawn_boil_overrides.json 宣告為整身動作（逐格看，B8）" if infos else ''
    if fails:
        add('FAIL', 'A27', f'逐格動作下半身每張都在重畫（閃動）{len(fails)} 段',
            '；'.join(fmt(x) for x in fails[:8]) + '。修法：用骨架圖層重拼固定的身體、只取手繪的那隻手（new-games/tunnel-teller/review-1220-fix）')
    elif warns:
        add('WARN', 'A27', f'逐格動作下半身有些閃動 {len(warns)} 段', '；'.join(fmt(x) for x in warns[:8]) + note)
    else:
        if out.get('live'):
            add('PASS', 'A27', '沒有整張逐格圖：身體是骨架圖層，每格連續擺姿勢（castLive）', '；'.join(f"{x['who']} {x['clip']}" for x in rows))
            return
        meas = [x for x in rows if x['status'] == 'PASS']
        add('PASS', 'A27', '逐格動作下半身不閃動', f"{len(meas)} 段，最大平均 {max((x['mean'] for x in meas), default=0)}%" + note)


def check_bg_rim(app: Path) -> None:
    """A32 (Tunnel Teller v40 12-24): a background plate with a blank paper rim shows its edge at 16:9."""
    import subprocess
    import sys
    script = Path(__file__).resolve().parent / 'check_bg_rim.py'
    try:
        r = subprocess.run([sys.executable, str(script), str(app), '--json'], capture_output=True, text=True, timeout=300)
        if r.returncode == 2:
            add('SKIP', 'A32', '找不到整張的背景底圖', '人工看：背景四邊要滿版，不可露出紙邊或圓角')
            return
        rows = json.loads(r.stdout)['plates']
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        add('FAIL', 'A32', 'check_bg_rim.py 跑不起來', str(error))
        return
    bad = [x for x in rows if x['status'] == 'FAIL']
    if bad:
        add('FAIL', 'A32', f'背景底圖有空白紙邊 {len(bad)} 張', '；'.join(f"{x['file']}（{'、'.join(x['rim'])}）" for x in bad[:6]) + '。修法：外圈往外拉滿（new-games/tunnel-teller/art/2026-12-24-life/bleed_plates.py）或重畫成滿版')
    else:
        add('PASS', 'A32', '背景底圖四邊滿版', f'{len(rows)} 張')


def check_bg_blank(app: Path) -> None:
    """A38 (Here Be Snails v2 12-27, "Low quality assets" x2): the main game stood on an empty sheet of parchment."""
    import subprocess
    import sys
    script = Path(__file__).resolve().parent / 'check_bg_blank.py'
    try:
        r = subprocess.run([sys.executable, str(script), str(app), '--json'], capture_output=True, text=True, timeout=300)
        if r.returncode == 2:
            add('SKIP', 'A38', '找不到整張的背景底圖', '人工看：盤面兩側要有場景，不可以是一張空白的紙')
            return
        rows = json.loads(r.stdout)['plates']
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        add('FAIL', 'A38', 'check_bg_blank.py 跑不起來', str(error))
        return
    bare = [x for x in rows if x['status'] == 'WARN']
    if bare:
        add('WARN', 'A38', '背景底圖兩側大半沒有東西', '；'.join(f"{x['file']} 兩側 {x['blank']:.0%} 空白" for x in bare[:6]) + '。退件的那張 60%，過審的各款都在 33% 以下。打開遊戲看：真的是空白紙就重畫成有地面、有景的場景；景在別的圖層或本來就是柔和的實景，寫進 design/bg_blank_overrides.json（review-findings「Here Be Snails, 2026-12-27」）')
    else:
        add('PASS', 'A38', '背景是場景，不是空白紙', f'{len(rows)} 張')


def check_destroyed_sources(app: Path) -> None:
    """A39 (One Part Missing 12-28, Rap Sheet v38): a texture source destroyed while the game runs leaves an empty place in a Pixi 8.8.1
    BindGroup; the idle-texture sweep a minute later throws on it, the Ticker never asks for the next frame, autoplay goes on betting."""
    ends = re.compile(r"BitmapFont\.uninstall\(|\.destroy\(true\)|\.destroy\(\{[^}]*texture(?:Source)?: true|[sS]ource\.destroy\(|Assets\.unload\(")
    hits = sorted({str(f.relative_to(app)) for ext in ("*.ts", "*.svelte") for f in (app / "src").rglob(ext) if ends.search(_strip_comments(read(f)))})
    dist = app.parent.parent / "packages" / "pixi-svelte" / "dist"
    guarded = "bindGroupGuard" in read(dist / "createApp.svelte.js") and (dist / "bindGroupGuard.js").exists()
    if not hits:
        add("PASS", "A39", "遊戲中不銷毀圖源" + ("，也裝了空位防護" if guarded else ""))
    elif guarded:
        add("PASS", "A39", "會銷毀圖源，pixi-svelte/dist 有空位防護", "、".join(hits))
    else:
        add("WARN", "A39", "遊戲中會銷毀圖源，沒有空位防護：約一分鐘後畫面可能停住、自動轉照樣下注", "、".join(hits)
            + "。照 wp-lake packages/pixi-svelte/src/lib/bindGroupGuard.ts，在 createApp 載入，dist 也要同步；"
            "再用 LakeThing design/qa_tools/freeze.mjs 或自動轉 100 手量（_resourceId 錯誤、最長停格）")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("app", type=Path)
    ap.add_argument("--upload", type=Path)
    ap.add_argument("--source-names", default="")
    ap.add_argument("--palette", default="")
    ap.add_argument("--docs", type=Path, action="append", default=[])
    ap.add_argument("--quiet", action="store_true", help="不列 PASS")
    a = ap.parse_args()

    app = a.app.resolve()
    if not (app / "src").exists():
        print(f"不是 app 資料夾（沒有 src/）：{app}")
        return 2
    names = [n.strip() for n in a.source_names.split(",") if n.strip()]

    calls = [
        (check_build_chain, app),
        (check_ship, app),
        (check_assets_same_src, app),
        (check_hover, app),
        (check_review_tags, app, a.palette),
        (check_background_life, app),
        (check_on_twos_motion, app),
        (check_symbol_frames, app),
        (check_low_symbols, app),
        (check_interim, app),
        (check_minor_words, app, [d.resolve() for d in a.docs]),
        (check_source_names, app, a.upload.resolve() if a.upload else None, names),
        (check_social_guard, app),
        (check_km, app),
        (check_shared_drift, app),
        (check_cast_pending, app),
        (check_claude_cast_review, app),
        (check_swap_pose, app),
        (check_drawn_boil, app),
        (check_bg_rim, app),
        (check_bg_blank, app),
        (check_destroyed_sources, app),
        (check_currency_source, app),
        (check_win_decimals, app),
        (check_replay_card, app),
        (check_shortcut_guards, app),
        (check_code_drawn_source, app),
        (check_win_mark, app),
        (check_win_lines, app),
        (check_resting_controls, app),
        (check_replay_order, app),
        (check_held_space, app),
        (check_error_on_top, app),
        (check_card_waits, app),
        (check_rounds_panel_space, app),
        (check_bet_list_one_line, app),
        (check_lingui_compiler, app),
        (check_jurisdiction_social, app),
    ]
    up = a.upload.resolve() if a.upload else None
    if up is not None and up.exists():
        calls += [
            (check_upload_structure, up),
            (check_upload_contamination, up),
            (check_staged_is_current, app, up),
            (check_currency_staged, up),
            (check_shortcut_bundle, up),
            (check_held_space_bundle, up),
            (check_lingui_bundle, up),
            (check_code_drawn_package, up),
            (check_bundle_urls, up),
            (check_phone_memory, app, up),
            (check_motion_life, app, up),
            (check_bar_audit, app, up),
            (check_ui_feedback, app, up),
            (check_panel_style, app, up),
            (lambda u: check_rtp_in_frontend(u, check_math(u)), up),  # B6 needs B5's modes: one call, in order
            (check_store_art, up),
            (check_provider_logo, up),
            (check_audio_dupes, up),
            (check_audio_siblings, up),
            (check_bundle_size, up),
            (check_media_kit, up),
            (check_x_post, up),
            (check_readme, up),
        ]
    run_ordered(calls)
    if up is not None and not up.exists():
        add("FAIL", "B1", "upload 資料夾不存在", str(up))
    elif up is None:
        add("SKIP", "B", "沒給 --upload，略過上傳包檢查", "打包後再跑一次並加 --upload upload/<Game>")

    order = {"FAIL": 0, "WARN": 1, "INFO": 2, "SKIP": 3, "PASS": 4}
    count = {k: sum(1 for r in RESULTS if r[0] == k) for k in order}
    print(f"製程閘門 preflight：{app.name}" + (f"  ＋ {a.upload}" if a.upload else ""))
    print("  " + " · ".join(f"{count[k]} {k}" for k in order if count[k]))
    print()
    for level, cid, title, detail in sorted(RESULTS, key=lambda r: (order[r[0]], r[1])):
        if a.quiet and level == "PASS":
            continue
        print(f"  {level:<4} [{cid}] {title}")
        if detail and level != "PASS":
            print(f"         {detail}")
        elif detail:
            print(f"         {detail[:140]}")
    print()
    print(MANUAL)
    return 1 if count["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())
