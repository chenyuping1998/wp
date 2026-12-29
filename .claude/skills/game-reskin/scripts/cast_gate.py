#!/usr/bin/env python3
"""角色驗收一條龍（2026-12-15，Stone 12-14「整體要加速、品質要不變」選的第二件）。

    /Applications/anaconda3/bin/python3 cast_gate.py <app> [--baseline <dir | .tgz | git:<rev>>] [--config <json>]
                  [--only limb,swap,sil,sheet,layers,review] [--force] [--qa-dir <dir>] [--keep-work] [--no-notify]

把交件／改動作／改手圖／上傳前一支一支叫的角色檢查依序跑完（一次一個，8 GB Mac），結果寫在
<app>/design/qa/cast/，總表 SUMMARY.md，結束有 Mac 通知。背景跑（Claude Code 用 run_in_background），不要前景輪詢。

  limb   每隻角色：limb_pose_dump.mjs --fps 60 → check_limb_pose.py（量畫出來的手；B8，house-rules「量畫出來的手」）
  swap   check_swap_pose.py <app> --json（換圖只在畫好的彎度；preflight A17 同一個呼叫）
  sil    每隻角色：上一發布版和現在各算每一格（cast_frames.py，同一張畫布）→ silhouette_diff.py（B9）
  sheet  每隻角色：每 0.12 秒一張（cast_frames.py --every 0.12）→ contact_sheet.py 原尺寸總覽（B8 逐格表）
  layers 有設定拆層工具資料夾的（Obsidian／Delft 那套 tools/）：seam_check → seam_summary、float_check、master_diff
  review Claude 動畫複查紀錄（qc-hub pipeline.py gate，只讀、不花 API；preflight A16 同一個呼叫）

判定一條都不改：只有 check_limb_pose（exit 0／1＋報告）、check_swap_pose、A16 有 PASS／FAIL，照它們自己的判定；
接縫、浮動碎片、母圖比對、輪廓比對這幾支本來就只列數字給人判斷，照樣只列「要看」，這支不加門檻。
沒量到的一律寫「未涵蓋／未跑」，不當過（exit 3）：mesh 貼圖（limb_pose_dump 只讀 region）、0 個手×格、沒設定盤面方向、
找不到上一發布版。上一發布版和現在是同一份檔寫「同一版」：基準真的是上一發布版就代表角色沒改、不用比，exit 不變，
SUMMARY 開頭提醒確認基準（剛打包、還沒發布的 upload 不能當基準，要 --baseline 指上一發布版）。
輪廓比對只比兩邊都有的格（silhouette_diff 的做法）：新版多出的動作段列在細節、算「要看」，只靠 0.12 秒表看；
新舊是同一份檔時不算圖（同一份檔、同一支算圖，結果只會是 0 區）。
判定每次都從結果檔讀回來（limb/<id>/meta.json＋報告、silhouette/<id>/frames.json＋regions.json、各工具的輸出），
沿用和重跑寫的是同一句。

每款的設定寫在 <app>/design/cast_gate.json（--config 可指別的檔；相對路徑先對 app、再對 /Users/stone/stake-engine）：
  {"characters": [{"id": "host", "skeleton": "static/assets/castSpine43/host/cast.json",
                   "atlas": "…/cast_atlas.json", "texture": "…/cast_atlas.png", "prefix": "ss43host_",   # 或 "images": "<dir>"
                   "board": "left",            # 必填：盤面在骨架畫的哪一邊（check_limb_pose --board）
                   "skip": ["win_big"], "skip_why": "…",   # 不寫＝design/swap_pose_overrides.json 宣告的手繪取代動作
                   "spine_core": "…/index.js", "baseline": "<舊版骨架 json>"}],   # 後兩個選填
   "baseline": "upload/<Game>/frontend",      # 輪廓比對的上一發布版（--baseline 優先；預設 upload/<app 名>/frontend）
   "sheet_scale": 0.5,                         # 0.12 秒表的大小（每骨架單位幾 px）；遊戲裡多大就用多大：Static Shift 1920×1080
                                               # 量到 0.48（2560×1440 0.64），別款先量（tooling-pitfalls「cast_gate.py 的坑」）
   "layer_tools": {"dir": "new-games/<game>/art/cast/tools", "who": ["mg", "fg"],
                   "checks": ["seam", "float", "master"], "seam_args": [], "float_args": [], "master_args": []}}
沒有 characters 時從 qc-hub/games.json 這個 app 的登記拿骨架／圖集；atlas／texture 不寫就找骨架旁的
cast_atlas.json＋cast_atlas.png 或 images/；prefix 不寫就找「每張貼圖都對得上」的唯一前綴，找不到或不唯一就停。

沒變就不重量（照 verify_package.py 的 stamps.json）：每一步的鍵＝角色檔（骨架、圖集、貼圖）＋基準檔＋量測程式本身
＋參數的指紋，全同、結果檔也還是那一份才沿用；量測程式改了就作廢重量。--force 全部重量。

node／zsh 一律 arch -arm64（anaconda python3 是 x86_64，叫出來的 node 會被轉譯；verify_package.native()）。
拆層工具照它們自己的說明用 anaconda python 叫，它們裡面叫的 node 跟從 shell 叫一樣是 x86_64。

它不取代要人看的：SUMMARY 最後列出要打開看的原尺寸總覽，和自動檢查涵蓋不到、照舊人工做的項目。

exit 0＝沒有自動 FAIL（要看的照樣要看）；1＝有 FAIL 或工具出錯；3＝沒有 FAIL 但有項目未涵蓋／未跑；2＝參數錯。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tarfile
import time
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path("/Users/stone/stake-engine")
PY = "/Applications/anaconda3/bin/python3"
HUB = Path(os.environ["SPINE_QC_HUB"]).parent if os.environ.get("SPINE_QC_HUB") else Path.home() / "stake-engine/qc-hub"
sys.path.insert(0, str(HERE))
from verify_package import native, notify, sha_files  # noqa: E402  (same arm64 rule, same file fingerprints)
import contact_sheet  # noqa: E402

MAX_SIDE, MAX_PX = 1568, 1_150_000  # contact_sheet.py: what Claude sees without shrinking
SHEET_EVERY = 0.12


# ---------------------------------------------------------------------------------------------------------------
# small helpers

def sha(p: Path) -> str | None:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p and p.is_file() else None


def sha_dir(d: Path, patterns=("*",)) -> str | None:
    if not d or not d.is_dir():
        return None
    files = sorted({f for pat in patterns for f in d.rglob(pat) if f.is_file()})
    h = hashlib.sha256()
    for f in files:
        h.update(str(f.relative_to(d)).encode())
        h.update(hashlib.sha256(f.read_bytes()).digest())
    return h.hexdigest()


def resolve(p: str | None, app: Path) -> Path | None:
    if not p:
        return None
    q = Path(p).expanduser()
    if q.is_absolute():
        return q
    for base in (app, ROOT):
        if (base / q).exists():
            return (base / q).resolve()
    return (app / q).resolve()


def spine_core(cfg_core: str | None) -> Path | None:
    """the spine-core 4.3 index.js limb_pose_dump.mjs will load (its own candidate order)."""
    home = Path.home()
    for c in (cfg_core, os.environ.get("SPINE_CORE"),
              home / "tools/spine-generator/node_modules/@esotericsoftware/spine-core/dist/index.js",
              home / "tools/spine-generator-ss/node_modules/@esotericsoftware/spine-core/dist/index.js"):
        if c and Path(c).exists():
            return Path(c)
    return None


def region_paths(skel: dict) -> list[str]:
    skins = skel.get("skins", [])
    if isinstance(skins, dict):
        skins = [{"attachments": v} for v in skins.values()]
    out = []
    for sk in skins:
        for atts in sk.get("attachments", {}).values():
            for name, a in atts.items():
                if a.get("type", "region") == "region":
                    out.append(a.get("path") or name)
    return sorted(set(out))


def find_prefix(skel_path: Path, atlas_path: Path) -> str:
    """the one prefix that makes every region attachment of the skeleton an atlas frame; stop if none or several."""
    names = region_paths(json.loads(skel_path.read_text()))
    at = json.loads(atlas_path.read_text())
    keys = set(at.get("frames", at))
    if not names:
        return ""
    cands = {k[: -len(names[0])] for k in keys if k.endswith(names[0])}
    ok = sorted(p for p in cands if all(p + n in keys for n in names))
    if len(ok) != 1:
        raise SystemExit(f"{atlas_path}: 找不到唯一的貼圖前綴（候選 {sorted(cands)[:6]}，全對得上的 {ok}）；寫進 cast_gate.json 的 prefix")
    return ok[0]


def run(cmd: list[str], log: Path | None = None, cwd: Path | None = None, stdout: Path | None = None) -> int:
    """run one tool; stdout to `stdout` (verbatim) or the log, stderr to the log."""
    cmd = native(cmd)
    print("   $ " + " ".join(str(c) for c in cmd), flush=True)
    if log:
        log.parent.mkdir(parents=True, exist_ok=True)
    with open(log, "w") if log else open(os.devnull, "w") as lf:
        if stdout:
            with open(stdout, "w") as so:
                return subprocess.run(cmd, stdout=so, stderr=lf, cwd=cwd).returncode
        return subprocess.run(cmd, stdout=lf, stderr=subprocess.STDOUT, cwd=cwd).returncode


def wipe(*paths: Path) -> None:
    for p in paths:
        if p.is_dir():
            shutil.rmtree(p)
        elif p.exists():
            p.unlink()


def pieces(img: Path, cell_w: int, cell_h: int, out: Path, prefix: str) -> list[Path]:
    """cut a wide tool sheet into pieces Claude sees 1:1 (whole tiles, never resized); small ones are listed as is."""
    from PIL import Image
    for old in out.glob(f"{prefix}_*.png"):
        old.unlink()  # a rerun with fewer pieces must not leave old ones (H7)
    with Image.open(img) as im:
        W, H = im.size
        if W <= MAX_SIDE and H <= MAX_SIDE and W * H <= MAX_PX:
            return [img]
        cols_all, rows_all = max(1, W // cell_w), max(1, math.ceil(H / cell_h))
        cols = max(1, min(cols_all, MAX_SIDE // cell_w))
        rows = max(1, min(rows_all, MAX_SIDE // cell_h))
        while rows > 1 and cols * cell_w * rows * cell_h > MAX_PX:
            rows -= 1
        while cols > 1 and cols * cell_w * rows * cell_h > MAX_PX:
            cols -= 1
        out.mkdir(parents=True, exist_ok=True)
        made, n = [], 0
        for r0 in range(0, rows_all, rows):
            for c0 in range(0, cols_all, cols):
                box = (c0 * cell_w, r0 * cell_h, min(W, (c0 + cols) * cell_w), min(H, (r0 + rows) * cell_h))
                crop = im.crop(box)
                if crop.convert("L").getextrema()[1] <= 40:  # an empty grid slot (the sheet's dark fill)
                    continue
                n += 1
                p = out / f"{prefix}_{n:02d}.png"
                crop.save(p)
                made.append(p)
        return made


# ---------------------------------------------------------------------------------------------------------------
# configuration

class Char:
    def __init__(self, d: dict, app: Path, overrides: dict):
        self.id = d["id"]
        self.skeleton = resolve(d.get("skeleton"), app)
        sdir = self.skeleton.parent if self.skeleton else None
        self.images = resolve(d.get("images"), app)
        self.atlas = resolve(d.get("atlas"), app)
        self.texture = resolve(d.get("texture"), app)
        if not self.images and not self.atlas and sdir:
            if (sdir / "cast_atlas.json").exists() and (sdir / "cast_atlas.png").exists():
                self.atlas, self.texture = sdir / "cast_atlas.json", sdir / "cast_atlas.png"
            elif (sdir / "images").is_dir():
                self.images = sdir / "images"
        self.prefix = d.get("prefix")
        self.board = d.get("board")
        self.core = spine_core(d.get("spine_core"))
        self.core_arg = ["--spine-core", str(self.core)] if d.get("spine_core") else []
        ov = overrides.get(str(self.skeleton), {}) if self.skeleton else {}
        if "skip" in d:
            self.skip, self.skip_why = list(d["skip"]), d.get("skip_why", "")
        else:
            self.skip, self.skip_why = list(ov.get("clips", [])), ov.get("why", "")
            if self.skip:
                self.skip_why = "design/swap_pose_overrides.json：" + self.skip_why
        self.baseline_skel = resolve(d.get("baseline"), app)
        self.mirror = bool(d.get("mirror"))
        self.problem = None
        if not self.skeleton or not self.skeleton.exists():
            self.problem = f"找不到骨架 {d.get('skeleton')}"
        elif not self.images and not (self.atlas and self.texture and self.atlas.exists() and self.texture.exists()):
            self.problem = "找不到圖集（atlas＋texture）或 images/"
        elif self.atlas and self.prefix is None:
            self.prefix = find_prefix(self.skeleton, self.atlas)

    def tex_args(self, atlas=None, texture=None, images=None) -> list[str]:
        atlas, texture, images = atlas or self.atlas, texture or self.texture, images or self.images
        if self.atlas:
            return ["--atlas", str(atlas), "--texture", str(texture), "--prefix", self.prefix or ""]
        return ["--images", str(images)]

    def files_key(self) -> dict:
        return {"skeleton": sha(self.skeleton), "atlas": sha(self.atlas) if self.atlas else None,
                "texture": sha(self.texture) if self.texture else None,
                "images": sha_dir(self.images, ("*.png",)) if self.images else None,
                "prefix": self.prefix, "core": sha(self.core) if self.core else None}


def load_config(app: Path, path: Path | None) -> tuple[dict, str]:
    p = path or app / "design" / "cast_gate.json"
    if p.exists():
        return json.loads(p.read_text()), str(p)
    return {}, "（沒有 cast_gate.json）"


def registry_chars(app: Path) -> list[dict]:
    try:
        reg = json.loads((HUB / "games.json").read_text())
    except (OSError, ValueError):
        return []
    for g in reg.get("games", []):
        if (ROOT / g.get("app", "")).resolve() == app:
            return [{k: c[k] for k in ("id", "skeleton", "atlas", "texture") if k in c} for c in g.get("characters", [])]
    return []


def overrides_of(app: Path) -> dict:
    o = app / "design" / "swap_pose_overrides.json"
    if not o.exists():
        return {}
    return {str((app / rel).resolve()): v for rel, v in json.loads(o.read_text()).items()}


# ---------------------------------------------------------------------------------------------------------------
# baseline (the last published version) for the silhouette diff

class Baseline:
    def __init__(self, spec: str | None, app: Path, work: Path):
        self.spec, self.app, self.work = spec, app, work
        self.root: Path | None = None
        self.problem = None
        self.extracted: set[str] = set()
        if not spec:
            self.problem = "沒有指定上一發布版（--baseline 或 cast_gate.json 的 baseline），預設的 upload 資料夾也沒有"
            return
        if spec.startswith("git:"):
            self.rev = spec[4:]
            return
        p = resolve(spec, app)
        if not p or not p.exists():
            self.problem = f"上一發布版不存在：{spec}"
        elif p.is_file() and re.search(r"\.(tgz|tar\.gz|tar)$", p.name):
            self.tar = p
        else:
            self.root = p

    def _extract(self, part: str) -> None:
        """pull one character folder out of a .tgz (once); the files stay until the run's work folder is wiped."""
        if not hasattr(self, "tar") or part in self.extracted:
            return
        dest = self.work / "baseline"
        dest.mkdir(parents=True, exist_ok=True)
        with tarfile.open(self.tar) as tf:
            keep = [m for m in tf.getmembers() if m.isfile() and part in m.name
                    and not m.name.startswith("/") and ".." not in Path(m.name).parts]
            tf.extractall(dest, members=keep)
        self.extracted.add(part)
        tops = list(dest.iterdir())
        self.root = tops[0] if len(tops) == 1 and tops[0].is_dir() else dest

    def describe(self, p: Path) -> str:
        """a baseline file as the report should name it: the backup or revision it came from, not the work copy that is wiped."""
        for d in (self.work / "baseline", self.work / "baseline_git"):
            if p.is_relative_to(d):
                return f"{self.spec} 裡的 {p.relative_to(d)}"
        return str(p)

    def locate(self, f: Path) -> Path | None:
        """where file f of the app (skeleton, atlas, texture) is in the baseline."""
        rel = f.relative_to(self.app) if f.is_relative_to(self.app) else None
        if hasattr(self, "rev"):
            if rel is None:
                return None
            prefix = subprocess.run(["git", "-C", str(self.app), "rev-parse", "--show-prefix"], capture_output=True,
                                    text=True).stdout.strip()
            r = subprocess.run(["git", "-C", str(self.app), "show", f"{self.rev}:{prefix}{rel}"], capture_output=True)
            if r.returncode:
                return None
            out = self.work / "baseline_git" / rel
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(r.stdout)
            return out
        if rel is not None:
            self._extract(str(Path(*rel.parts[1:]).parent if rel.parts[0] == "static" else rel.parent) + "/")
        else:
            self._extract(f"{f.parent.name}/")
        if not self.root:
            return None
        cands = []
        if rel is not None:
            nostatic = Path(*rel.parts[1:]) if rel.parts[0] == "static" else rel
            cands += [self.root / rel, self.root / nostatic, self.root / "frontend" / nostatic]
        cands += [self.root / f.parent.name / f.name, self.root / f.name]
        return next((c for c in cands if c.is_file()), None)


