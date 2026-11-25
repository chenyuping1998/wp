"""Review fix 2026-11-18: big-win title wordmarks (art r8-r11) -> hud/title_<tier>.png on a fixed
1600x686 canvas (the aspect Win.svelte draws), keyed and spill-cleaned. Registers nothing: add the
asset key in game/assetsBounty.ts for each file that exists. Claude, 2026-11-18."""
import os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_cards_1118 import key_magenta, ink_bbox, PICK, SPR  # noqa: E402  (re-runs the cards too: cheap)

W, H = 1600, 686
for tier, src in (('big', 'r8-title-big.png'), ('super', 'r9-title-super.png'), ('mega', 'r10-title-mega.png'), ('max', 'r11-title-max.png')):
    path = os.path.join(PICK, src)
    if not os.path.exists(path):
        print('missing', src); continue
    im = key_magenta(Image.open(path))
    if tier == 'max':
        # The vermilion disc with gold rays behind MAX WIN read as the rising-sun
        # flag (sensitive in several markets). Only the DISC is recoloured to
        # indigo: thick red regions survive a large morphological opening, the
        # letters' thin red drop outlines do not.
        from PIL import ImageFilter
        a = np.asarray(im).astype(np.float32)
        r, g, b = a[..., 0], a[..., 1], a[..., 2]
        red = ((r > 150) & (g < 110) & (b < 100) & (a[..., 3] > 128)).astype(np.uint8) * 255
        m = Image.fromarray(red).filter(ImageFilter.MinFilter(31)).filter(ImageFilter.MaxFilter(35))
        m = np.minimum(np.asarray(m), red).astype(np.float32) / 255.0
        # keep the cel shading: map the red's lightness onto indigo and its shadow
        lum = (r * 0.3 + g * 0.59 + b * 0.11) / 255.0
        ind = np.array([43, 58, 103], np.float32)
        shade = np.clip(lum / 0.42, 0.75, 1.2)[..., None]
        new = np.clip(ind * shade, 0, 255)
        a[..., :3] = a[..., :3] * (1 - m[..., None]) + new * m[..., None]
        im = Image.fromarray(a.round().astype(np.uint8))
    crop = im.crop(ink_bbox(im, 20))
    s = min(W * 0.96 / crop.width, H * 0.92 / crop.height)
    crop = crop.resize((int(crop.width * s), int(crop.height * s)), Image.LANCZOS)
    out = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    out.alpha_composite(crop, ((W - crop.width) // 2, (H - crop.height) // 2))
    out.save(os.path.join(SPR, 'hud', f'title_{tier}.png'), optimize=True)
    print('ok', tier, crop.size)
