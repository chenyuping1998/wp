#!/usr/bin/env python
"""PNG → 無損 WebP，逐像素驗證完全相同才替換（畫面零變化）。

用法（在 E:\\stake\\wp 下）：
  python .claude/skills/load-speed/scripts/lossless_webp.py apps/<款>            # 只試算，不改任何檔
  python .claude/skills/load-speed/scripts/lossless_webp.py apps/<款> --apply    # 轉檔＋改引用＋刪 PNG
  選項：--min-kb 40（小於這個不處理）  --min-save 10（省不到 10% 不換）  --only <子字串>（只處理路徑含它的）

保證：
  - WebP 用 lossless + exact（連全透明像素的 RGB 都保留），解回來 RGBA 必須和 PNG 逐 byte 相同，否則跳過。
  - 帶 iCCP 的照樣寫進 WebP；只有 gAMA/cHRM 卻沒有 sRGB 的跳過（瀏覽器可能套伽瑪，換格式會偏色）。
  - 16-bit PNG 跳過（WebP 只有 8-bit）。
  - 引用只改「字面上寫出檔名」的地方（src 的 .svelte/.ts/.js/.json/.css/.html，static 的 .json/.atlas）。
    找不到字面引用（可能是 `${name}.png` 動態拼）或 static 裡有同名檔 → 跳過，不碰。
  - 同一行有 ${ 或 + '.png' 這種拼接的也跳過。
重跑 design/ 下的產生器會再吐出 PNG 並蓋回引用：產生器重跑後要再跑本腳本。
"""
import argparse, io, json, os, re, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from PIL import Image

TEXT_SRC = {'.svelte', '.ts', '.js', '.mjs', '.json', '.css', '.html'}
TEXT_STATIC = {'.json', '.atlas'}


def png_ok(path: Path):
    im = Image.open(path)
    info = im.info
    if im.mode in ('I;16', 'I;16B', 'I', 'F') or 'I;16' in im.mode:
        return None, '16-bit'
    raw = path.read_bytes()
    has_srgb, has_gama = b'sRGB' in raw[:4096], (b'gAMA' in raw[:4096] or b'cHRM' in raw[:4096])
    if has_gama and not has_srgb and 'icc_profile' not in info:
        return None, 'gAMA/cHRM 無 sRGB'
    return im, None


def to_rgba_bytes(im: Image.Image):
    return im.convert('RGBA').tobytes()


def encode(path: Path, method: int = 4):
    im, why = png_ok(path)
    if im is None:
        return None, why
    icc = im.info.get('icc_profile')
    src = im.convert('RGBA')
    has_alpha = src.getextrema()[3][0] < 255
    out = src if has_alpha else src.convert('RGB')
    buf = io.BytesIO()
    kw = dict(format='WEBP', lossless=True, exact=True, quality=100, method=method)
    if icc:
        kw['icc_profile'] = icc
    out.save(buf, **kw)
    data = buf.getvalue()
    back = Image.open(io.BytesIO(data))
    if to_rgba_bytes(back) != src.tobytes() or back.size != src.size:
        return None, '解碼後像素不同'
    return data, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('app')
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--min-kb', type=float, default=40)
    ap.add_argument('--min-save', type=float, default=10)
    ap.add_argument('--only', default='')
    ap.add_argument('--method', type=int, default=4, help='0-6，越大越小越慢；都是無損')
    ap.add_argument('--jobs', type=int, default=max(1, (os.cpu_count() or 2) - 1))
    a = ap.parse_args()

    app = Path(a.app).resolve()
    static = app / 'static'
    pngs = [p for p in static.rglob('*.png') if p.stat().st_size >= a.min_kb * 1024 and a.only in p.as_posix()]

    # 引用來源檔
    texts = {}
    for p in (app / 'src').rglob('*'):
        if p.is_file() and p.suffix in TEXT_SRC:
            texts[p] = p.read_text('utf8', errors='replace')
    for p in static.rglob('*'):
        if p.is_file() and p.suffix in TEXT_STATIC:
            texts[p] = p.read_text('utf8', errors='replace')

    names = {}
    for p in static.rglob('*'):
        if p.is_file():
            names.setdefault(p.name.lower(), []).append(p)

    plus_png = re.compile(r"\+\s*['\"]\.png")
    dyn_lines = [ln for f, t in texts.items() if f.suffix not in ('.json', '.atlas') for ln in t.splitlines()
                 if len(ln) < 2000 and ('${' in ln or plus_png.search(ln))]
    before = after = 0
    done, skipped, cands = [], [], []
    for png in sorted(pngs, key=lambda p: -p.stat().st_size):
        rel = png.relative_to(static).as_posix()
        base, stem = png.name, png.stem
        webp_name = stem + '.webp'
        if len(names.get(base.lower(), [])) > 1:
            skipped.append((rel, 'static 有同名檔')); continue
        if (png.parent / webp_name).exists():
            skipped.append((rel, '已有同名 .webp')); continue
        pat = re.compile(r'(?<![\w.-])' + re.escape(base) + r'(?![\w])')
        refs = [f for f, t in texts.items() if pat.search(t)]
        if not refs:
            skipped.append((rel, '沒有字面引用（可能動態路徑或未引用）')); continue
        dyn = any(stem in line and base not in line for line in dyn_lines)
        if dyn:
            skipped.append((rel, '有拼接路徑引用')); continue
        cands.append((png, rel, webp_name, pat, refs))

    print(f'== {app.name}：{len(cands)} 檔要編碼（method {a.method}，{a.jobs} 核）', flush=True)
    with ProcessPoolExecutor(a.jobs) as ex:
        futs = [ex.submit(encode, c[0], a.method) for c in cands]
        for i, ((png, rel, webp_name, pat, refs), fut) in enumerate(zip(cands, futs), 1):
            data, why = fut.result()
            print(f'  [{i}/{len(cands)}] {rel}', flush=True)
            if data is None:
                skipped.append((rel, why)); continue
            s0, s1 = png.stat().st_size, len(data)
            if (1 - s1 / s0) * 100 < a.min_save:
                skipped.append((rel, f'只省 {(1 - s1 / s0) * 100:.0f}%')); continue
            before += s0; after += s1
            done.append((rel, s0, s1, [str(f.relative_to(app)) for f in refs]))
            if a.apply:
                (png.parent / webp_name).write_bytes(data)
                for f in refs:
                    texts[f] = pat.sub(webp_name, texts[f])
                    f.write_text(texts[f], 'utf8', newline='')
                png.unlink()

    mode = '已套用' if a.apply else '試算（加 --apply 才會改）'
    print(f'== {app.name}  {mode}')
    for rel, s0, s1, refs in done:
        print(f'  {rel}  {s0/1024:.0f}KB → {s1/1024:.0f}KB  (-{(1-s1/s0)*100:.0f}%)  引用: {", ".join(refs)}')
    print(f'  可換 {len(done)} 檔：{before/1048576:.2f}MB → {after/1048576:.2f}MB，省 {(before-after)/1048576:.2f}MB')
    if skipped:
        print(f'  跳過 {len(skipped)} 檔：')
        for rel, why in skipped[:40]:
            print(f'    - {rel}：{why}')
    if a.apply and done:
        print('  記得：重 build；再跑 check_load_weight.mjs 對照前後。')


if __name__ == '__main__':
    main()