# ---------------------------------------------------------------------------------------------------------------
# the run

class Gate:
    def __init__(self, app: Path, out: Path, force: bool):
        self.app, self.out, self.force = app, out, force
        self.work = out / "_work"
        self.work.mkdir(parents=True, exist_ok=True)
        self.stamp_path = out / "stamps.json"
        try:
            self.stamps = json.loads(self.stamp_path.read_text())
        except (OSError, ValueError):
            self.stamps = {}
        self.rows: list[dict] = []   # {check, who, verdict, detail, how}
        self.look: list[str] = []    # images to open
        self.notes: list[str] = []
        self.dumps: dict[str, Path] = {}

    def save(self):
        self.stamp_path.write_text(json.dumps(self.stamps, ensure_ascii=False, indent=1))

    def reuse(self, name: str, key: dict, result: Path) -> dict | None:
        prev = self.stamps.get(name)
        if (not self.force and prev and prev.get("key") == key and result.exists()
                and prev.get("result_sha") == sha(result)):
            return prev
        return None

    def stamp(self, name: str, key: dict, result: Path) -> None:
        """the key and the result file's fingerprint; the verdict is always read back from the result files."""
        if result.exists():
            self.stamps[name] = {"key": key, "result_sha": sha(result), "at": datetime.now().strftime("%m-%d %H:%M")}
        else:
            self.stamps.pop(name, None)
        self.save()

    def row(self, check: str, who: str, verdict: str, detail: str, how: str) -> None:
        self.rows.append({"check": check, "who": who, "verdict": verdict, "detail": detail, "how": how})
        print(f"==> {check} {who}: {verdict} — {detail}", flush=True)

    def dump(self, c: Char, skel: Path, tag: str) -> Path:
        """limb_pose_dump.mjs at 60 fps (shared by limb, sil, sheet within one run)."""
        p = self.work / f"{c.id}{tag}.dump.json"
        if (str(skel), tag) in self.dumps and p.exists():
            return p
        code = run(["node", str(HERE / "limb_pose_dump.mjs"), str(skel), str(p), "--fps", "60", *c.core_arg],
                   log=self.work / f"{c.id}{tag}.dump.log")
        if code or not p.exists():
            raise RuntimeError(f"limb_pose_dump.mjs 失敗（{skel}）：" + (self.work / f"{c.id}{tag}.dump.log").read_text()[-400:])
        self.dumps[(str(skel), tag)] = p
        return p

    # ---- limb ------------------------------------------------------------------------------------------------
    def limb(self, c: Char) -> None:
        name = f"limb:{c.id}"
        if not c.board:
            self.row("手部姿勢", c.id, "未跑", "cast_gate.json 沒寫 board（盤面在骨架畫的哪一邊）", "—")
            return
        odir = self.out / "limb" / c.id
        result = odir / f"{c.id}_limb.json"
        key = {"files": c.files_key(), "board": c.board, "skip": c.skip, "fps": 60,
               "tools": sha_files([HERE / "limb_pose_dump.mjs", HERE / "check_limb_pose.py"])}
        prev = self.reuse(name, key, result) if (odir / "meta.json").exists() else None
        if prev:
            how = f"沿用 {prev['at']}（角色檔、量測程式、參數都沒變）"
        else:
            wipe(odir, self.out / "limb" / f"{c.id}.log")
            t0 = time.time()
            d = self.dump(c, c.skeleton, "")
            skip = ["--skip", ",".join(c.skip)] if c.skip else []
            code = run([PY, str(HERE / "check_limb_pose.py"), str(d), *c.tex_args(), "--board", c.board,
                        "--out", str(odir), "--name", c.id, *skip], log=self.out / "limb" / f"{c.id}.log")
            odir.mkdir(parents=True, exist_ok=True)
            log = (self.out / "limb" / f"{c.id}.log").read_text()
            (odir / "meta.json").write_text(json.dumps({"code": code, "not_region": json.loads(d.read_text()).get("skipped") or [],
                                                        "traceback": "Traceback" in log, "log_tail": log[-300:]}))
            self.strip_cells(d, c, odir)
            how = f"重跑 {round(time.time() - t0)} 秒"
        v = self.limb_verdict(c, odir)
        self.row("手部姿勢", c.id, v["verdict"], v["detail"], how)
        if v["verdict"] == "錯誤":
            self.stamps.pop(name, None)
            self.save()
        elif not prev:
            self.stamp(name, key, result)
        self.look_limb(c, odir)

    def limb_verdict(self, c: Char, odir: Path) -> dict:
        """check_limb_pose's own verdict, read from the report it just wrote (exit 1 is also a crash: tell them apart)."""
        meta = json.loads((odir / "meta.json").read_text())
        report = odir / f"{c.id}_limb_report.md"
        m = re.search(r"\*\*結果：(PASS|FAIL)\*\*（(\d+) / (\d+) 個手×格有旗標）", report.read_text()) if report.exists() else None
        code = meta["code"]
        if not m or code not in (0, 1) or (code == 1) != (m.group(1) == "FAIL"):
            return {"verdict": "錯誤", "detail": f"check_limb_pose.py exit {code}、沒有寫出判定：{meta['log_tail'].strip()}"}
        bad, n = int(m.group(2)), int(m.group(3))
        detail = f"{bad} / {n} 個手×格有旗標" + (f"；略過 {','.join(c.skip)}（{c.skip_why}）" if c.skip else "")
        if meta["not_region"]:
            detail += f"；{len(meta['not_region'])} 個非 region 貼圖沒量（{', '.join(meta['not_region'][:3])}）"
        if meta["traceback"]:
            detail += "；判定寫出後畫旗標圖時出錯（看 log），旗標圖可能不全"
        if m.group(1) == "FAIL":
            return {"verdict": "FAIL", "detail": detail}
        if n == 0:
            return {"verdict": "未涵蓋", "detail": "0 個手×格（找不到 hand 骨頭下的手，或全是 mesh）；" + detail}
        return {"verdict": "未涵蓋" if meta["not_region"] else "PASS", "detail": detail}

    def strip_cells(self, d: Path, c: Char, odir: Path) -> None:
        """tile size of each <id>_limb_strip_<clip>.jpg, from check_limb_pose's own layout (scale 0.35, pad 24,
        upper 55 %), so the strips can be cut into whole tiles later without the dump."""
        strips = sorted(odir.glob(f"{c.id}_limb_strip_*.jpg"))
        if not strips:
            return
        from check_limb_pose import bbox
        dump = json.loads(d.read_text())
        cells = {}
        for s in strips:
            clip = s.stem[len(f"{c.id}_limb_strip_"):]
            if clip in dump["clips"]:
                x0, y0, x1, y1 = bbox(dump["clips"][clip])
                cells[s.name] = [int((x1 - x0) * 0.35) + 48, int((int((y1 - y0) * 0.35) + 48) * 0.55)]
        (odir / "strip_cells.json").write_text(json.dumps(cells))

    def look_limb(self, c: Char, odir: Path) -> None:
        flags = odir / f"{c.id}_limb_flags.jpg"
        if flags.exists():
            self.look += [str(p) for p in pieces(flags, 400, 400, self.out / "sheets", f"{c.id}_limb_flags")]
        cells = json.loads((odir / "strip_cells.json").read_text()) if (odir / "strip_cells.json").exists() else {}
        for strip in sorted(odir.glob(f"{c.id}_limb_strip_*.jpg")):
            if strip.name in cells:
                self.look += [str(p) for p in pieces(strip, *cells[strip.name], self.out / "sheets", strip.stem)]
            else:
                self.look.append(str(strip) + "（寬圖：開單張看）")

    # ---- swap ------------------------------------------------------------------------------------------------
    def swap(self) -> None:
        import check_swap_pose
        result = self.out / "swap.json"
        skels = sorted(str(f) for f, _ in check_swap_pose.skeletons([str(self.app)]))
        key = {"skeletons": {s: sha(Path(s)) for s in skels},
               "overrides": sha(self.app / "design" / "swap_pose_overrides.json"),
               # 宣告的關節片要量貼圖（只有有宣告的骨架）
               "hinged": {s: sha_files(sorted(Path(s).parent.glob("cast_atlas.*"))) for s in skels
                          if overrides_of(self.app).get(str(Path(s).resolve()), {}).get("hinged")},
               "tools": sha_files([HERE / "check_swap_pose.py"])}
        prev = self.reuse("swap", key, result)
        how = f"沿用 {prev['at']}（骨架、宣告、量測程式都沒變）" if prev else None
        if not prev:
            wipe(result)
            code = run([PY, str(HERE / "check_swap_pose.py"), str(self.app), "--json"], stdout=result,
                       log=self.out / "swap.log")
            how = f"重跑（exit {code}）"
        try:
            o = json.loads(result.read_text())
        except (OSError, ValueError):
            self.row("換圖姿勢（A17）", "全部骨架", "錯誤", "check_swap_pose.py 沒有輸出 JSON：" +
                     (self.out / "swap.log").read_text()[-300:], how)
            self.stamps.pop("swap", None)
            self.save()
            return
        res = o.get("results", [])
        fails = [r for r in res if r["level"] == "FAIL"]
        warns = [r for r in res if r["level"] == "WARN"]
        infos = [r for r in res if r["level"] == "INFO"]
        if not o.get("skeletons"):
            verdict, detail = "未涵蓋", "沒有 Spine 骨架 JSON（人物不是 Spine JSON：換圖格照 B8 逐格看前後各兩格）"
        elif fails:
            verdict = "FAIL"
            detail = f"{len(fails)} 處換圖在沒畫好的彎度：" + "；".join(f"{Path(r['file']).name} {r['detail']}" for r in fails[:4])
        elif warns:
            verdict, detail = "要看", f"{len(warns)} 處 IK 帶的關節讀不到角度：" + "；".join(r["detail"] for r in warns[:3])
        else:
            verdict, detail = "PASS", f"{o['skeletons']} 個骨架"
        hinged = [r for r in infos if " hinged pair " in r["detail"]]
        if len(infos) > len(hinged):
            detail += f"；{len(infos) - len(hinged)} 處宣告為手繪取代（INFO）"
        if hinged:
            detail += f"；{len(hinged)} 處是宣告的關節片，每個彎度都量過（INFO）"
        self.row("換圖姿勢（A17）", "全部骨架", verdict, detail, how)
        if not prev:
            self.stamp("swap", key, result)

    # ---- silhouette ------------------------------------------------------------------------------------------
    def sil(self, c: Char, base: Baseline) -> None:
        name = f"sil:{c.id}"
        if base.problem and not c.baseline_skel:
            self.row("輪廓比對", c.id, "未跑", base.problem, "—")
            return
        old_skel = c.baseline_skel or base.locate(c.skeleton)
        if not old_skel:
            self.row("輪廓比對", c.id, "未跑", f"上一發布版裡找不到這隻的骨架（{base.spec}）", "—")
            return
        if c.atlas:
            old_atlas = (old_skel.parent / c.atlas.name) if c.baseline_skel else base.locate(c.atlas)
            old_tex = (old_skel.parent / c.texture.name) if c.baseline_skel else base.locate(c.texture)
            if not (old_atlas and old_tex and old_atlas.exists() and old_tex.exists()):
                self.row("輪廓比對", c.id, "未跑", f"上一發布版裡找不到圖集（{old_skel.parent}）", "—")
                return
            old_files = {"skeleton": sha(old_skel), "atlas": sha(old_atlas), "texture": sha(old_tex)}
            old_tex_args = c.tex_args(old_atlas, old_tex)
        else:
            old_images = old_skel.parent / "images"
            if not old_images.is_dir():
                self.row("輪廓比對", c.id, "未跑", f"上一發布版裡找不到 images/（{old_skel.parent}）", "—")
                return
            old_files = {"skeleton": sha(old_skel), "images": sha_dir(old_images, ("*.png",))}
            old_tex_args = c.tex_args(images=old_images)
        new_files = c.files_key()
        same = all(old_files.get(k) == new_files.get(k) for k in old_files)
        odir = self.out / "silhouette" / c.id
        result = odir / "regions.json"
        key = {"new": new_files, "old": old_files, "skip": c.skip,
               "tools": sha_files([HERE / "limb_pose_dump.mjs", HERE / "cast_frames.py", HERE / "silhouette_diff.py"])}
        prev = self.reuse(name, key, result) if (odir / "frames.json").exists() else None
        if prev:
            how = f"沿用 {prev['at']}（新舊角色檔、量測程式都沒變）"
        else:
            wipe(odir, self.out / "silhouette" / f"{c.id}.log")
            t0 = time.time()
            new_d = self.dump(c, c.skeleton, "")
            dumped = json.loads(new_d.read_text())
            if same:
                # identical files through the same renderer give identical frames: silhouette_diff can only say 0
                odir.mkdir(parents=True, exist_ok=True)
                with open(result, "w") as f:
                    json.dump([], f, indent=0)  # what silhouette_diff.py writes for no region
                n = sum(len(v) for k, v in dumped["clips"].items() if k not in c.skip)
                stats = {"compared": n, "new_only": {}, "old_only": {}}
                how = f"新舊同一份檔，不重算（{round(time.time() - t0)} 秒）"
            else:
                old_d = self.dump(c, old_skel, ".base")
                box = f"{old_d},{new_d}"
                skip = ",".join(c.skip)
                fr = self.work / "frames" / c.id
                wipe(fr)
                r1 = run([PY, str(HERE / "cast_frames.py"), str(new_d), *c.tex_args(), "--out", str(fr / "new"),
                          "--box-from", box, "--skip", skip], log=self.work / f"{c.id}.frames_new.log")
                r2 = run([PY, str(HERE / "cast_frames.py"), str(old_d), *old_tex_args, "--out", str(fr / "old"),
                          "--box-from", box, "--skip", skip], log=self.work / f"{c.id}.frames_old.log")
                code = run([PY, str(HERE / "silhouette_diff.py"), str(fr / "old"), str(fr / "new"), str(odir)]
                           + (["--mirror"] if c.mirror else []), log=self.out / "silhouette" / f"{c.id}.log")
                if r1 or r2 or code or not result.exists():
                    self.row("輪廓比對", c.id, "錯誤", f"算圖 exit {r1}/{r2}、silhouette_diff exit {code}", "重跑")
                    self.stamps.pop(name, None)
                    self.save()
                    return
                newf = {p.name for p in (fr / "new").glob("f_*.png")}
                oldf = {p.name for p in (fr / "old").glob("f_*.png")}
                clip = lambda f: f[2:-9]  # noqa: E731  f_<clip>_<i:04d>.png
                group = lambda fs: {k: sum(1 for f in fs if clip(f) == k) for k in sorted({clip(f) for f in fs})}  # noqa: E731
                stats = {"compared": len(newf & oldf), "new_only": group(newf - oldf), "old_only": group(oldf - newf)}
                how = f"重跑 {round(time.time() - t0)} 秒"
            stats.update(same=same, baseline=str(old_skel) if c.baseline_skel else base.describe(old_skel), not_region=dumped.get("skipped") or [])
            (odir / "frames.json").write_text(json.dumps(stats, ensure_ascii=False))
            self.stamp(name, key, result)
        v = self.sil_verdict(odir)
        self.row("輪廓比對", c.id, v["verdict"], v["detail"], how)
        self.look += [str(p) for s in sorted(odir.glob("sheet_*.jpg")) for p in pieces(s, 424, 232, self.out / "sheets", f"{c.id}_sil_{s.stem}")]

    @staticmethod
    def sil_verdict(odir: Path) -> dict:
        regions = json.loads((odir / "regions.json").read_text())
        st = json.loads((odir / "frames.json").read_text())
        where = f"基準 {st['baseline']}"
        lost = sum(1 for r in regions if r["kind"] == "LOST")
        if st["same"]:
            verdict, detail = "同一版", (f"基準和現在是同一份角色檔：基準是上一發布版就代表角色沒改、不用比；基準若是剛打包"
                                       f"還沒發布的，用 --baseline 指上一發布版重跑；{where}")
        elif regions:
            verdict = "要看"
            detail = (f"{len(regions)} 區（LOST {lost}／GAINED {len(regions) - lost}）在 {len({r['frame'] for r in regions})} / "
                      f"{st['compared']} 格；每一群都要看過、說得出是有意的改動；{where}")
        else:
            verdict, detail = "PASS", f"比得到的 {st['compared']} 格逐格輪廓相同（0 區）；{where}"
        if st["new_only"]:
            verdict = "要看" if verdict == "PASS" else verdict
            detail += ("；新版多出、上一版沒有可比的："
                       + "、".join(f"{k} {n} 格" for k, n in st["new_only"].items()) + "（silhouette_diff 只比兩邊都有的格，這些只靠 0.12 秒表逐格看）")
        if st["old_only"]:
            detail += "；上一版有、新版沒有的：" + "、".join(f"{k} {n} 格" for k, n in st["old_only"].items())
        if st["not_region"]:
            verdict, detail = "未涵蓋", detail + f"；{len(st['not_region'])} 個非 region 貼圖沒畫"
        return {"verdict": verdict, "detail": detail}

    # ---- 0.12 s sheet ----------------------------------------------------------------------------------------
    def sheet(self, c: Char, scale: float) -> None:
        name = f"sheet:{c.id}"
        fdir = self.out / "sheet012" / c.id
        index = fdir / "index.json"
        key = {"files": c.files_key(), "skip": c.skip, "scale": scale, "every": SHEET_EVERY,
               "tools": sha_files([HERE / "limb_pose_dump.mjs", HERE / "cast_frames.py", HERE / "contact_sheet.py"])}
        prev = self.reuse(name, key, index)
        how = f"沿用 {prev['at']}（角色檔、算圖程式都沒變）" if prev else None
        if not prev:
            wipe(fdir)
            t0 = time.time()
            d = self.dump(c, c.skeleton, "")
            code = run([PY, str(HERE / "cast_frames.py"), str(d), *c.tex_args(), "--out", str(fdir), "--every",
                        str(SHEET_EVERY), "--scale", str(scale), "--skip", ",".join(c.skip)],
                       log=self.work / f"{c.id}.sheet.log")
            if code:
                self.row("每 0.12 秒逐格表", c.id, "錯誤", f"cast_frames.py exit {code}", "重跑")
                return
            index.write_text(json.dumps({p.name: sha(p) for p in sorted(fdir.glob("*.png"))}, indent=0))
            how = f"重跑 {round(time.time() - t0)} 秒"
            self.stamp(name, key, index)
        sheets = contact_sheet.build(fdir, self.out / "sheets", prefix=f"{c.id}_012")
        n = len(json.loads(index.read_text()))
        detail = f"{n} 格（每 0.12 秒＋每段最後一格，{scale}×）→ {len(sheets)} 張原尺寸總覽要逐張看" + \
                 (f"；不含 {','.join(c.skip)}（{c.skip_why}）" if c.skip else "")
        self.row("每 0.12 秒逐格表", c.id, "要看", detail, how)
        self.look += [str(s) for s in sheets]

    # ---- layer tools (Obsidian / Delft cast) -----------------------------------------------------------------
    LAYER_TITLES = {"seam": "接縫（seam_check＋seam_summary）", "float": "浮動碎片（float_check）", "master": "靜止 vs 母圖（master_diff）"}
    LAYER_TOOLS = {"seam": ["seam_check.py", "seam_summary.py"], "float": ["float_check.py"], "master": ["master_diff.py"]}

    def layers(self, lt: dict, app: Path) -> None:
        tdir = resolve(lt.get("dir"), app)
        if not tdir or not tdir.is_dir():
            self.row("接縫／浮動碎片／母圖", "—", "未跑", f"layer_tools.dir 不存在：{lt.get('dir')}", "—")
            return
        kit = Path.home() / "tools/spine-generator-stand34"  # json_frames.ts imports its src/*.ts and spine-core
        kit_files = sorted((kit / "src").glob("*.ts")) + [kit / "node_modules/@esotericsoftware/spine-core/dist/index.js"]
        tools = sha_files(sorted(list(tdir.glob("*.py")) + list(tdir.glob("*.ts"))) + kit_files)
        odir = self.out / "layers"
        for who in lt.get("who", ["mg", "fg"]):
            cdir = tdir.parent / who
            data = {"spine_json": sha(cdir / "spine" / f"{who}.json"), "spine_images": sha_dir(cdir / "spine" / "images", ("*.png",)),
                    "layers_json": sha(cdir / "layers.json"), "layers": sha_dir(cdir / "layers", ("*.png",)),
                    "master": sha(cdir / "approved" / "full.png")}
            for kind in [k for k in ("seam", "float", "master") if k in lt.get("checks", ["seam", "float", "master"])]:
                title = self.LAYER_TITLES[kind]
                lacking = [t for t in self.LAYER_TOOLS[kind] if not (tdir / t).exists()]
                if lacking:
                    self.row(title, who, "未跑", f"{tdir} 沒有 {', '.join(lacking)}", "—")
                    continue
                name = f"layers:{who}:{kind}"
                result = odir / f"{who}_{kind}.txt"
                key = {"data": data, "tools": tools, "args": lt.get(f"{kind}_args", [])}
                prev = self.reuse(name, key, result)
                if prev:
                    how = f"沿用 {prev['at']}（圖層、骨架、工具都沒變）"
                    v = self.layer_verdict(kind, who, odir, 0)
                else:
                    t0 = time.time()
                    code = self.layer_run(kind, tdir, who, odir, lt)
                    how = f"重跑 {round(time.time() - t0)} 秒"
                    v = self.layer_verdict(kind, who, odir, code)
                    if v["verdict"] != "錯誤":
                        self.stamp(name, key, result)
                    else:
                        self.stamps.pop(name, None)
                        self.save()
                self.row(title, who, v["verdict"], v["detail"], how)
                if kind == "seam" and (odir / f"{who}_seam.jpg").exists():
                    self.look += [str(p) for p in pieces(odir / f"{who}_seam.jpg", 394, 394, self.out / "sheets", f"{who}_seam")]
                if kind == "master" and (odir / f"{who}_master").is_dir():
                    self.look += [str(p) for p in sorted((odir / f"{who}_master").glob("*.png"))]

    def layer_run(self, kind: str, tdir: Path, who: str, odir: Path, lt: dict) -> int:
        """the tools exactly as their docstrings say (anaconda python; they find ../<who>/ from their own place)."""
        odir.mkdir(parents=True, exist_ok=True)
        args = lt.get(f"{kind}_args", [])
        if kind == "seam":
            txt, jpg, summ = odir / f"{who}_seam.txt", odir / f"{who}_seam.jpg", odir / f"{who}_seam_summary.txt"
            wipe(txt, jpg, summ)
            code = run([PY, str(tdir / "seam_check.py"), who, "--sheet", str(jpg), *args], stdout=txt, log=odir / f"{who}_seam.err")
            if not code:
                code = run([PY, str(tdir / "seam_summary.py"), str(txt)], stdout=summ, log=odir / f"{who}_seam_summary.err")
            return code
        if kind == "float":
            wipe(odir / f"{who}_float.txt")
            return run([PY, str(tdir / "float_check.py"), who, *args], stdout=odir / f"{who}_float.txt", log=odir / f"{who}_float.err")
        wipe(odir / f"{who}_master.txt", odir / f"{who}_master")
        return run([PY, str(tdir / "master_diff.py"), who, str(odir / f"{who}_master"), *args],
                   stdout=odir / f"{who}_master.txt", log=odir / f"{who}_master.err")

    @staticmethod
    def layer_verdict(kind: str, who: str, odir: Path, code: int) -> dict:
        """these tools only print counts for a person to judge: a count above 0 is 要看, never a new threshold."""
        txt = odir / f"{who}_{kind}.txt"
        pat = {"seam": rf"^{re.escape(who)} seam clusters: (\d+)", "float": rf"^{re.escape(who)} floating pieces: (\d+)",
               "master": r"^(\d+) clusters"}[kind]
        m = re.search(pat, txt.read_text(), re.M) if txt.exists() else None
        if code or not m:
            err = odir / f"{who}_{kind}.err"
            return {"verdict": "錯誤", "detail": f"{kind} exit {code}：" + (err.read_text()[-300:] if err.exists() else "")}
        n = int(m.group(1))
        if kind == "seam":
            summ = odir / f"{who}_seam_summary.txt"
            groups = max(0, len(summ.read_text().splitlines()) - 1) if summ.exists() else 0
            return ({"verdict": "要看", "detail": f"{n} 群（依圖層與位置 {groups} 組，seam_summary）；每格列出的切口／被蓋住的邊"
                                                 f"逐一看圖判定，沒有解釋的群不能交件"} if n else {"verdict": "PASS", "detail": "0 群"})
        if kind == "float":
            return ({"verdict": "要看", "detail": f"{n} 塊（乾淨的骨架是 0；逐塊看是哪張圖、哪一格）"} if n
                    else {"verdict": "PASS", "detail": "0 塊"})
        return ({"verdict": "要看", "detail": f"{n} 塊和核准母圖不同（靜止畫面要逐像素等於母圖；逐塊看 {who}_master/）"} if n
                else {"verdict": "PASS", "detail": "0 塊（master_diff 本來就不列細於 2 px 的抗鋸齒邊）"})

    # ---- Claude review receipt (A16, read-only) --------------------------------------------------------------
    def review(self) -> None:
        script = HUB / "claude-review" / "pipeline.py"
        if not (HUB / "claude-review" / "pipeline-enabled.json").exists() or not script.exists():
            self.row("Claude 動畫複查（A16）", "—", "未跑", f"沒有 {script}", "—")
            return
        r = subprocess.run([PY, str(script), "--registry", str(HUB / "games.json"), "gate", "--app", str(self.app), "--json"],
                           capture_output=True, text=True, timeout=120)
        try:
            o = json.loads(r.stdout)
        except ValueError:
            self.row("Claude 動畫複查（A16）", "—", "錯誤", (r.stdout + r.stderr)[-300:], "只讀檢查")
            return
        (self.out / "review_gate.json").write_text(json.dumps(o, ensure_ascii=False, indent=1))
        status = o.get("status")
        if status in ("live", "unregistered"):
            verdict = "未涵蓋" if status == "unregistered" else "—"
            detail = "qc-hub 沒登記這款（B18：做出骨架當輪就登記）" if status == "unregistered" else "已上線，不查"
        else:
            verdict = "FAIL" if r.returncode or not o.get("ok") else ("要看" if status == "baseline" else "PASS")
            detail = o.get("detail", "") + ("；" + o["acceptance_note"] if o.get("acceptance_note") else "")
        self.row("Claude 動畫複查（A16）", "—", verdict, detail, "只讀檢查（不花 API）")


