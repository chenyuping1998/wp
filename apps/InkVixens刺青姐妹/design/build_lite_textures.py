"""Phone-sized copies of every texture the game loads (2026-12-19, Engine review:
"intermittent crashes when changing the bet amount, opening Game Info, and during
gameplay" on an iPhone 12).

pixi-svelte's AssetsLoader loads EVERY entry of src/game/assets.ts before play, and
an image costs width x height x 4 bytes once decoded however small its file is. The
full set decodes to ~508 MB; iOS Safari kills the tab well before that on a 4 GB
phone, at whatever allocation happens next (a bet change, the rules page...).

For each image (and each Spine atlas page) over MIN_BYTES decoded, this writes a
copy at SCALE named `<name>@<scale>x.webp` next to the original. pixi reads the
`@0.5x` suffix as the texture's resolution, so the texture still reports the
ORIGINAL width/height: sprite sizes, frame rectangles cut in pixels (flipbooks)
and mesh UVs all stay as they are. Spine atlases get a `<name>.lite.atlas` whose
page lines name the small pages; spine-core computes region UVs from the atlas
`size:` line, so a smaller page image maps the same.

src/game/liteTextures.ts swaps the URLs on phones/tablets only; desktop is untouched.
Re-run after replacing any art (the build checks every lite file is newer than its
source): math-sdk/env/Scripts/python.exe design/build_lite_textures.py
"""
import json
import os
import re
import sys

from PIL import Image

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATIC = os.path.join(APP, 'static', 'assets')
MIN_BYTES = 256 * 1024  # smaller textures are not worth a second file
SCALE = 0.5
# full-screen backdrops are seen large on a portrait phone; keep more of them
BACKDROP = re.compile(r'(background|bg_|hall|castle|intro/|fangIntro|backdrop)', re.I)
BACKDROP_SCALE = 0.75

src = open(os.path.join(APP, 'src/game/assets.ts'), encoding='utf-8-sig').read()
rels = sorted(set(re.findall(r"'\.\./\.\./assets/([^']+)'", src)))
# HTML <img> art outside assets.ts: the rules page and the feature menu (liteUrl)
rels += sorted(
    f'sprites/fangUi/{f}'
    for f in os.listdir(os.path.join(STATIC, 'sprites/fangUi'))
    if re.match(r'buy_art_\w+\.(png|webp)$', f) and '@' not in f
)


def scale_for(rel):
    return BACKDROP_SCALE if BACKDROP.search(rel) else SCALE


def lite_name(rel, s):
    base, _ = os.path.splitext(rel)
    return f'{base}@{s:g}x.webp'


def shrink(path_in, path_out, s, pma):
    if os.path.exists(path_out) and os.path.getmtime(path_out) >= os.path.getmtime(path_in):
        w, h = Image.open(path_in).size
        lw, lh = Image.open(path_out).size
        return w * h * 4, lw * lh * 4
    im = Image.open(path_in)
    im.load()
    has_alpha = im.mode in ('RGBA', 'LA', 'P')
    im = im.convert('RGBA')
    w, h = im.size
    size = (max(1, round(w * s)), max(1, round(h * s)))
    if pma or not has_alpha:
        out = im.resize(size, Image.LANCZOS)
    else:
        # filter in premultiplied space so transparent edges do not darken
        out = im.convert('RGBa').resize(size, Image.LANCZOS).convert('RGBA')
    out.save(path_out, 'WEBP', quality=90, method=6, exact=True)
    return w * h * 4, size[0] * size[1] * 4


manifest = {}
before = after = 0
for rel in rels:
    full = os.path.join(STATIC, rel)
    if rel.endswith('.atlas'):
        lines = open(full, encoding='utf-8').read().split('\n')
        out_lines, changed, pma, page_i = [], False, False, None
        # pages: a line naming an image, followed by its key: value lines
        for i, line in enumerate(lines):
            t = line.strip()
            if re.search(r'\.(png|webp|jpe?g)$', t, re.I) and ':' not in t:
                page_i = len(out_lines)
                out_lines.append(line)
                # look ahead for pma
                j, pma = i + 1, False
                while j < len(lines) and ':' in lines[j]:
                    if re.match(r'\s*pma\s*:\s*true', lines[j]):
                        pma = True
                    j += 1
                page_path = os.path.join(os.path.dirname(full), t)
                w, h = Image.open(page_path).size
                if w * h * 4 < MIN_BYTES:
                    before += w * h * 4
                    after += w * h * 4
                    continue
                s = scale_for(rel)
                name = lite_name(t, s)
                a, b = shrink(page_path, os.path.join(os.path.dirname(full), name), s, pma)
                before += a
                after += b
                out_lines[page_i] = line.replace(t, name)
                changed = True
            else:
                out_lines.append(line)
        if changed:
            lite_rel = rel[: -len('.atlas')] + '.lite.atlas'
            open(os.path.join(STATIC, lite_rel), 'w', encoding='utf-8', newline='\n').write('\n'.join(out_lines))
            manifest[rel] = lite_rel
    elif re.search(r'\.(png|webp|jpe?g)$', rel, re.I):
        w, h = Image.open(full).size
        if w * h * 4 < MIN_BYTES:
            before += w * h * 4
            after += w * h * 4
            continue
        s = scale_for(rel)
        name = lite_name(rel, s)
        a, b = shrink(full, os.path.join(STATIC, name), s, False)
        before += a
        after += b
        manifest[rel] = name

out = os.path.join(APP, 'src/game/liteTextureMap.ts')
with open(out, 'w', encoding='utf-8', newline='\n') as f:
    f.write('// GENERATED by design/build_lite_textures.py: original path -> phone copy (under static/assets)\n')
    f.write('export default ' + json.dumps(manifest, indent=1, sort_keys=True) + ' as Record<string, string>;\n')
print(f'{len(manifest)} lite files; decoded {before / 2**20:.0f} MB -> {after / 2**20:.0f} MB on phones')
