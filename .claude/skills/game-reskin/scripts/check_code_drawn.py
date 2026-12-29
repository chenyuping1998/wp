#!/usr/bin/env python3
"""Code-drawn UI the player sees (house-rules H1c, Tunnel Teller v22 rejected 12-11: "Low quality assets").

v22 shipped a flat paper fill as the peak of every transition, pixi round rects as the RESPINS warning plate and the
STOP block, stroked circles as the stamp ring, the paytable as white CSS cards with a tan line, and the popup close as
the system font's bare "×". Each was replaced by painted art in front v23. This check FAILs when any of them is back.

    python3 check_code_drawn.py --src <app>/src          (preflight A21)
    python3 check_code_drawn.py --package <upload/<Game>/frontend>   (preflight B18)

Source (A21), FAIL:
  plate   a pixi <Graphics> that draws roundRect()/rect() and is neither a mask (isMask) nor a hit area (fills at
          alpha <= 0.01 only)
  ring    a visible <Graphics> that strokes a circle()
  card    a CSS rule with a white background and a solid border (the white "card")
  close   no .close-button rule with a painted background (url() or var(--...)): the shared popup's bare ×
  wipe    a transition (*Transition*.svelte) whose full-screen colour fill has no painted sprite in the same block
Source, WARN: other visible code-drawn icons (poly / ellipse / line glyphs) - list them; replace when there is art.
              range: an <input type="range"> drawn by the browser (bare line and dot) in a game-local component (12-11).
A block can opt out with a "paint-ok: <reason>" comment inside it (dust particles, debug outlines).

Package (B18) can only see the CSS and the bundle's strings: it FAILs on the white card and on a missing painted
close button; the Graphics and the transition are checked on the source (A21), and preflight B? (staged is current)
ties the package to that source.

Does not cover "Poor animations": that tag is judged on film, not here.
Exit code: 1 if anything FAILs.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

WHITE_BG = r"background(?:-color)?\s*:\s*(?:#fff\b|#ffffff\b|white\b)"
SOLID_BORDER = r"border\s*:[^;}]*\bsolid\b"
RULE = re.compile(r"([^{}]+)\{([^{}]*)\}")


def white_cards(text: str):
    """CSS rules with a white background and a solid border, unless another rule for the same class paints it
    (border-image) - Tunnel's buy cards keep the old white rule underneath their painted ticket override"""
    rules = [(m.start(), m.group(1).strip(), m.group(2)) for m in RULE.finditer(text)]
    for pos, sel, body in rules:
        if not (re.search(WHITE_BG, body, re.I) and re.search(SOLID_BORDER, body, re.I)):
            continue
        cls = lambda t: {c for c in re.findall(r"\.([A-Za-z_][\w-]*)", t) if not c.startswith("svelte-")}  # svelte's scope hash is shared by the whole file
        classes = cls(sel)
        if classes and any("border-image" in b and classes & cls(s2)
                                           for _, s2, b in rules):
            continue
        yield pos, sel[-40:] + " {" + body.strip()[:60]
CLOSE_RULE = re.compile(r"\.close-button[^{]*\{([^}]*)\}")
PAINTED = re.compile(r"background(?:-image)?\s*:[^;}]*(?:url\(|var\(--)")
ALPHA = re.compile(r"alpha\s*:\s*([0-9.]+)")


def graphics_blocks(text: str):
    """each <Graphics ...> element's own text (attributes + draw callback), with its line number"""
    i = 0
    while True:
        i = text.find("<Graphics", i)
        if i < 0:
            return
        ends = [e for e in (text.find("/>", i), text.find("</Graphics>", i)) if e >= 0]
        end = min(ends) if ends else len(text)
        yield text.count("\n", 0, i) + 1, text[i:end]
        i = end


