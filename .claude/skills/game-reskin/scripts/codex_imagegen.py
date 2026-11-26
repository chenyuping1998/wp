#!/usr/bin/env python3
"""Have Codex (the CLI bundled with the ChatGPT app) generate images directly, no pasting.

Stone's rule F1 still holds: Codex only generates. This script only replaces the
"Stone pastes the order into Codex" step (house-rules F1, 2026-11-25). Claude still
splits, aligns, underpaints, checks and accepts.

How it works
- Runs `codex exec` read-only, outside the project (so stake-engine/AGENTS.md is not
  loaded), on Stone's ChatGPT login (no API key). Codex uses its built-in image_gen tool.
- One Codex call per item; that call makes all of the item's candidates (each call
  first loads ~120k tokens of skills, so batching the candidates saves quota).
- Images are copied byte-for-byte from ~/.codex/generated_images/... to the out dir as
  <stem>-a.png, <stem>-b.png ... and recorded in <out>/manifest.json.
- Every image is checked against Codex's own record of the generation (session log
  ~/.codex/sessions/.../*<thread id>.jsonl, item kind image_gen.generation): the prompt the
  image model got must equal the prompt file, the reference images it got must be exactly
  ours (path + sha256, in order), status completed, file in this call's own folder.
  Anything else is not used: it goes to <out>/_rejected/ with the reason.
- Strictly one at a time (8 GB Mac; never run two of these in parallel).
- When a run ends it posts a Mac notification (set CODEX_IMAGEGEN_NO_NOTIFY=1 to silence).

Usage
  python3 codex_imagegen.py one --prompt prompts/h1.txt --ref refs/style.png -n 2 --out-dir delivery
  python3 codex_imagegen.py batch art/<order>/items.md --out-dir art/<order>/delivery [--only h1-tulip,h2-windmill]
  add --dry-run to print the plan without calling Codex.

items.md: a markdown table; columns found by header: 提示詞 (prompt file, required),
候選 / 張數 / 數量 (how many; required, or pass --each N), 參考圖 or 輸入圖 (comma-separated
images), 畫布 (W×H, optional).
Prompt files are looked up next to items.md, then in prompts/; images next to items.md,
then in refs/ and inputs/.

Existing outputs are never overwritten: only the missing letters are generated.
A candidate drawn from an older prompt file or input image (sha256 in manifest.json differs)
is stale: it is moved to <out>/_superseded/<timestamp>/ and redrawn (--keep-stale only warns).
--force redraws everything (old files also kept in _superseded).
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
import tempfile
import time
from pathlib import Path

DEFAULT_CODEX = "/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex"
GEN_DIR = Path.home() / ".codex" / "generated_images"
SESSIONS_DIR = Path.home() / ".codex" / "sessions"
LETTERS = "abcdefghij"

WRAPPER = """Generate images with your built-in image generation tool image_gen.imagegen (tools.image_gen__imagegen in code mode).
Do not run shell commands. Do not read, create, move, copy or edit any files. Do not post-process the images.
Call the tool exactly {n} time(s), one image per call. In every call pass:
- prompt: the PROMPT text below, exactly as written, character for character. Do not rewrite, shorten, translate, summarise or add to it.
{refs_rule}
- transparent_background: {transparent}
{note}When finished, reply with only the absolute file paths of the {n} generated image(s), one per line, nothing else.

