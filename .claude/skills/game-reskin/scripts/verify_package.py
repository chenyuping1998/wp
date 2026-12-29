#!/usr/bin/env python3
"""一鍵驗包：打包後的機械閘門一條指令跑完（2026-12-14，Stone「整體要加速、品質要不變」）。

    verify_package.py <app> --upload upload/<Game> [--stub dist/<game>-playtest] [--ship]
                      [--source-names Old1,Old2] [--phone-args=--intro-click] [--bar-args=--no-buy]
                      [--ui-steps <app>/design/ui_shots.json] [--force] [--only phone,bar,feedback,ui,motion,preflight(,matrix)] [--no-notify]

依序、一次一個（8 GB Mac：吃記憶體的不並行）：
  0. --ship：跑 <app>/design/ship.sh。數學檔與試玩資料產生程式都沒變、試玩資料檔也是上次產生的那份 → 自動帶
     SKIP_STUB=1；數學檔與數學複驗程式都沒變、上次複驗過 → 自動帶 SKIP_MATH_CHECKS=1（取代手動設，手動設會設錯）。
  1. 手機記憶體  phone_memory_probe.py → <app>/design/qa/phone-memory.json（B16）
  2. 下注列字級  bar_audit.mjs         → <app>/design/qa/bar-audit.json（B17）
  2b. 按鈕反應   ui_feedback.py        → <app>/design/qa/ui-feedback.json（B23：turbo 換色、加減鈕聽得到、BUY 牌面色）
  3. 打包版截圖  package_ui_shots.mjs  → <app>/design/qa/verify/ui_shots/（D9）
  3a. 人物動作與背景動態 motion_life.py → <app>/design/qa/motion-life.json（B22；要有 <app>/design/motion_boxes.json）
  3b. 選用（--only 加上 matrix 才跑，預設不跑）：驗收矩陣實機錄影 play_matrix.mjs → <app>/design/qa/verify/matrix/
      （計畫 <app>/design/play_matrix.json，沒有就用通用預設；12-15 加入，見 packaging.md §7c）
  4. preflight.py（每次都跑）
  5. 截圖拼成原尺寸總覽 → <app>/design/qa/verify/sheets/；總表 <app>/design/qa/verify/SUMMARY.md；Mac 通知

「沒變就不重量」：1–3 的結果記在 <app>/design/qa/verify/stamps.json，鍵＝上傳包指紋（和 B16／B17 同一個 tree_hash）
＋量測程式本身的指紋＋參數＋試玩資料指紋。全部相同、結果檔也還是那一份才沿用；量測程式改版就作廢重量
（Stone 12-14 選「作廢重量」）。不是這支跑出來的結果（沒有 stamp）一律重量。--force 全部重量。

node 一律 arch -arm64 跑（anaconda python3 是 x86_64，不加的話 Chrome 被 Rosetta 轉譯、畫不出來＝假 FAIL）。
開瀏覽器的步驟真的要重跑時，先等別的工作階段的無頭 Chrome／手機探測跑完（最多 20 分鐘；同時跑會互相拖慢），並清掉
該步上次的截圖。下注列／打包版截圖有整張同一色的（沒畫出來）、或量測途中上傳包被改過 → 不記指紋、整輪 FAIL。

工具、門檻、JSON 格式都不改：這支只是照順序叫原本那幾支。它不取代要人看的閘門：總表最後列出要打開看的總覽圖，
以及 preflight 的「只能人工看」清單。背景跑（Claude Code 用 run_in_background），結束有 Mac 通知，不要前景輪詢。

per-game 參數可以寫在 <app>/design/verify.json（{"stub": "...", "phone_args": "--intro-click", "bar_args": "",
"ui_steps": "design/ui_shots.json", "source_names": "A,B"}），命令列優先。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shlex
import signal
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path("/Users/stone/stake-engine")
PY = "/Applications/anaconda3/bin/python3"
sys.path.insert(0, str(HERE))
from phone_memory_probe import tree_hash  # noqa: E402  (B16／B17 用的同一個指紋)
import contact_sheet  # noqa: E402


def sha_files(paths) -> str:
    h = hashlib.sha256()
    for p in sorted(Path(x) for x in paths):
        if p.is_file():
            h.update(p.name.encode())
            h.update(hashlib.sha256(p.read_bytes()).digest())
        else:
            h.update(f"missing:{p}".encode())
    return h.hexdigest()


def sha_tree(d: Path) -> str | None:
    return tree_hash(d) if d.is_dir() else None


def ship_vars(ship: Path) -> dict[str, str]:
    """ship.sh 開頭的簡單變數（ROOT=…、GAME=…、PLAYTEST=$ROOT/dist/…），展開 $X／${X}。"""
    env: dict[str, str] = {}
    for line in ship.read_text(encoding="utf-8", errors="replace").splitlines():
        m = re.match(r"^([A-Z_][A-Z0-9_]*)=([^\s;#]+)", line)
        if not m or m.group(1) in env:
            continue
        val = m.group(2).strip("'\"")
        for _ in range(4):
            val = re.sub(r"\$\{?([A-Z_][A-Z0-9_]*)\}?", lambda k: env.get(k.group(1), k.group(0)), val)
        env[m.group(1)] = val
    return env


def math_source(ship: Path, env: dict[str, str]) -> Path | None:
    """ship.sh 從哪裡複製數學檔（math-sdk/games/<game>/library/publish_files）；找不到就不自動跳過。"""
    text = ship.read_text(encoding="utf-8", errors="replace")
    for m in re.finditer(r"(\$\{?ROOT\}?|/Users/stone/stake-engine)/math-sdk/games/([^/\s\"']+)/library/publish_files", text):
        game = re.sub(r"\$\{?([A-Z_][A-Z0-9_]*)\}?", lambda k: env.get(k.group(1), k.group(0)), m.group(2))
        if "$" not in game:
            return ROOT / "math-sdk" / "games" / game / "library" / "publish_files"
    if "MATH" in env and env["MATH"].endswith("publish_files"):
        return Path(env["MATH"])
    if "MATH" in env and re.search(r"\$\{?MATH\}?/library/publish_files", text) and "$" not in env["MATH"]:
        return Path(env["MATH"]) / "library" / "publish_files"  # Hairpin: MATH=$ROOT/math-sdk/games/$GAME
    return None


def playtest_dir(env: dict[str, str]) -> str | None:
    """試玩殼資料夾：PLAYTEST=…，或任何值是 …-playtest 的變數（Static Shift 用 P=）。"""
    if env.get("PLAYTEST"):
        return env["PLAYTEST"]
    return next((v for v in env.values() if v.rstrip("/").endswith("-playtest") and "$" not in v), None)


# 一步超過這麼久沒有任何輸出就當它卡死（12-25：bar_audit 和 Chrome 的連線斷掉後一直等，占著瀏覽器鎖 6 小時，別款排不進來）。
# 有些工具到結束才印字，所以訂得比最慢的一步還長；用 monotonic，電腦睡著的時間不算。
STALL = float(os.environ.get("VERIFY_STALL_SECS", "2400"))


def kill_tree(pid: int) -> None:
    """停掉這支和它開的所有子程序（量測程式被強制結束時不會自己關 Chrome）。只看父子關係，不碰別人的程序。"""
    kids: dict[int, list[int]] = {}
    for line in subprocess.run(["ps", "-axo", "pid=,ppid="], capture_output=True, text=True).stdout.splitlines():
        c, pp = map(int, line.split())
        kids.setdefault(pp, []).append(c)
    todo, tree = [pid], []
    while todo:
        x = todo.pop()
        tree.append(x)
        todo += kids.get(x, [])
    for x in tree:
        try:
            os.kill(x, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass


class Run:
    def __init__(self, app: Path, out: Path):
        self.app, self.out = app, out
        self.stamp_path = out / "stamps.json"
        try:
            self.stamps = json.loads(self.stamp_path.read_text())
        except (OSError, ValueError):
            self.stamps = {}
        self.rows: list[dict] = []
        self.notes: list[str] = []
        self.failed = False

    def save(self):
        self.stamp_path.write_text(json.dumps(self.stamps, ensure_ascii=False, indent=1))

    def step(self, name: str, title: str, cmd: list[str], key: dict | None, result: Path | None,
             force: bool, env: dict | None = None, log: Path | None = None, ok_codes=(0,),
             before=None, check=None) -> int:
        """跑一步（或沿用）。key 全同、結果檔指紋也同才沿用。回傳 exit code（沿用＝上次的）。
        before()：真的要重跑才叫（等別的瀏覽器）；check()：跑完回傳問題清單，有問題就不記指紋、整輪算 FAIL。"""
        prev = self.stamps.get(name)
        if (key is not None and not force and prev and prev.get("key") == key and prev.get("code") in ok_codes
                and result is not None and result.exists()
                and prev.get("result_sha") == hashlib.sha256(result.read_bytes()).hexdigest()):
            self.rows.append({"step": title, "how": f"沿用 {prev.get('at')} 的結果（包、量測程式、參數都沒變）",
                              "code": prev["code"], "secs": 0})
            print(f"==> {title}：沿用 {prev.get('at')} 的結果", flush=True)
            return prev["code"]
        if before:
            before()
        cmd = native(cmd)
        print(f"==> {title}：{' '.join(shlex.quote(c) for c in cmd)}", flush=True)
        t0 = time.time()
        with (open(log, "w") if log else open(os.devnull, "w")) as lf:
            p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                 env={**os.environ, **(env or {})}, cwd=str(self.app))
            tail: list[str] = []
            last, done, stalled = [time.monotonic()], threading.Event(), []

            def watch():
                while not done.wait(min(5, STALL / 4)):
                    if time.monotonic() - last[0] > STALL:
                        stalled.append(True)
                        kill_tree(p.pid)
                        return

            threading.Thread(target=watch, daemon=True).start()
            for line in p.stdout:
                last[0] = time.monotonic()
                lf.write(line)
                tail = (tail + [line.rstrip()])[-8:]
            code = p.wait()
            done.set()
            if stalled:
                code = 124
                tail.append(f"卡死：{STALL / 60:g} 分鐘沒有任何輸出，已停掉這一步和它開的瀏覽器")
                lf.write(tail[-1] + "\n")
                self.notes.append(f"{title}：{tail[-1]}；結果不算數，單獨重跑（`--only` 這一步 `--force`）")
        secs = round(time.time() - t0)
        print("\n".join("   " + t for t in tail), flush=True)
        self.rows.append({"step": title, "how": f"重跑 {secs} 秒" + (f"，紀錄 {log}" if log else ""),
                          "code": code, "secs": secs, "tail": tail})
        problems = check() if check else []
        if problems:
            self.notes += [f"{title}：{p}" for p in problems]
            self.rows[-1]["blank"] = True
        if code not in ok_codes or problems:
            self.failed = True
        if key is not None and result is not None and result.exists() and not problems and not stalled:
            self.stamps[name] = {"key": key, "code": code, "at": datetime.now().strftime("%m-%d %H:%M"),
                                 "result_sha": hashlib.sha256(result.read_bytes()).hexdigest()}
        elif key is not None:
            self.stamps.pop(name, None)
        self.save()
        return code


def _arm64_host() -> bool:
    r = subprocess.run(["sysctl", "-n", "hw.optional.arm64"], capture_output=True, text=True)
    return r.stdout.strip() == "1"


ARM64_HOST = _arm64_host()


def native(cmd: list[str]) -> list[str]:
    """node 一律原生 arm64 跑。anaconda 的 python3 是 x86_64（M2 上靠 Rosetta）：它叫的 node 會跟著變 x64，node 開的
    Chrome 也在轉譯下跑，遊戲 14 秒內畫不出來。12-14 實測同一包、單獨跑：shell 叫 44 秒 PASS；從這支叫 170–185 秒、
    整頁黑或停在開場卡、全部 FAIL，打包版截圖掛在 "Not attached to an active page"；加 arch -arm64 就正常。
    ship.sh 也一樣（從這支叫的 zsh 裡 node 是 x64）：shell 腳本也用 arm64 跑，跟從終端機叫一模一樣；腳本裡叫的
    anaconda python 只有 x86_64，照樣在 Rosetta 下跑。"""
    native_ok = {"node", "zsh", "/bin/zsh", "bash", "/bin/bash"}
    return ["arch", "-arm64", *cmd] if ARM64_HOST and cmd and cmd[0] in native_ok else cmd


BROWSER_JOBS = re.compile(r"Google Chrome --headless|phone_memory_probe\.py|wkmem")


STALE_SECS = 3600  # 有紀錄最長的一步是矩陣錄影 935 秒；開了超過一小時的無頭瀏覽器＝驅動它的工具卡死了，不是在量


def _etime_secs(s: str) -> int:
    """ps 的 etime（[[dd-]hh:]mm:ss）→ 秒。"""
    days, _, rest = s.rpartition("-")
    parts = [int(x) for x in rest.split(":")]
    while len(parts) < 3:
        parts.insert(0, 0)
    return (int(days) if days else 0) * 86400 + parts[0] * 3600 + parts[1] * 60 + parts[2]


def other_browser_jobs(include_stale: bool = False) -> dict[int, str]:
    """別的工作階段正在跑的無頭瀏覽器量測（自己的子程序不算）→ {pid: 說明}。
    卡死的不算（12-20）：父程序是 1 的孤兒，或開了超過 STALE_SECS 的（Hard Time 的 pkg_audit.mjs 卡了 8 小時，
    父 shell 還活著所以不是孤兒，每一步都為它等滿 20 分鐘：Hairpin 12-17 一輪 65 分鐘裡 60 分鐘在等，
    Tan Lines 12-20 一步 30 秒的截圖等了 20 分鐘）。不能用 CPU 判斷：卡住的那頁遊戲還在畫，CPU 一直有 25%。
    include_stale=True 只回傳卡死的那些（給總表列出來）。"""
    rows = subprocess.run(["ps", "-Ao", "pid=,ppid=,etime=,command="], capture_output=True, text=True).stdout.splitlines()
    procs = {}
    for r in rows:
        parts = r.split(None, 3)
        if len(parts) == 4 and parts[0].isdigit() and parts[1].isdigit():
            try:
                procs[int(parts[0])] = (int(parts[1]), parts[3], _etime_secs(parts[2]))
            except ValueError:
                continue
    mine = os.getpid()

    def descends_from_me(pid: int) -> bool:
        seen = set()
        while pid in procs and pid not in seen:
            if pid == mine:
                return True
            seen.add(pid)
            pid = procs[pid][0]
        return False

    def launcher(pid: int) -> str:
        ppid = procs[pid][0]
        return procs[ppid][1][:90] if ppid in procs and ppid != 1 else "（孤兒）"

    out: dict[int, str] = {}
    for pid, (ppid, cmd, age) in procs.items():
        if not BROWSER_JOBS.search(cmd) or descends_from_me(pid):
            continue
        stale = (ppid == 1 and "--headless" in cmd) or age >= STALE_SECS
        if stale == include_stale:
            out[pid] = f"pid {pid}，開了 {age // 60} 分鐘，由 {launcher(pid)} 開的" if stale else cmd[:120]
    return out


LOCK = Path.home() / ".cache" / "stake-verify" / "browser.lock"
_lock_fd = None
_gave_up_on: set[int] = set()   # 這一輪已經為它們等滿過一次的程序：後面的步驟不再等同一批
_stale_noted: set[int] = set()


def wait_for_browsers(title: str, notes: list[str], limit: int = 1200) -> None:
    """量測前等別的無頭瀏覽器跑完：同時跑會互相拖慢（量測都有 14 秒的等待上限）。
    兩支 verify_package 之間用鎖排隊（拿到就留到程式結束）；直接叫工具的別的工作階段看不到鎖，就看 ps：
    要連續 5 秒都沒有別人的無頭瀏覽器才開始（別人的串連工作在步驟之間只空一兩秒）。
    卡死的（見 other_browser_jobs）不等，只在總表記一筆；等滿上限還在的那一批，同一輪後面的步驟不再等。"""
    global _lock_fd
    import fcntl
    t0 = time.time()
    if _lock_fd is None:
        LOCK.parent.mkdir(parents=True, exist_ok=True)
        _lock_fd = open(LOCK, "w")
        try:
            fcntl.flock(_lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print(f"==> {title}：另一支一鍵驗包在用瀏覽器，排隊", flush=True)
            fcntl.flock(_lock_fd, fcntl.LOCK_EX)
    for pid, desc in other_browser_jobs(include_stale=True).items():
        if pid not in _stale_noted:
            _stale_noted.add(pid)
            print(f"==> {title}：不等卡死的無頭瀏覽器（{desc}）", flush=True)
            notes.append(f"有卡死的無頭瀏覽器沒有等它（{desc}）：它還在吃 CPU／記憶體，會把手機記憶體的原始峰值墊高；"
                         f"確認不是在用的就關掉：`kill {pid}`")

    def live() -> dict[int, str]:
        return {p: d for p, d in other_browser_jobs().items() if p not in _gave_up_on}

    quiet_since = None
    announced = False
    while time.time() - t0 < limit:
        jobs = live()
        if jobs:
            quiet_since = None
            if not announced:
                print(f"==> {title}：別的工作階段在跑無頭瀏覽器，等它跑完（最多 {limit // 60} 分鐘）", flush=True)
                announced = True
        elif quiet_since is None:
            quiet_since = time.time()
        elif time.time() - quiet_since >= 5:
            break
        time.sleep(2)
    jobs = live()
    waited = round(time.time() - t0)
    if jobs:
        _gave_up_on.update(jobs)
        notes.append(f"{title}：等了 {waited // 60} 分鐘別的無頭瀏覽器還在跑（pid {', '.join(map(str, jobs))}），量測和它同時進行、"
                     f"這一輪後面的步驟不再等它；FAIL 先單獨重跑再判斷")
    elif waited >= 30:
        notes.append(f"{title}：先等別的工作階段的無頭瀏覽器跑完（{waited} 秒）")
    still = [p for p in _gave_up_on if p in other_browser_jobs()]
    if still and not jobs:
        notes.append(f"{title}：和先前等不到的無頭瀏覽器（pid {', '.join(map(str, still))}）同時進行；FAIL 先單獨重跑再判斷")


def fresh_shots(d: Path) -> None:
    """重跑前清掉上次的截圖：工具不清，跑到一半掛掉時舊圖會混進總覽。"""
    for f in list(d.glob("*.png")) + [d / "report.json"]:
        f.unlink(missing_ok=True)


def blank_shots(d: Path) -> list[str]:
    """整張同一個顏色的截圖（遊戲沒畫出來；12-14 第一版沒加 arch -arm64 時整頁黑）。"""
    from PIL import Image
    out = []
    for f in sorted(d.glob("*.png")):
        try:
            with Image.open(f) as im:
                if all(lo == hi for lo, hi in im.convert("RGB").getextrema()):
                    out.append(f.name)
        except OSError:
            out.append(f.name + "（讀不了）")
    return out


def shots_check(d: Path) -> list[str]:
    bad = blank_shots(d)
    return [f"{len(bad)} 張截圖整張同一色（遊戲沒畫出來）：{', '.join(bad[:8])}；不記指紋，"
            f"單獨重跑（`--only` 這一步 `--force`），重跑還是這樣才是真的壞"] if bad else []


def notify(title: str, body: str) -> None:
    esc = lambda s: s.replace("\\", "\\\\").replace('"', '\\"')  # noqa: E731
    subprocess.run(["osascript", "-e", f'display notification "{esc(body)}" with title "{esc(title)}" sound name "Glass"'],
                   capture_output=True)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("app", type=Path)
    ap.add_argument("--upload", type=Path, required=True)
    ap.add_argument("--stub", type=Path)
    ap.add_argument("--ship", action="store_true", help="先跑 design/ship.sh（自動決定 SKIP_STUB／SKIP_MATH_CHECKS）")
    ap.add_argument("--source-names")
    ap.add_argument("--phone-args", help="傳給 phone_memory_probe.py 的參數；以 -- 開頭要寫成 --phone-args=--intro-click")
    ap.add_argument("--bar-args", help="傳給 bar_audit.mjs 的參數，例如 --bar-args=--no-buy")
    ap.add_argument("--feedback-args", help="傳給 ui_feedback.py 的參數（下注列沒掛 bar:… 標籤的款給位置），例如 --feedback-args='--turbo .9,.91'")
    ap.add_argument("--ui-steps", type=Path)
    ap.add_argument("--force", action="store_true", help="不沿用，全部重量")
    ap.add_argument("--only", default="phone,bar,feedback,ui,motion,preflight")
    ap.add_argument("--no-notify", action="store_true")
    ap.add_argument("--qa-dir", type=Path, help="量測結果放哪（預設 <app>/design/qa；試這支程式時指到暫存，B16／B17 不會讀到）")
    a = ap.parse_args()

    app = a.app.resolve()
    up = a.upload.resolve()
    fe = up / "frontend"
    cfg_path = app / "design" / "verify.json"
    cfg = json.loads(cfg_path.read_text()) if cfg_path.exists() else {}
    ship = app / "design" / "ship.sh"
    svars = ship_vars(ship) if ship.exists() else {}
    stub = a.stub or (Path(cfg["stub"]) if cfg.get("stub") else None) or (Path(playtest_dir(svars)) if playtest_dir(svars) else None)
    stub = (ROOT / stub).resolve() if stub and not stub.is_absolute() else stub
    phone_args = shlex.split(a.phone_args if a.phone_args is not None else cfg.get("phone_args", ""))
    bar_args = shlex.split(a.bar_args if a.bar_args is not None else cfg.get("bar_args", ""))
    feedback_args = shlex.split(a.feedback_args if a.feedback_args is not None else cfg.get("feedback_args", ""))
    ui_steps = a.ui_steps or (app / cfg["ui_steps"] if cfg.get("ui_steps") else None) or (app / "design" / "ui_shots.json")
    ui_steps = ui_steps.resolve()  # the steps run with cwd=<app>: a relative --ui-steps would point nowhere (12-15)
    source_names = a.source_names if a.source_names is not None else cfg.get("source_names", "")
    only = set(a.only.split(","))

    qa = a.qa_dir.resolve() if a.qa_dir else app / "design" / "qa"
    out = qa / "verify"
    out.mkdir(parents=True, exist_ok=True)
    run = Run(app, out)
    t_start = time.time()
    notes: list[str] = []
    swap = subprocess.run(["sysctl", "-n", "vm.swapusage"], capture_output=True, text=True).stdout.strip()
    print(f"一鍵驗包：{app.name} ＋ {up}；swap {swap}", flush=True)

    # 0. ship.sh with automatic SKIP_* -------------------------------------------------------------------------
    if a.ship:
        if not ship.exists():
            print(f"沒有 {ship}", file=sys.stderr)
            return 2
        src = math_source(ship, svars)
        env: dict[str, str] = {}
        prev = run.stamps.get("ship", {})
        math_sha = sha_tree(src) if src else None
        stub_file = stub / "stub-data.js" if stub else None
        builder = sha_files([app / "design" / "build_playtest_stub_data.py"])
        math_design = sorted((src.parent.parent / "design").glob("*.py")) if src else []
        checks_sha = sha_files(math_design) if src else None
        if (math_sha and stub_file and stub_file.exists() and prev.get("math_sha") == math_sha
                and prev.get("builder_sha") == builder
                and prev.get("stub_sha") == hashlib.sha256(stub_file.read_bytes()).hexdigest()):
            env["SKIP_STUB"] = "1"
            notes.append("試玩資料：數學檔與產生程式都沒變 → SKIP_STUB=1")
        if math_sha and prev.get("math_checked_sha") == math_sha and prev.get("checks_sha") == checks_sha:
            env["SKIP_MATH_CHECKS"] = "1"
            notes.append("數學複驗：數學檔與複驗程式都沒變、上次複驗過 → SKIP_MATH_CHECKS=1")
        if not src:
            notes.append("ship.sh 讀不出數學檔來源，試玩資料與數學複驗照 ship.sh 原本的設定跑")
        code = run.step("ship", "0. ship.sh" + (f"（{'、'.join(env)}）" if env else ""), ["zsh", str(ship)], None, None,
                        True, env=env, log=out / "ship.log")
        if code != 0:
            print("ship.sh 沒過，停在這裡", flush=True)
        else:
            rec = dict(prev)
            if math_sha:
                rec.update(math_sha=math_sha, builder_sha=builder)
                if stub_file and stub_file.exists():
                    rec["stub_sha"] = hashlib.sha256(stub_file.read_bytes()).hexdigest()
                log_text = (out / "ship.log").read_text(errors="replace")
                ran_checks = "SKIP_MATH_CHECKS" not in env and re.search(r"MATH-CHECK|rules OK|measure_published", log_text)
                if ran_checks or "SKIP_MATH_CHECKS" in env:
                    rec.update(math_checked_sha=math_sha, checks_sha=checks_sha)
            rec["at"] = datetime.now().strftime("%m-%d %H:%M")
            run.stamps["ship"] = rec
            run.save()
        if code != 0:
            return finish(run, app, up, out, notes, t_start, a.no_notify, [])

    if not (fe / "index.html").exists():
        print(f"沒有上傳包 frontend：{fe}", file=sys.stderr)
        return 2
    if only & {"phone", "bar", "feedback", "ui", "motion", "matrix"} and (not stub or not (stub / "stub.js").exists()):
        print(f"找不到試玩殼（要有 stub.js、stub-data.js）：{stub}；用 --stub 或 design/verify.json 的 stub", file=sys.stderr)
        return 2
    pkg = tree_hash(fe)
    stub_sha = sha_files([stub / "stub.js", stub / "stub-data.js"]) if stub else None

    # 1. phone memory (B16) ----------------------------------------------------------------------------------
    if "phone" in only:
        phone_json = qa / "phone-memory.json"
        try:
            prev_phone = json.loads(phone_json.read_text()) if phone_json.exists() else {}
        except ValueError:
            prev_phone = {}
        if prev_phone.get("intro_click") and "--intro-click" not in phone_args:
            notes.append("上次手機記憶體量測帶了 --intro-click，這次沒帶：開場卡要點的遊戲要帶（寫進 design/verify.json 的 phone_args）")
        key = {"pkg": pkg, "stub": stub_sha, "args": phone_args,
               "tool": sha_files([HERE / "phone_memory_probe.py", HERE / "phone_memory" / "wkmem.swift"])}
        run.step("phone", "1. 手機記憶體（B16）", [PY, str(HERE / "phone_memory_probe.py"), "--frontend", str(fe),
                 "--stub-from", str(stub), "--out", str(phone_json), *phone_args], key, phone_json, a.force,
                 log=out / "phone.log", before=lambda: wait_for_browsers("1. 手機記憶體（B16）", run.notes))

    # 2. bet bar (B17) ---------------------------------------------------------------------------------------
    if "bar" in only:
        bar_json = qa / "bar-audit.json"
        key = {"pkg": pkg, "stub": stub_sha, "args": bar_args, "tool": sha_files([HERE / "bar_audit.mjs"])}
        run.step("bar", "2. 下注列字級（B17）", ["node", str(HERE / "bar_audit.mjs"), "--dir", str(fe), "--stub", str(stub),
                 "--out", str(bar_json), "--shots", str(out / "bar_shots"), *bar_args], key, bar_json, a.force,
                 log=out / "bar.log", check=lambda: shots_check(out / "bar_shots"),
                 before=lambda: (wait_for_browsers("2. 下注列字級（B17）", run.notes), fresh_shots(out / "bar_shots")))

    # 2b. do the buttons answer (B23; 12-26, Stone on Here Be Snails) ----------------------------------------------
    if "feedback" in only:
        fb_json = qa / "ui-feedback.json"
        key = {"pkg": pkg, "stub": stub_sha, "args": feedback_args, "tool": sha_files([HERE / "ui_feedback.py", HERE / "ui_feedback.mjs"])}
        run.step("feedback", "2b. 按鈕反應（B23）", [PY, str(HERE / "ui_feedback.py"), "--dir", str(fe), "--stub", str(stub),
                 "--out", str(fb_json), "--shots", str(out / "feedback_shots"), *feedback_args], key, fb_json, a.force,
                 log=out / "feedback.log", before=lambda: wait_for_browsers("2b. 按鈕反應（B23）", run.notes))

    # 3. packaged UI shots (D9) ------------------------------------------------------------------------------
    if "ui" in only:
        ui_out = out / "ui_shots"
        steps = ["--steps", str(ui_steps)] if ui_steps and ui_steps.exists() else []
        if not steps:
            notes.append(f"沒有 {ui_steps}：打包版截圖只有各尺寸的開場頁，購買／選單／規則沒截到（D9 要的面板要寫進 ui_shots.json）")
        key = {"pkg": pkg, "stub": stub_sha, "steps": sha_files([ui_steps]) if steps else None,
               "tool": sha_files([HERE / "package_ui_shots.mjs"])}
        run.step("ui", "3. 打包版截圖（D9）", ["node", str(HERE / "package_ui_shots.mjs"), "--dir", str(fe), "--stub", str(stub),
                 "--out", str(ui_out), *steps], key, ui_out / "report.json", a.force, log=out / "ui.log",
                 check=lambda: shots_check(ui_out),
                 before=lambda: (wait_for_browsers("3. 打包版截圖（D9）", run.notes), fresh_shots(ui_out)))

    # 3a. how alive the package is (B22; 12-24, Tunnel Teller's sixth rejection) -----------------------------------
    if "motion" in only:
        boxes, life = app / "design" / "motion_boxes.json", qa / "motion-life.json"
        if not boxes.exists():
            notes.append(f"沒有 {boxes}：人物動作與背景動態沒量（B22；寫法見 motion_life.py 開頭，框從 1440×900 截圖量）")
        else:
            key = {"pkg": pkg, "stub": stub_sha, "boxes": sha_files([boxes]), "tool": sha_files([HERE / "motion_life.py", HERE / "film60.mjs"])}
            run.step("motion", "3a. 人物動作與背景動態（B22）", [PY, str(HERE / "motion_life.py"), str(app), "--upload", str(up), "--stub", str(stub),
                     *([] if qa == app / "design" / "qa" else ["--no-write"])], key, life, a.force, log=out / "motion.log",
                     before=lambda: wait_for_browsers("3a. 人物動作與背景動態（B22）", run.notes))

    # 3b. acceptance-matrix film (opt-in: --only …,matrix; 12-15, packaging.md §7c) ------------------------------
    m_out = out / "matrix"
    if "matrix" in only:
        plan = app / "design" / "play_matrix.json"
        has_ui = bool(ui_steps and ui_steps.exists())
        key = {"pkg": pkg, "stub": stub_sha, "plan": sha_files([plan]) if plan.exists() else None,
               "ui": sha_files([ui_steps]) if has_ui else None,
               "tool": sha_files([HERE / "play_matrix.mjs", HERE / "play_matrix_sheets.py", HERE / "contact_sheet.py"])}
        if not plan.exists():
            notes.append(f"沒有 {plan}：矩陣錄影用通用預設計畫（期待點、購買流程、每一級大獎要寫進 play_matrix.json）")
        cmd = ["node", str(HERE / "play_matrix.mjs"), "--dir", str(fe), "--stub", str(stub), "--out", str(m_out),
               "--no-browser-wait", *(["--plan", str(plan)] if plan.exists() else []),
               *(["--ui-steps", str(ui_steps)] if has_ui else [])]
        run.step("matrix", "3b. 驗收矩陣實機錄影", cmd, key, m_out / "report.json", a.force, log=out / "matrix.log",
                 before=lambda: (wait_for_browsers("3b. 驗收矩陣實機錄影", run.notes),
                                 __import__("shutil").rmtree(m_out, ignore_errors=True)))

    # the package must not change while it is measured (12-14: another session re-staged Hairpin Heat mid-run) -
    if only & {"phone", "bar", "feedback", "ui", "motion", "matrix"} and tree_hash(fe) != pkg:
        for name in ("phone", "bar", "feedback", "ui", "motion", "matrix"):
            run.stamps.pop(name, None)
        run.save()
        run.failed = True
        run.notes.append(f"上傳包在量測途中被改過（別的工作階段重新打包？）：1–3 的結果不算這一包的、指紋全清；"
                         f"等打包的人做完再整輪重跑")

    # 4. preflight (always) ----------------------------------------------------------------------------------
    pre_out = out / "preflight.txt"
    if "preflight" in only:
        cmd = [PY, str(HERE / "preflight.py"), str(app), "--upload", str(up)]
        if source_names:
            cmd += ["--source-names", source_names]
        run.step("preflight", "4. preflight", cmd, None, None, True, log=pre_out, ok_codes=(0,))

    # 5. contact sheets --------------------------------------------------------------------------------------
    sheets: list[Path] = []
    for src_dir, prefix in ((out / "ui_shots", "ui"), (out / "bar_shots", "bar"), (qa / "phone-memory_shots", "phone")):
        if src_dir.is_dir():
            sheets += contact_sheet.build(src_dir, out / "sheets", prefix=prefix)
    sheets += [p for p in (out / "feedback_shots" / n for n in ("turbo_states.png", "buy.png")) if p.exists()]
    if (m_out / "sheets" / "index.json").exists():  # play_matrix.mjs made its own (native shots + film overviews)
        sheets += [Path(p) for p in json.loads((m_out / "sheets" / "index.json").read_text()).get("sheets", [])]
    return finish(run, app, up, out, notes, t_start, a.no_notify, sheets)


def finish(run: Run, app: Path, up: Path, out: Path, notes: list[str], t_start: float, no_notify: bool,
           sheets: list[Path]) -> int:
    ran_pre = any(r["step"] == "4. preflight" for r in run.rows)  # --only 沒有 preflight：不拿上次的 preflight.txt 充數
    pre = (out / "preflight.txt").read_text(errors="replace") if ran_pre and (out / "preflight.txt").exists() else ""
    head = pre.splitlines()[1].strip() if len(pre.splitlines()) > 1 else "（這次沒跑 preflight）"
    flagged = [l for l in pre.splitlines() if re.match(r"\s+(FAIL|WARN)\s", l)]
    mins = round((time.time() - t_start) / 60, 1)
    lines = [f"# 一鍵驗包 {app.name}（{datetime.now().strftime('%Y-%m-%d %H:%M')}，{mins} 分鐘）", "",
             f"上傳包：`{up}`", "", "| 步驟 | 結果 | 怎麼來的 |", "|---|---|---|"]
    for r in run.rows:
        verdict = ("OK" if r["code"] == 0 else f"exit {r['code']}") + ("，有空白截圖" if r.get("blank") else "")
        lines.append(f"| {r['step']} | {verdict} | {r['how']} |")
    lines += ["", f"preflight：{head}", ""] + [f"    {l.strip()}" for l in flagged]
    notes = run.notes + notes
    if notes:
        lines += ["", "注意："] + [f"- {n}" for n in notes]
    lines += ["", "## 要打開看的（自動檢查過了也要看；總覽是原尺寸，細節開單張）", ""]
    lines += [f"- `{s}`" for s in sheets] or ["- （沒有截圖）"]
    if ran_pre:
        lines += ["", "preflight 列的「只能人工看的閘門」照舊逐條回報：" + str(out / "preflight.txt")]
    (out / "SUMMARY.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines), flush=True)
    bad = run.failed or "FAIL" in head
    if not no_notify:
        notify(f"一鍵驗包 {app.name}", ("有 FAIL：" if bad else "跑完：") + head + f"（{mins} 分）")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
