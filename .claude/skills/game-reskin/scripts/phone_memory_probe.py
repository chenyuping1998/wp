#!/usr/bin/env python3
"""手機記憶體量測（house-rules H7；preflight B16 讀它的結果）。

    phone_memory_probe.py --frontend upload/<Game>/frontend --stub-from dist/<game>-playtest \
                          --out <app>/design/qa/phone-memory.json [--rules-key I] [--paytable-key P] [--intro-click]

2026-12-06 Engine live test：相撲猴 front v50 在 iPhone 12（iOS 18.6.2）一開遊戲規則就當掉。
Mac 上的 WebKit（Safari 同一套引擎）用 iPhone 12 的畫面（390×844、3 倍）跑「上傳包本身」，
量網頁行程的實體記憶體（footprint）：閒置、開規則、開賠率表。v50＝閒置 1,353 MB、開規則 1,507 MB；
已上線的 Bounty Blade＝1,144／1,361；Pickle Panic＝1,014／1,111。

做法：把上傳包 frontend 複製到暫存資料夾，從 --stub-from 的試玩版帶 stub-data.js／stub.js 進來（不碰上傳包），
本機開伺服器，WKWebView 載入 → 等 25 秒 → 空白鍵過開場卡 → 量閒置 → Shift+規則鍵開規則（量 2／4／6 秒取最高）→ Esc
→ Shift+賠率表鍵（同上）→ Esc → 轉一手 → 逼 GPU 掉線再還原（iPhone 切到背景會這樣）。每一步截圖存到 <out>_shots/。
結果連同上傳包的檔案指紋寫進 --out，preflight B16 比對指紋＝量的是這一包。截圖要有人打開看過（數字過了不代表畫面對）。

這是 Mac 上的代用量測，不是 iPhone：iOS 的上限與分程序方式不同，數字只拿來和已知會當／不會當的版本比。
預算（B16）：BUDGET 看「強制回收 JS 垃圾之後」的數字（閒置／開面板／玩三手／玩後開規則），判定在 evaluate()，
preflight 用同一支重判；原始峰值超過 RAW_WARN_MB 只 WARN。

視窗會在螢幕上出現約 85 秒（隱藏視窗會被節流，量不準）。不要同時跑兩個（house rule：吃記憶體的工作不並行）。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
SWIFT = HERE / "phone_memory" / "wkmem.swift"
BIN = Path.home() / ".cache" / "phone_memory" / "wkmem"
STOCK_BIN = BIN
# 預算（MB，WebContent＋GPU 行程）。閘門看「回收垃圾之後」（live）：同一包、同樣的三手，原始數字兩次可以差 300 MB
# （上一手留下的 JS 垃圾什麼時候被回收），回收後才穩。原始峰值只提醒（WARN）。
# 12-06 校準（相撲猴，同樣三手，回收後）：v50（iPhone 12 開規則會當）閒置 1357／規則 1452／賠率表 1398／玩三手 1540／
# 玩後開規則 1549；v51（修好）996／1088／1098／1199／1212。預算取兩者中間。細節 design/qa/memory_1206/README.md。
BUDGET = {"idle_mb": 1150, "panel_mb": 1250, "play_mb": 1350, "play_panel_mb": 1350}
RAW_WARN_MB = 1450
BUDGET_IDLE_MB, BUDGET_PANEL_MB = BUDGET["idle_mb"], BUDGET["panel_mb"]

CHECKS = (("idle_mb", "閒置", "idle_mb"), ("rules_mb", "開規則", "panel_mb"), ("paytable_mb", "開賠率表", "panel_mb"),
          ("play_mb", "玩三手後", "play_mb"), ("play_rules_mb", "玩三手後開規則", "play_panel_mb"))


def evaluate(r: dict) -> list[str]:
    """量測紀錄 → 問題清單（空＝PASS）。preflight B16 也呼叫這支，改預算會重新判舊紀錄。"""
    problems: list[str] = []
    live = r.get("live") or {}
    for key, name, budget in CHECKS:
        v = live.get(key)
        if v is None or v <= 0:
            problems.append(f"{name}（回收後）沒量到（舊版量測工具的紀錄？重跑 phone_memory_probe.py）")
        elif v > BUDGET[budget]:
            problems.append(f"{name} {v:.0f} MB > {BUDGET[budget]}（回收垃圾後）")
    for key, name in (("rules_opened", "規則"), ("paytable_opened", "賠率表"), ("play_rules_opened", "玩三手後的規則")):
        if not r.get(key):
            problems.append(f"{name}面板沒打開（量的不是打開的狀態；檢查 --rules-key／--paytable-key）")
    problems += r.get("context_restore", {}).get("problems", [])
    return problems


def warnings(r: dict) -> list[str]:
    """原始峰值（含還沒回收的垃圾）超過 RAW_WARN_MB：不擋，但要說明。"""
    return [f"{name}原始峰值 {r[key]:.0f} MB > {RAW_WARN_MB}" for key, name, _ in CHECKS
            if isinstance(r.get(key), (int, float)) and r[key] > RAW_WARN_MB]


def tree_hash(root: Path) -> str:
    """上傳包 frontend 的指紋（preflight B16 用同一個函式比對）。略過 .DS_Store 等點檔：Finder 打開資料夾不算換包。"""
    h = hashlib.sha256()
    files = (p for p in root.rglob("*") if p.is_file() and not any(part.startswith(".") for part in p.relative_to(root).parts))
    for f in sorted(files):
        h.update(str(f.relative_to(root)).encode())
        h.update(hashlib.sha256(f.read_bytes()).digest())
    return h.hexdigest()


def ensure_binary() -> Path:
    if BIN.exists() and BIN.stat().st_mtime >= SWIFT.stat().st_mtime:
        return BIN
    BIN.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["swiftc", "-O", str(SWIFT), "-o", str(BIN)], check=True)
    return BIN


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):  # noqa: D401
        pass


class Server(ThreadingHTTPServer):
    request_queue_size = 256


def serve(root: Path) -> tuple[Server, int]:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    srv = Server(("127.0.0.1", port), partial(Quiet, directory=str(root)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, port


SHOT_NAMES = ("1_idle", "2_rules", "3_paytable", "4_after_3_spins", "5_after_context_restore")
COUNT_JS = "JSON.stringify({nodes: document.getElementsByTagName('*').length, popups: document.querySelectorAll('.pop-up-wrap').length})"

# 記下網頁的 console.error 與載入次數（只改暫存複本，不碰上傳包）：GPU 掉線還原後不可報錯、不可一直重新整理。
# 亂數固定：同一包每次轉出一樣的畫面效果（局由 FORCE_JS 指定）。
CAPTURE_TAG = ("<script>(function(){var s=20261206;Math.random=function(){s|=0;s=s+0x6D2B79F5|0;var t=Math.imul(s^s>>>15,1|s);"
               "t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}})();</script>"
               "<script>window.__ERRS__=[];(function(){var e=console.error;console.error=function(){try{window.__ERRS__.push("
               "[].map.call(arguments,function(a){return a&&a.stack?String(a.stack):String(a)}).join(' ').slice(0,400))}catch(_){}"
               "return e.apply(console,arguments)};"
               # 12-09: an uncaught error or a rejected promise never reaches console.error (Pickle Panic sat on the
               # studio splash in WebKit with errs 0); both are recorded too
               "window.addEventListener('error',function(ev){try{window.__ERRS__.push('uncaught '+String(ev.message)+' @'+ev.filename+':'+ev.lineno+':'+ev.colno+' '+String(ev.error&&ev.error.stack||'').slice(0,300))}catch(_){}});"
               "window.addEventListener('unhandledrejection',function(ev){try{var r=ev.reason;window.__ERRS__.push('rejection '+String(r&&r.stack||r).slice(0,400))}catch(_){}});"
               "try{sessionStorage.__loads=(+sessionStorage.__loads||0)+1}catch(_){}})();</script>")

STATE_JS = ("JSON.stringify((function(){var a=window.__PIXI_APP__,r=a&&a.renderer,gl=r&&r.gl;"
            "return {pixi:!!a,renderer:r?(r.name||r.type):null,lost:gl?gl.isContextLost():null,res:r?r.resolution:null,"
            "canvas:a?[a.canvas.width,a.canvas.height]:null,css:[innerWidth,innerHeight],"
            "released:window.__TEXTURE_MEMORY__?window.__TEXTURE_MEMORY__.releasedStats():null,"
            "errs:(window.__ERRS__||[]).length,lastErrs:(window.__ERRS__||[]).slice(-4),loads:+(sessionStorage.__loads||0),"
            "tex:(function(){var o={},re=/\\.(png|webp|jpe?g|avif)(?:[?#].*)?$/i,l=r&&r.texture&&r.texture.managedTextures||[];"
            "for(var i=0;i<l.length;i++){var x=l[i],res=x.resource,k=(res&&res.constructor?res.constructor.name:'none')+"
            "(x.label&&re.test(x.label)?'|url':'|other')+(res&&res.width===1&&res.height===1?'|standin':'');"
            "o[k]=o[k]||{n:0,mb:0};o[k].n++;o[k].mb+=x.pixelWidth*x.pixelHeight*4/1e6}"
            "for(var k in o)o[k].mb=Math.round(o[k].mb);return o})()}})())")

# 每一手指定同一個主遊戲局（試玩 stub 的 __stub.force；抽法只看池子長度，不看亂數），新舊兩版才比得起來：
# 12-06 隨機抽局時有一次轉到特色，配樂多解碼 68 MB，看起來像新版變差。
def force_js(fraction: float) -> str:
    return ("(function(){var d=window.__STUB_DATA__,s=window.__stub,p=d&&d.BASE&&d.BASE.pool;"
            "if(!s||!s.force||!p||!p.length)return 'random';var id=p[Math.floor(p.length*%s)];s.force(id);return 'book '+id})()" % fraction)


# iPhone 切到背景再回來會掉 WebGL；pixi 的 forceContextLoss 會掉線後自動還原（12-06 相撲猴：圖放掉之後要能從網址重載）
LOSE_JS = ("(function(){var r=window.__PIXI_APP__&&window.__PIXI_APP__.renderer;"
           "if(r&&r.context&&r.context.forceContextLoss){r.context.forceContextLoss();return 'lost'}return 'no-webgl'})()")


# 開場卡要點一下才關的遊戲（--intro-click）：點畫面中央那個 HTML 元素；點到的是畫布（開場卡已經關了）就不點
CENTER_CLICK_JS = ("(function(){var e=document.elementFromPoint(innerWidth/2,innerHeight/2);"
                   "if(!e||e.tagName==='CANVAS')return 'canvas';e.click();return 'clicked '+(e.className||e.tagName)})()")


def timeline(rules_key: str, paytable_key: str, shots: Path, intro_click: bool = False) -> list[dict]:
    key_codes = {"I": 34, "G": 5, "P": 35}
    rules = {"key": rules_key, "code": key_codes.get(rules_key, 34), "shift": True}
    snap = lambda name: str(shots / f"{name}.png")  # noqa: E731
    s: list[dict] = [
        {"at": 25, "label": "space", "key": " ", "code": 49},
        # 2026-12-07 Hairpin Heat：開場卡只認點擊，空白鍵關不掉，五張截圖都停在開場頁（v12 基準那次也是）
        *([{"at": 25.5, "label": "intro-click", "js": CENTER_CLICK_JS},
           {"at": 28, "label": "intro-click-2", "js": CENTER_CLICK_JS}] if intro_click else []),
        {"at": 33, "label": "idle-1"},
        {"at": 36, "label": "idle-2", "js": COUNT_JS, "sample": True},
        {"at": 36.2, "label": "idle-gc", "gc": True},
        {"at": 36.5, "label": "snap-idle", "snap": snap(SHOT_NAMES[0])},
        {"at": 37, "label": "open-rules", **rules},
        {"at": 39, "label": "rules-2s", "js": COUNT_JS, "sample": True},
        {"at": 41, "label": "rules-4s"},
        {"at": 43, "label": "rules-6s"},
        {"at": 43.2, "label": "rules-gc", "gc": True},
        {"at": 43.5, "label": "snap-rules", "snap": snap(SHOT_NAMES[1])},
        {"at": 44, "label": "close-rules", "key": "\u001b", "code": 53},
        {"at": 49, "label": "closed-1"},
        {"at": 50, "label": "open-paytable", "key": paytable_key, "code": key_codes.get(paytable_key, 35), "shift": True},
        {"at": 52, "label": "paytable-2s", "js": COUNT_JS, "sample": True},
        {"at": 54, "label": "paytable-4s"},
        {"at": 56, "label": "paytable-6s"},
        {"at": 56.2, "label": "paytable-gc", "gc": True},
        {"at": 56.5, "label": "snap-paytable", "snap": snap(SHOT_NAMES[2])},
        {"at": 57, "label": "close-paytable", "key": "\u001b", "code": 53},
        {"at": 62, "label": "closed-2"},
        # 玩幾手再開規則（Engine 很可能是這樣當的）：新出現的圖會上 GPU，放圖要跟得上
        {"at": 62.5, "label": "force-1", "js": force_js(0.37), "sample": True},
        {"at": 63, "label": "spin-1", "key": " ", "code": 49},
        {"at": 71.5, "label": "force-2", "js": force_js(0.61), "sample": True},
        {"at": 72, "label": "spin-2", "key": " ", "code": 49},
        {"at": 80.5, "label": "force-3", "js": force_js(0.83), "sample": True},
        {"at": 81, "label": "spin-3", "key": " ", "code": 49},
        {"at": 90, "label": "play", "js": STATE_JS, "sample": True},
        {"at": 90.2, "label": "play-gc", "gc": True},
        {"at": 90.5, "label": "snap-play", "snap": snap(SHOT_NAMES[3])},
        {"at": 91, "label": "open-play-rules", **rules},
        {"at": 93, "label": "playrules-2s", "js": COUNT_JS, "sample": True},
        {"at": 95, "label": "playrules-4s"},
        {"at": 97, "label": "playrules-6s"},
        {"at": 97.2, "label": "playrules-gc", "gc": True},
        {"at": 98, "label": "close-play-rules", "key": "\u001b", "code": 53},
        # iPhone 切到背景再回來會掉 WebGL：放掉的圖要能從網址重載，不可空白、不可一直重新整理
        {"at": 103, "label": "before-loss", "js": STATE_JS, "sample": True},
        {"at": 104, "label": "lose-context", "js": LOSE_JS, "sample": True},
        {"at": 112, "label": "after-restore", "js": STATE_JS, "sample": True},
        {"at": 112.5, "label": "snap-restore", "snap": snap(SHOT_NAMES[4])},
    ]
    return s


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--frontend", type=Path, required=True, help="upload/<Game>/frontend")
    ap.add_argument("--stub-from", type=Path, required=True, help="試玩版資料夾（有 stub-data.js、stub.js）")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--rules-key", default="I")
    ap.add_argument("--intro-click", action="store_true",
                    help="開場卡要點一下才關（空白鍵關不掉）的遊戲：25.5／28 秒在畫面中央點一下（賽車 12-07）")
    ap.add_argument("--paytable-key", default="P")
    ap.add_argument("--query", default="rgs_url=stub.local&sessionID=playtest&lang=en&currency=USD")
    ap.add_argument("--shots", type=Path, help="截圖資料夾（預設 --out 旁邊的 <名稱>_shots/）")
    a = ap.parse_args()
    # 12-09: with the Mac's screen locked WebKit never gets past the studio splash (every game, Sumo v51 included, read
    # ~500 MB with 1 texture and "rules panel not opened"): no measurement is better than a wrong FAIL in --out
    # (a wrapper that swaps BIN for a host with occlusion detection off — new-games/yacht-party/qa/tools/
    # locked-screen-probe/probe_occ.py, tooling-pitfalls.md — is how to measure with the screen locked)
    lock = subprocess.run(["ioreg", "-n", "Root", "-d1"], capture_output=True, text=True).stdout
    if '"IOConsoleLocked" = Yes' in lock and BIN == STOCK_BIN:
        print("螢幕鎖住了：WebKit 在鎖屏下不會把遊戲跑起來（停在開場畫面），量出來的數字無效。解鎖後再跑，"
              "或用 new-games/yacht-party/qa/tools/locked-screen-probe/probe_occ.py（先校準）；--out 沒有寫入。")
        return 3
    shots = (a.shots or a.out.with_name(a.out.stem + "_shots")).resolve()
    shots.mkdir(parents=True, exist_ok=True)
    for name in SHOT_NAMES:
        (shots / f"{name}.png").unlink(missing_ok=True)

    fe = a.frontend.resolve()
    if not (fe / "index.html").exists():
        print(f"不是前端資料夾：{fe}")
        return 2
    stub = a.stub_from.resolve()
    for n in ("stub-data.js", "stub.js"):
        if not (stub / n).exists():
            print(f"{stub} 沒有 {n}")
            return 2

    binary = ensure_binary()
    work = Path(tempfile.mkdtemp(prefix="phone-memory-"))
    try:
        site = work / "site"
        shutil.copytree(fe, site)
        for n in ("stub-data.js", "stub.js"):
            shutil.copyfile(stub / n, site / n)
        html = (site / "index.html").read_text(encoding="utf-8")
        tag = CAPTURE_TAG + '<script src="./stub-data.js"></script><script src="./stub.js"></script>'
        html = html.replace("<head>", "<head>" + tag, 1) if "<head>" in html else tag + html
        (site / "index.html").write_text(html, encoding="utf-8")

        steps = work / "steps.json"
        steps.write_text(json.dumps(timeline(a.rules_key.upper(), a.paytable_key.upper(), shots, a.intro_click)))
        raw = work / "raw.json"
        srv, port = serve(site)
        try:
            url = f"http://127.0.0.1:{port}/?{a.query}"
            subprocess.run([str(binary), url, "390", "844", "3", str(steps), str(raw)], check=True, timeout=360)
        finally:
            srv.shutdown()
        rows = json.loads(raw.read_text())
    finally:
        shutil.rmtree(work, ignore_errors=True)

    def peak(*labels: str) -> float:
        vals = [r["webContentMB"] + r.get("gpuMB", 0) for r in rows if r["label"] in labels]
        return max(vals) if vals else -1

    def opened(label: str, base_nodes: int) -> bool:
        for r in rows:
            if r["label"] == label and isinstance(r.get("js"), str):
                return json.loads(r["js"]).get("nodes", 0) > base_nodes + 40
        return False

    def js_of(label: str) -> dict:
        for r in rows:
            if r["label"] == label and isinstance(r.get("js"), str):
                try:
                    return json.loads(r["js"])
                except ValueError:
                    return {}
        return {}

    idle_js = js_of("idle-2") or {"nodes": 0}
    spin, restore = js_of("before-loss"), js_of("after-restore")
    lose = next((r.get("js") for r in rows if r["label"] == "lose-context"), None)
    restore_problems: list[str] = []
    if lose == "lost":
        if restore.get("lost") is not False:
            restore_problems.append("GPU 掉線後沒有還原")
        if restore.get("loads", 1) != 1:
            restore_problems.append(f"頁面重新載入了 {restore.get('loads')} 次")
        if restore.get("errs", 0) > spin.get("errs", 0):
            restore_problems.append("還原後有新的 console.error：" + " | ".join(restore.get("lastErrs", []))[:300])
    canvas, css, res = restore.get("canvas") or spin.get("canvas"), spin.get("css"), spin.get("res")
    if canvas and css and res and (abs(canvas[0] - css[0] * res) > 2 or abs(canvas[1] - css[1] * res) > 2):
        restore_problems.append(f"畫布 {canvas} ≠ 視窗 {css} × 解析度 {res}")
    result = {
        "tool": "game-reskin/scripts/phone_memory_probe.py",
        "intro_click": bool(a.intro_click),
        "measured_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "device": "WKWebView 390x844 @3x (iPhone 12 viewport) on " + subprocess.run(["sw_vers", "-productVersion"], capture_output=True, text=True).stdout.strip(),
        "frontend": str(fe),
        "frontend_tree_sha256": tree_hash(fe),
        "idle_mb": peak("idle-1", "idle-2"),
        "rules_mb": peak("rules-2s", "rules-4s", "rules-6s"),
        "paytable_mb": peak("paytable-2s", "paytable-4s", "paytable-6s"),
        "play_mb": peak("play"),
        "play_rules_mb": peak("playrules-2s", "playrules-4s", "playrules-6s"),
        "rules_opened": opened("rules-2s", idle_js.get("nodes", 0)),
        "paytable_opened": opened("paytable-2s", idle_js.get("nodes", 0)),
        "play_rules_opened": opened("playrules-2s", idle_js.get("nodes", 0)),
        # after a forced JS garbage collection: what the page really holds (stable between runs; the gate uses these)
        "live": {"idle_mb": peak("idle-gc"), "rules_mb": peak("rules-gc"), "paytable_mb": peak("paytable-gc"),
                 "play_mb": peak("play-gc"), "play_rules_mb": peak("playrules-gc")},
        "budget": dict(BUDGET),
        "books": [r.get("js") for r in rows if r["label"].startswith("force-")],
        "context_restore": {"tested": lose == "lost", "after_spin": spin, "after_restore": restore, "problems": restore_problems},
        "shots": [str(shots / f"{n}.png") for n in SHOT_NAMES if (shots / f"{n}.png").exists()],
        "samples": rows,
    }
    problems = evaluate(result)
    ok = not problems
    result["pass"] = ok
    result["problems"] = problems
    result["warnings"] = warnings(result)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(result, indent=1, ensure_ascii=False))
    live = result["live"]
    print(f"回收後：閒置 {live['idle_mb']:.0f} · 規則 {live['rules_mb']:.0f} · 賠率表 {live['paytable_mb']:.0f}"
          f" · 玩三手 {live['play_mb']:.0f} · 玩後開規則 {live['play_rules_mb']:.0f} MB"
          f"（預算 {BUDGET['idle_mb']}/{BUDGET['panel_mb']}/{BUDGET['panel_mb']}/{BUDGET['play_mb']}/{BUDGET['play_panel_mb']}）"
          f" → {'PASS' if ok else 'FAIL：' + '；'.join(problems)}")
    print(f"原始峰值：閒置 {result['idle_mb']:.0f} · 規則 {result['rules_mb']:.0f} · 賠率表 {result['paytable_mb']:.0f}"
          f" · 玩三手 {result['play_mb']:.0f} · 玩後開規則 {result['play_rules_mb']:.0f} MB"
          + ("" if not result["warnings"] else "（WARN：" + "；".join(result["warnings"]) + "）"))
    print("GPU 掉線還原：" + ("沒測（不是 WebGL 或沒有 __PIXI_APP__）" if lose != "lost" else
                             ("OK" if not restore_problems else "；".join(restore_problems))))
    print(f"截圖 {len(result['shots'])} 張在 {shots}（一定要打開看：開場、規則、賠率表、轉完一手、掉線還原後，圖不可空白、不可缺塊）")
    print(f"寫入 {a.out}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