PROMPT:
<<<
{prompt}
>>>
"""


def codex_bin() -> str:
    c = os.environ.get("CODEX_BIN") or DEFAULT_CODEX
    if Path(c).exists():
        return c
    found = shutil.which("codex")
    if found:
        return found
    sys.exit(f"Codex CLI not found (looked at {c} and PATH). Is the ChatGPT app installed?")


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def image_info(p: Path) -> dict:
    try:
        from PIL import Image
    except ImportError:
        return {}
    with Image.open(p) as im:
        info = {"width": im.size[0], "height": im.size[1], "mode": im.mode}
        if "A" in im.mode:
            h = im.getchannel("A").histogram()
            info["transparent_share"] = round(h[0] / (im.size[0] * im.size[1]), 3)
    return info


def parse_size(text: str):
    m = re.search(r"(\d{3,4})\s*[x×]\s*(\d{3,4})", text or "")
    return (int(m.group(1)), int(m.group(2))) if m else None


def resolve(base: Path, name: str, subdirs) -> Path:
    name = name.strip().strip("`").strip()
    cands = [base / name] + [base / d / name for d in subdirs]
    for c in cands:
        if c.exists():
            return c.resolve()
    sys.exit(f"File not found: {name} (looked in {', '.join(str(c.parent) for c in cands)})")


def parse_items(items_md: Path, each=None):
    rows, header = [], None
    for line in items_md.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if header is None:
            header = cells
            continue
        if all(set(c) <= set("-: ") for c in cells):
            continue
        rows.append(dict(zip(header, cells)))
    if not header:
        sys.exit(f"No table in {items_md}")

    def col(*keys):
        for h in header:
            if any(k in h for k in keys):
                return h
        return None

    c_prompt, c_n = col("提示詞"), col("候選", "張數", "數量")
    c_refs, c_size = col("參考圖", "輸入圖"), col("畫布")
    if not c_prompt:
        sys.exit(f"{items_md}: no 提示詞 column (header: {header})")
    if not c_n and each is None:
        # never guess how many images an order wants (2026-11-25: a 張數 column was missed → 8 of 18)
        sys.exit(f"{items_md}: no 候選/張數 column (header: {header}); pass --each N if every row wants N")
    base = items_md.parent
    items = []
    for r in rows:
        prompt = resolve(base, r[c_prompt], ["prompts"])
        refs = []
        if c_refs and r.get(c_refs, "").strip() not in ("", "—", "-"):
            refs = [resolve(base, x, ["refs", "inputs"]) for x in re.split(r"[,，、]", r[c_refs]) if x.strip()]
        if c_n:
            m = re.search(r"\d+", r.get(c_n, ""))
            if not m:
                sys.exit(f"{items_md}: row {r.get(c_prompt)} has no number in {c_n!r}")
            n = int(m.group())
        else:
            n = each
        size = parse_size(r.get(c_size, "")) if c_size else None
        items.append({"prompt": prompt, "refs": refs, "n": n, "size": size, "stem": prompt.stem})
    return items


def run_codex(prompt_text: str, refs, n: int, note: str, log_base: Path, effort: str, timeout: int,
              transparent: bool = False):
    if refs:
        refs_rule = ("- referenced_image_paths: " + json.dumps([str(r) for r in refs]) +
                     " (exactly these paths, in this order; they are also attached so you can see them). "
                     "How to use these images is stated in the PROMPT.")
    else:
        refs_rule = "- do not pass referenced_image_paths or num_last_images_to_include."
    msg = WRAPPER.format(n=n, refs_rule=refs_rule, transparent="true" if transparent else "false",
                         note=(note.strip() + "\n") if note else "", prompt=prompt_text.strip())
    work = Path(tempfile.mkdtemp(prefix="codex-imagegen-"))
    last = work / "last.txt"
    # not --ephemeral: the session log (~/.codex/sessions/.../*<thread>.jsonl) is how we check what
    # Codex actually passed to the image tool.
    cmd = [codex_bin(), "exec", "-C", str(work), "--skip-git-repo-check",
           "-s", "read-only", "-c", f"model_reasoning_effort={effort}", "-c", "approval_policy=never",
           "--json", "-o", str(last)]
    for r in refs:
        cmd += ["-i", str(r)]  # -i takes several values: the prompt must come after "--"
    cmd += ["--", msg]
    log_base.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.time() - 1
    with open(log_base.with_suffix(".jsonl"), "w") as out, open(log_base.with_suffix(".stderr.txt"), "w") as err:
        try:
            rc = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=out, stderr=err, timeout=timeout).returncode
        except subprocess.TimeoutExpired:
            rc = "timeout"
    reply = last.read_text(encoding="utf-8") if last.exists() else ""
    log_base.with_suffix(".reply.txt").write_text(reply, encoding="utf-8")
    log_base.with_suffix(".request.txt").write_text(msg, encoding="utf-8")
    shutil.rmtree(work, ignore_errors=True)

    thread = None
    for line in log_base.with_suffix(".jsonl").read_text(encoding="utf-8").splitlines():
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if ev.get("type") == "thread.started" and ev.get("thread_id"):
            thread = ev["thread_id"]
            break
    accepted, rejected = verify_generations(thread, prompt_text, refs, transparent)
    if not thread:
        rejected.append((None, "no thread id in the Codex log"))
    return rc, accepted, rejected, time.time() - t0


def session_log(thread: str):
    hits = sorted(SESSIONS_DIR.rglob(f"*{thread}.jsonl")) if thread else []
    return hits[0] if hits else None


def verify_generations(thread, prompt_text: str, refs, transparent: bool):
    """Check every image this Codex call made against Codex's own record of the generation.

    The session log holds one item per generated image (kind image_gen.generation) with
    revisedPrompt (what the image model actually got), inputImages (path + sha256 of every
    reference it actually got), transparentBackground, status and savedPath. An image is
    accepted only if all of these match what we asked for; anything else goes to rejected
    with the reason. No log = nothing accepted (fail loud if Codex changes its log format).
    """
    accepted, rejected = [], []
    log = session_log(thread)
    if not log:
        if thread:
            rejected.append((None, f"no Codex session log for thread {thread}"))
        return accepted, rejected
    want_prompt = prompt_text.strip()
    want_refs = [(str(r), sha256(Path(r))) for r in refs]
    seen = set()
    for line in log.read_text(encoding="utf-8").splitlines():
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        pl = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
        it = pl.get("item") if isinstance(pl.get("item"), dict) else {}
        if it.get("kind") != "image_gen.generation" or it.get("id") in seen:
            continue
        seen.add(it.get("id"))
        saved = Path(it["savedPath"]) if it.get("savedPath") else None
        why = []
        if it.get("status") != "completed" or it.get("failure"):
            why.append(f"status {it.get('status')} {it.get('failure') or ''}".strip())
        if not saved or not saved.exists() or saved.parent != GEN_DIR / thread:
            why.append(f"image file missing or outside this call's folder: {saved}")
        if (it.get("revisedPrompt") or "").strip() != want_prompt:
            why.append("prompt the image model got differs from the prompt file")
        got_refs = [(str(x.get("path")), x.get("sha256")) for x in (it.get("inputImages") or [])]
        if got_refs != want_refs:
            why.append(f"reference images the model got {[Path(g[0]).name for g in got_refs]} "
                       f"!= asked {[Path(w[0]).name for w in want_refs]} (path+sha256, in order)")
        if bool(it.get("transparentBackground")) != bool(transparent):
            why.append(f"transparent_background {it.get('transparentBackground')} != {transparent}")
        record = {"generation_id": it.get("generationId"), "codex_item": it.get("id"),
                  "session_log": str(log), "prompt_verbatim": "prompt the image model got differs" not in " ".join(why),
                  "input_images": [{"path": g[0], "sha256": g[1]} for g in got_refs]}
        if why:
            rejected.append((saved, "; ".join(why), record))
        else:
            accepted.append((saved, record))
    if not seen:
        rejected.append((None, f"no image_gen.generation record in {log}"))
    return accepted, rejected


def load_manifest(path: Path) -> dict:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {"generator": "Codex built-in image_gen via codex_imagegen.py (codex exec, ChatGPT login)",
            "postprocessing": "none; PNGs are the original generated bytes", "images": []}


def save_manifest(path: Path, man: dict, entries):
    by_name = {e["filename"]: e for e in man.get("images", [])}
    for e in entries:
        by_name[e["filename"]] = e
    man["images"] = sorted(by_name.values(), key=lambda e: e["filename"])
    man["count"] = len(man["images"])
    path.write_text(json.dumps(man, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def stale_reason(entry, item):
    """Why an existing candidate no longer matches its order, or None. Unknown history = None."""
    if not entry:
        return None
    ps = entry.get("prompt_sha256")
    if ps and ps != sha256(item["prompt"]):
        return "prompt file changed since it was drawn"
    got = entry.get("input_images")
    if got is not None:
        want = [(str(r), sha256(Path(r))) for r in item["refs"]]
        if [(g.get("path"), g.get("sha256")) for g in got] != want:
            return "input/reference image changed since it was drawn"
    return None


def do_item(item, out_dir: Path, args) -> bool:
    stem, n = item["stem"], item["n"]
    if n > len(LETTERS):
        sys.exit(f"{stem}: {n} candidates is too many")
    targets = [out_dir / f"{stem}-{LETTERS[i]}.png" for i in range(n)]
    # An existing file only counts as done if it was drawn from the CURRENT prompt and input images
    # (2026-11-25: inputs were redone mid-run and 8 stale images were taken as finished).
    entries_now = {e["filename"]: e for e in load_manifest(out_dir / "manifest.json").get("images", [])}
    retire = []
    for t in targets:
        if not t.exists():
            continue
        if args.force:
            retire.append((t, "--force"))
            continue
        why = stale_reason(entries_now.get(t.name), item)
        if why:
            print(f"[stale] {t.name}: {why}" + ("" if args.keep_stale else " → redraw"), flush=True)
            if not args.keep_stale:
                retire.append((t, why))
    if retire and not args.dry_run:
        keep = out_dir / "_superseded" / time.strftime("%Y%m%d-%H%M%S")
        keep.mkdir(parents=True, exist_ok=True)
        for t, why in retire:
            shutil.move(str(t), keep / t.name)
            (keep / (t.stem + ".txt")).write_text(why + "\n", encoding="utf-8")
    retired = {t for t, _ in retire}
    missing = [t for t in targets if not t.exists() or t in retired]
    if not missing:
        print(f"[skip] {stem}: all {n} already in {out_dir}")
        return True
    refs_txt = ", ".join(r.name for r in item["refs"]) or "none"
    print(f"[{'plan' if args.dry_run else 'run '}] {stem}: {len(missing)} image(s) → "
          f"{', '.join(t.name for t in missing)}; refs: {refs_txt}", flush=True)
    if args.dry_run:
        return True

    prompt_text = item["prompt"].read_text(encoding="utf-8")
    prompt_sha = sha256(item["prompt"])
    size = item.get("size") or parse_size(prompt_text)
    got, tries, secs_total = [], 0, 0.0
    while len(got) < len(missing) and tries <= args.retries:
        need = len(missing) - len(got)
        log = out_dir / ".codex-logs" / f"{stem}-{time.strftime('%Y%m%d-%H%M%S')}"
        rc, ok, bad, secs = run_codex(prompt_text, item["refs"], need, args.note, log, args.effort,
                                      args.timeout, args.transparent)
        secs_total += secs
        got += ok[:need]
        tries += 1
        for b in bad:
            src, why = b[0], b[1]
            print(f"   ✗ rejected {src.name if src else '(no image)'}: {why}", flush=True)
            if src and src.exists():
                rej = out_dir / "_rejected"
                rej.mkdir(exist_ok=True)
                shutil.copy2(src, rej / f"{stem}-{src.stem}.png")
                (rej / f"{stem}-{src.stem}.txt").write_text(why + "\n", encoding="utf-8")
        if len(ok) < need:
            print(f"   ! {len(ok)}/{need} verified (exit {rc}); log {log}.jsonl", flush=True)

    entries = []
    for (src, record), dst in zip(got, missing):
        shutil.copy2(src, dst)
        info = image_info(dst)
        e = {"filename": dst.name,
             "prompt_file": os.path.relpath(item["prompt"], out_dir),
             "references": [os.path.relpath(r, out_dir) for r in item["refs"]],
             "index": LETTERS.index(dst.stem.rsplit("-", 1)[1]),
             "sha256": sha256(dst), "generation_source": str(src), **record,
             "prompt_sha256": prompt_sha,
             "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
        if size:
            e["requested_width"], e["requested_height"] = size
        e.update({k: info[k] for k in ("width", "height", "transparent_share") if k in info})
        if size and "width" in info:
            e["requested_size_match"] = (info["width"], info["height"]) == tuple(size)
        entries.append(e)
        extra = f", {info['transparent_share']:.0%} transparent" if "transparent_share" in info else ""
        print(f"   ✓ {dst.name} {info.get('width')}×{info.get('height')}{extra}", flush=True)
        if size and "width" in info:
            want = (size[0] > size[1]) - (size[0] < size[1])
            got_o = (info["width"] > info["height"]) - (info["width"] < info["height"])
            if want != got_o:
                e["orientation_flipped"] = True
                print(f"   ! {dst.name}: asked {size[0]}×{size[1]} but got {info['width']}×{info['height']} "
                      f"(orientation flipped: check the composition, retake if it does not fit)", flush=True)
    if entries:
        mpath = out_dir / "manifest.json"
        save_manifest(mpath, load_manifest(mpath), entries)
    print(f"   {len(entries)}/{len(missing)} in {secs_total:.0f} s", flush=True)
    return len(entries) == len(missing)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="mode", required=True)
    one = sub.add_parser("one", help="one prompt file")
    one.add_argument("--prompt", required=True, type=Path)
    one.add_argument("--ref", action="append", default=[], type=Path, help="reference/input image (repeatable)")
    one.add_argument("-n", type=int, default=1, help="candidates")
    one.add_argument("--name", help="output stem (default: prompt file name)")
    bat = sub.add_parser("batch", help="every row of an items.md table, in order")
    bat.add_argument("items", type=Path)
    bat.add_argument("--only", help="comma-separated stems")
    bat.add_argument("--each", type=int, help="images per row when items.md has no 候選/張數 column")
    for p in (one, bat):
        p.add_argument("--out-dir", required=True, type=Path)
        p.add_argument("--note", default="", help="extra instruction line added before the prompt")
        p.add_argument("--effort", default="low", help="Codex reasoning effort for the wrapper turn")
        p.add_argument("--timeout", type=int, default=1800, help="seconds per Codex call")
        p.add_argument("--retries", type=int, default=1, help="extra calls for images Codex did not return")
        p.add_argument("--force", action="store_true", help="regenerate existing letters (old files kept)")
        p.add_argument("--transparent", action="store_true", help="ask for a transparent background")
        p.add_argument("--keep-stale", action="store_true",
                       help="only warn about candidates drawn from an older prompt/input instead of redrawing")
        p.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if args.mode == "one":
        prompt = args.prompt.resolve()
        if not prompt.exists():
            sys.exit(f"No such prompt file: {prompt}")
        for r in args.ref:
            if not r.exists():
                sys.exit(f"No such image: {r}")
        items = [{"prompt": prompt, "refs": [r.resolve() for r in args.ref], "n": args.n,
                  "size": None, "stem": args.name or prompt.stem}]
    else:
        items = parse_items(args.items.resolve(), args.each)
        if args.only:
            want = {s.strip() for s in args.only.split(",")}
            unknown = want - {i["stem"] for i in items}
            if unknown:
                sys.exit(f"--only: not in {args.items}: {', '.join(sorted(unknown))}")
            items = [i for i in items if i["stem"] in want]

    out_dir = args.out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    total = sum(i["n"] for i in items)
    print(f"{len(items)} item(s), up to {total} image(s) → {out_dir}" + ("  (dry run)" if args.dry_run else ""), flush=True)
    failed = [i["stem"] for i in items if not do_item(i, out_dir, args)]
    if not args.dry_run:
        have = sum(1 for i in items for k in range(i["n"]) if (out_dir / f"{i['stem']}-{LETTERS[k]}.png").exists())
        rej = len(list((out_dir / "_rejected").glob("*.png"))) if (out_dir / "_rejected").exists() else 0
        where = out_dir.parent.name if out_dir.name == "delivery" else out_dir.name
        notify("Codex 生圖完成" if not failed else "Codex 生圖未完成",
               f"{where}：{have}/{total} 張" + (f"，退回 {rej} 張" if rej else "") +
               (f"，缺 {', '.join(failed)}" if failed else ""))
    if failed:
        print(f"INCOMPLETE: {', '.join(failed)}")
        sys.exit(1)
    print("done")


def notify(title: str, body: str):
    """Mac notification when a run ends (Stone 11-25: notify when the drawing is done)."""
    if sys.platform != "darwin" or os.environ.get("CODEX_IMAGEGEN_NO_NOTIFY"):
        return
    esc = lambda t: t.replace("\\", "\\\\").replace('"', '\\"')
    subprocess.run(["osascript", "-e", f'display notification "{esc(body)}" with title "{esc(title)}" sound name "Glass"'],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


if __name__ == "__main__":
    main()