def check_source(src: Path) -> list[tuple[str, str, str]]:
    out: list[tuple[str, str, str]] = []
    close_ok = False
    every = {f: f.read_text(encoding="utf-8", errors="replace") for f in src.rglob("*") if f.suffix in (".svelte", ".ts", ".js")}
    for f in sorted(p for p in every if p.suffix == ".svelte"):
        text = every[f]
        rel = str(f.relative_to(src.parent))
        # a component nobody imports never reaches the player (Tunnel's v1 gameUi/ kit still sits in the tree)
        if f.name not in ("App.svelte", "+page.svelte", "+layout.svelte") and not f.name.startswith("+") and \
                not any(("/" + f.name) in t for g, t in every.items() if g != f):
            continue
        for line, block in graphics_blocks(text):
            if "isMask" in block or "paint-ok" in block:
                continue
            fills = [float(a) for a in ALPHA.findall(block)]
            if "stroke(" not in block and fills and max(fills) <= 0.01:
                continue  # an invisible hit area
            if re.search(r"\.(?:roundRect|rect)\(", block):
                out.append(("FAIL", "plate", f"{rel}:{line} 程式畫的牌面（roundRect／rect）"))
            elif re.search(r"\.circle\(", block) and "stroke(" in block:
                out.append(("FAIL", "ring", f"{rel}:{line} 程式畫的圈（circle＋stroke）"))
            elif re.search(r"\.(?:poly|ellipse|circle|moveTo)\(", block):
                out.append(("WARN", "icon", f"{rel}:{line} 程式畫的小圖示或線"))
        for pos, what in white_cards(text):
            line = text.count("\n", 0, pos) + 1
            out.append(("FAIL", "card", f"{rel}:{line} 白底＋實線框的 CSS 卡片 {what}"))
        # 12-11 Hairpin Heat: the settings panel's volume sliders were the browser's bare range line and dot next to the
        # painted meter in the bar menu. Painted = the input is hidden over a drawn meter (opacity 0) or its track / thumb
        # wear a url() / var(--...) background.
        for m in re.finditer(r'type="range"', text):
            painted = re.search(r"\{[^{}]*opacity\s*:\s*0\s*;[^{}]*\}", text) and "appearance: none" in text or \
                re.search(r"::-(?:webkit|moz)-(?:slider|range)-(?:runnable-track|thumb|track)[^{]*\{[^}]*(?:url\(|var\(--)", text)
            if not painted and "paint-ok" not in text:
                line = text.count("\n", 0, m.start()) + 1
                out.append(("WARN", "range", f"{rel}:{line} 瀏覽器原生的滑桿（細線＋圓點）：用手繪的條＋把手，原生 range 透明蓋在上面"))
        for m in CLOSE_RULE.finditer(text):
            if PAINTED.search(m.group(1)):
                close_ok = True
        if "Transition" in f.name:
            for m in re.finditer(r"<Rectangle[^>]*width=\{canvas\.width\}[^>]*height=\{canvas\.height\}[^>]*backgroundColor", text):
                tail = text[m.end():]
                stop = tail.find("{/if}")
                block = tail[: stop if stop >= 0 else 400]
                if "<Sprite" not in block and "paint-ok" not in block:
                    line = text.count("\n", 0, m.start()) + 1
                    out.append(("FAIL", "wipe", f"{rel}:{line} 轉場最高點是整片純色（同一段沒有手繪圖）"))
    if not close_ok:
        out.append(("FAIL", "close", "沒有 .close-button 的手繪底（background: url()／var(--…)）：彈窗關閉是系統字的 ×"))
    # the shared settings panel (components-ui-html ModalSettings -> ModalSettingsSound) draws its volume sliders with
    # the browser's bare range: a game that imports it unchanged shows them (Hairpin Heat made a local painted copy 12-11)
    for f, text in every.items():
        m = re.search(r"import\s+ModalSettings\s+from\s+['\"]components-ui-html/src/components/ModalSettings\.svelte['\"]", text)
        if m:
            line = text.count("\n", 0, m.start()) + 1
            out.append(("WARN", "range", f"{f.relative_to(src.parent)}:{line} 設定面板用共用的 ModalSettings：音量是瀏覽器原生的細線＋圓點"
                                         "（照 HairpinHeat 的 ModalSettings／ModalSettingsSound 做本款手繪版）"))
    return out


def check_package(fe: Path) -> list[tuple[str, str, str]]:
    out: list[tuple[str, str, str]] = []
    close_ok = False
    files = [p for p in fe.rglob("*") if p.suffix in (".css", ".js", ".html") and p.is_file()]
    for p in files:
        text = p.read_text(encoding="utf-8", errors="replace")
        for _, what in white_cards(text):
            out.append(("FAIL", "card", f"{p.relative_to(fe)} 白底＋實線框的 CSS 卡片 {what}"))
        for m in CLOSE_RULE.finditer(text):
            if PAINTED.search(m.group(1)):
                close_ok = True
    if not close_ok:
        out.append(("FAIL", "close", "上傳包裡沒有 .close-button 的手繪底：彈窗關閉是系統字的 ×"))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", type=Path)
    ap.add_argument("--package", type=Path)
    a = ap.parse_args()
    rows = check_source(a.src) if a.src else check_package(a.package)
    for lvl, kind, msg in rows:
        print(lvl, kind, msg)
    fails = sum(1 for r in rows if r[0] == "FAIL")
    print(f"code-drawn: {fails} FAIL, {sum(1 for r in rows if r[0] == 'WARN')} WARN")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