# ---------------------------------------------------------------------------------------------------------------

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("app", type=Path)
    ap.add_argument("--baseline", help="上一發布版：資料夾（upload/<Game>/frontend、備份）、.tgz、或 git:<rev>")
    ap.add_argument("--config", type=Path)
    ap.add_argument("--only", default="limb,swap,sil,sheet,layers,review")
    ap.add_argument("--force", action="store_true", help="不沿用，全部重量")
    ap.add_argument("--qa-dir", type=Path, help="結果放哪（預設 <app>/design/qa；試這支或查已上線的款時指到暫存）")
    ap.add_argument("--keep-work", action="store_true", help="留下逐格資料與輪廓比對的逐格圖（預設跑完就刪，H7）")
    ap.add_argument("--no-notify", action="store_true")
    a = ap.parse_args()

    app = a.app.resolve()
    if not app.is_dir():
        print(f"沒有 {app}", file=sys.stderr)
        return 2
    cfg, cfg_from = load_config(app, a.config.resolve() if a.config else None)
    only = set(a.only.split(","))
    qa = a.qa_dir.resolve() if a.qa_dir else app / "design" / "qa"
    out = qa / "cast"
    out.mkdir(parents=True, exist_ok=True)
    g = Gate(app, out, a.force)
    t_start = time.time()
    print(f"角色驗收：{app.name}（設定 {cfg_from}）；swap {subprocess.run(['sysctl', '-n', 'vm.swapusage'], capture_output=True, text=True).stdout.strip()}", flush=True)

    overrides = overrides_of(app)
    specs = cfg.get("characters") or registry_chars(app)
    if not cfg.get("characters") and specs:
        g.notes.append("角色清單取自 qc-hub/games.json（沒有 cast_gate.json）；盤面方向要寫進 design/cast_gate.json 才會跑手部姿勢")
    chars: list[Char] = []
    for s in specs:
        try:
            c = Char(s, app, overrides)
        except SystemExit as e:
            g.row("角色設定", s.get("id", "?"), "錯誤", str(e), "—")
            continue
        if c.problem:
            g.row("角色設定", c.id, "錯誤", c.problem, "—")
        else:
            chars.append(c)
    if not specs and only & {"limb", "sil", "sheet"}:
        g.row("角色設定", "—", "未跑", "cast_gate.json 沒有 characters、qc-hub/games.json 也沒登記這款", "—")

    base_spec = a.baseline or cfg.get("baseline")
    if not base_spec:
        up = resolve(cfg.get("upload"), app) if cfg.get("upload") else ROOT / "upload" / app.name
        if (up / "frontend").is_dir():
            base_spec = str(up / "frontend")
    base = Baseline(base_spec, app, g.work)

    steps = []
    for c in chars:
        if "limb" in only:
            steps.append(lambda c=c: g.limb(c))
    if "swap" in only:
        steps.append(g.swap)
    for c in chars:
        if "sil" in only:
            steps.append(lambda c=c: g.sil(c, base))
        if "sheet" in only:
            steps.append(lambda c=c: g.sheet(c, float(cfg.get("sheet_scale", 0.5))))
    if "layers" in only and cfg.get("layer_tools"):
        steps.append(lambda: g.layers(cfg["layer_tools"], app))
    if "review" in only:
        steps.append(g.review)
    for step in steps:
        try:
            step()
        except (RuntimeError, OSError, ValueError, subprocess.SubprocessError) as e:
            g.row("（步驟失敗）", "—", "錯誤", str(e)[-400:], "—")
    if not a.keep_work:
        wipe(g.work)  # dumps, per-frame renders, extracted baseline (H7): the evidence is the reports and sheets
    return finish(g, app, cfg, base, chars, t_start, a.no_notify, only)


def finish(g: Gate, app: Path, cfg: dict, base: Baseline, chars: list[Char], t_start: float, no_notify: bool,
           only: set[str]) -> int:
    mins = round((time.time() - t_start) / 60, 1)
    fail = [r for r in g.rows if r["verdict"] in ("FAIL", "錯誤")]
    missing = [r for r in g.rows if r["verdict"] in ("未跑", "未涵蓋")]
    same = [r for r in g.rows if r["verdict"] == "同一版"]
    if fail:
        head = f"**FAIL**：{len(fail)} 項（" + "、".join(f"{r['check']} {r['who']}" for r in fail[:6]) + "）"
        code = 1
    elif missing:
        head = f"**未完成**：沒有自動 FAIL，但 {len(missing)} 項沒涵蓋或沒跑（" + "、".join(f"{r['check']} {r['who']}" for r in missing[:6]) + "）"
        code = 3
    else:
        head = "沒有自動 FAIL；下面「要打開看的」逐張看過、「照舊人工做的」做完，才算角色驗收"
        code = 0
    if same:
        head += f"。輪廓比對 {'、'.join(r['who'] for r in same)}：基準和現在同一份檔，確認基準真的是上一發布版"
    lines = [f"# 角色驗收 {app.name}（{datetime.now().strftime('%Y-%m-%d %H:%M')}，{mins} 分鐘）", "", head, "",
             "| 檢查 | 角色 | 結果 | 細節 | 怎麼來的 |", "|---|---|---|---|---|"]
    lines += [f"| {r['check']} | {r['who']} | {r['verdict']} | {r['detail']} | {r['how']} |" for r in g.rows]
    if not cfg.get("layer_tools") and "layers" in only:
        g.notes.append("接縫／浮動碎片／母圖比對（Obsidian／Delft 的 tools/）只適用那套拆層資料夾；這款沒設定 layer_tools，"
                       "照 house-rules B8 用這款自己的拆層檢查（拆層紀錄裡寫的那幾支）")
    if g.notes:
        lines += ["", "注意："] + [f"- {n}" for n in g.notes]
    lines += ["", "## 要打開看的（原尺寸；自動檢查過了也要看）", ""]
    lines += [f"- `{p}`" for p in g.look] or ["- （沒有）"]
    lines += ["", "## 自動檢查涵蓋不到、照舊人工做的（AGENTS.md「Character art and motion acceptance」、house-rules B4–B9）", "",
              "- 每個來源圖層單獨在亮底、暗底、原生大小看：殘影、毛邊、碎片、肢體分離、袖肩重疊處描邊（紅藍染色）。",
              "- 關節（肩、肘、頸、髖、膝、腕）在每個動作的最大彎曲／伸展與過渡格：沒有直線切口、尖角、缺口、香腸分節；修輪廓後每層 alpha 對修前原稿相減逐塊看。",
              "- 一隻被點出某部位有問題，另一隻（MG／FG）同部位一起查；修一個部件，被它露出來的鄰居也要看（輪廓比對每一群）。",
              "- 遊戲裡桌機＋直式手機實際試玩：MG／FG、角色反應、轉場、feature cut-in；破口、殘影、裁切、接縫；留截圖與新舊對照。",
              "- Claude API 複查（B18b）：改了骨架／圖要跑 `qc-hub/claude-review/pipeline.py after-render <game-id>`，報告逐項確認。",
              "- 來源層、合成 full、Spine images、runtime 裁圖、upload 包是同一版；不拿舊預覽當新版證據。",
              "- 遊戲不播、改播手繪逐格的動作（略過的那幾段）：手繪逐格自己的逐格檢查。"]
    if any(r["verdict"] == "未涵蓋" for r in g.rows):
        lines.append("- 「未涵蓋」的角色（mesh 等）：照 B8 用正式 rig 或遊戲錄影每 0.12 秒逐張看，換圖前後各兩格。")
    (g.out / "SUMMARY.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines), flush=True)
    if not no_notify:
        notify(f"角色驗收 {app.name}", re.sub(r"\*", "", head)[:120] + f"（{mins} 分）")
    return code


if __name__ == "__main__":
    sys.exit(main())
