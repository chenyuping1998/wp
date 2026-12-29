"""Shared split steps for the Fishnet Fatale cast (12-13), after Starboard's split_host.py / split_captain.py.

The R2 poster style is painted: soft colour edges, a turquoise rim on the right, no carbon/navy ink contour. So
nothing here paints ink: hidden contours are set back (cleared) instead of inked, and every fill takes the layer's
own painted pixels (mirror or nearest), never a flat colour.

A Split holds the master, the owner map (one layer per visible pixel, front-most wins) and the layers. Every fill
only ever writes pixels that a layer IN FRONT owns at rest (covered), so the assembly stays the master exactly.
"""
import json
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from splitlib import ROOT, W, H, load, save, poly, composite
import fills as F

yy, xx = np.mgrid[0:H, 0:W]


class Split:
    def __init__(self, who, order, master='full.png'):
        self.who = who
        self.D = ROOT / who
        self.M = load(self.D / 'approved' / master)
        self.A = self.M[..., 3] > 0
        self.SOLID = self.M[..., 3] == 255
        self.RGB = self.M[..., :3].astype(int)
        self.lum = 0.299 * self.RGB[..., 0] + 0.587 * self.RGB[..., 1] + 0.114 * self.RGB[..., 2]
        self.ORDER = order
        self.idx = {n: i for i, n in enumerate(order)}
        self.owner = np.full((H, W), -1, np.int16)
        self.report = {}
        self.L = None

    # ---------------------------------------------------------------- ownership
    def claim(self, name, mask):
        m = mask & self.A & (self.owner < 0)
        self.owner[m] = self.idx[name]
        return int(m.sum())

    def give(self, name, mask):
        """Force pixels to a layer (overrides earlier claims)."""
        m = mask & self.A
        self.owner[m] = self.idx[name]
        return int(m.sum())

    def rest_to_nearest(self):
        left = self.A & (self.owner < 0)
        if left.any():
            _, (iy, ix) = ndi.distance_transform_edt(self.owner < 0, return_indices=True)
            self.owner[left] = self.owner[iy[left], ix[left]]
        self.report['unclaimed_to_nearest'] = int(left.sum())

    def clean_fragments(self, min_keep=0, skip=()):
        """skip: layers whose loose visible pieces are joined by their own hidden fill (the hip showing between the
        fingers of the hand that rests on it)."""
        ids = [self.idx[n] for n in self.ORDER if n not in skip]
        self.report['fragments_moved'] = F.clean_fragments(self.owner, ids, self.A, min_keep=min_keep)

    def build_layers(self):
        self.L = {}
        for n in self.ORDER:
            m = self.owner == self.idx[n]
            a = np.zeros_like(self.M); a[m] = self.M[m]; self.L[n] = a

    # ---------------------------------------------------------------- masks
    def covered(self, n):
        return (self.owner > self.idx[n]) & self.SOLID

    def own(self, n):
        return (self.owner == self.idx[n]) & self.SOLID

    def has(self, n):
        return self.L[n][..., 3] > 0

    # ---------------------------------------------------------------- fills (hidden pixels only)
    def clipfill(self, n, new):
        keep = self.covered(n) | (self.L[n][..., 3] > 0)
        new = new.copy(); new[~keep] = 0
        self.L[n] = new

    def fill_nearest(self, n, zone, src=None, tag=None, smooth=0.0):
        """smooth: gaussian sigma applied to the filled pixels only (nearest fill streaks radially from the visible
        edge; painted skin under hair should read as soft shading, not rays)."""
        src = self.own(n) if src is None else src
        z = zone & self.covered(n) & ~self.has(n)
        new = F.nearest_fill(self.L[n], z, src)
        if smooth > 0 and z.any():
            rgb = new[..., :3].astype(np.float32)
            wgt = (new[..., 3] == 255).astype(np.float32)
            num = np.stack([ndi.gaussian_filter(rgb[..., c] * wgt, smooth) for c in range(3)], -1)
            den = ndi.gaussian_filter(wgt, smooth)[..., None]
            blur = np.clip(num / np.maximum(den, 1e-6), 0, 255).round().astype(np.uint8)
            new[z, :3] = blur[z]
        self.clipfill(n, new)
        self.report[tag or f'{n}_nearest'] = int(z.sum())

    def fill_src(self, n, zone, src, tag=None, own_too=False):
        """Hidden fill from delivered paint (Hard Time batch 2, 12-21): src is RGBA on the master canvas (b2lib.back).
        Pixels a layer in front covers at rest; the delivery's own alpha is kept, so a silhouette it paints inside
        the hole keeps its soft edge. Replaces whatever the layer had there (placeholder fills).
        own_too: the layer's OWN visible pixels inside the zone are corrected toward the delivery as well (shadow lift,
        below), and the master is updated there (self.M, so the composite check compares against the merged master). The hole reaches ~12 px past the
        part in front; on the master that band carries the part's cast shadow, which a moving hand would leave behind
        on the jacket (digger 12-21: 17 levels darker at the hand's edge, fading by 12 px). Delft 11-25 did the same
        (the split used the input with the hole taken from the fitted delivery)."""
        z = zone & self.covered(n) & (src[..., 3] > 0)
        new = self.L[n].copy()
        new[z] = src[z]
        if own_too:
            # Taking the delivery outright left a texture seam at the hole edge that shows AT REST (fit ring step ~18,
            # first b2 merge 12-21). So the master keeps its texture and only its low-frequency difference to the
            # armless drawing (the cast shadow) is lifted, fading out over the band. (Taking the 1-2 px next to the part
            # in front outright left a light rim round the arm at rest: those pixels are the arm ink's anti-aliasing and
            # go to the arm instead -- split_digger.py, before build_layers.)
            zo = zone & self.own(n) & (src[..., 3] == 255)
            if zo.any():
                d = ndi.distance_transform_edt(~self.covered(n))
                Mf, Sf = self.M[..., :3].astype(np.float32), src[..., :3].astype(np.float32)
                m = zo.astype(np.float32)
                low = np.stack([ndi.gaussian_filter((Sf[..., c] - Mf[..., c]) * m, 3) for c in range(3)], -1)
                low /= np.maximum(ndi.gaussian_filter(m, 3), 1e-3)[..., None]
                w = np.clip((12 - d) / 8, 0, 1)[..., None]
                lifted = np.clip(Mf + w * low, 0, 255).round().astype(np.uint8)
                new[zo, :3] = lifted[zo]
                new[zo, 3] = self.M[zo, 3]
                self.M[zo, :3] = lifted[zo]
                self.RGB = self.M[..., :3].astype(int)
            self.report[(tag or f'{n}_src') + '_own_lifted'] = int(zo.sum())
        self.clipfill(n, new)
        self.report[tag or f'{n}_src'] = int(z.sum())
        return z

    def fill_mirror(self, n, zone, d, src=None, tag=None):
        src = self.own(n) if src is None else src
        z = zone & self.covered(n)
        newL, miss = F.mirror_fill(self.L[n], z, d, src)
        if miss:
            rest = z & (newL[..., 3] == 0)
            newL = F.nearest_fill(newL, rest, src)
        self.clipfill(n, newL)
        self.report[tag or f'{n}_mirror'] = int((z & ~self.has(n)).sum())

    def paint(self, n, zone, src, tag=None, smooth=3.0):
        """A part with no visible pixels (legs inside a floor-length gown): zone takes the MASTER's colours at the
        nearest src pixel, softened, only where something in front covers it at rest."""
        z = zone & self.covered(n) & ~self.has(n)
        new = self.L[n].copy()
        if z.any():
            _, (iy, ix) = ndi.distance_transform_edt(~src, return_indices=True)
            col = self.M[iy, ix, :3].astype(np.float32)
            if smooth > 0:
                col = np.stack([ndi.gaussian_filter(col[..., c], smooth) for c in range(3)], -1)
            new[z, :3] = np.clip(col[z], 0, 255).round().astype(np.uint8); new[z, 3] = 255
        self.clipfill(n, new)
        self.report[tag or f'{n}_paint'] = int(z.sum())

    def master_under(self, n, front, depth, extra=None):
        """Layer n carries the master's own pixels for `depth` px under the front layer's cut edge (a seam whose two
        sides are the same surface, e.g. the thigh running on under the shin)."""
        rg = ndi.binary_dilation(self.own(n), iterations=depth) & (self.owner == self.idx[front]) & self.SOLID
        if extra is not None:
            rg &= extra
        self.L[n][rg] = self.M[rg]
        self.report.setdefault('master_under_px', {})[f'{n}<{front}'] = int(rg.sum())

    def underlap(self, px=7, skip=(), keep_out=None):
        """Every layer reaches px under the layers in front of it along shared edges (nearest own colour).
        keep_out: {layer: mask} where the layer's outline is a delivered drawing (batch-2 holes) -- streaking past
        it there grows nubs beyond the painted silhouette (12-21)."""
        for n in self.ORDER:
            if n in skip:
                continue
            have = self.has(n)
            if not have.any():
                continue
            rg = ndi.binary_dilation(have, iterations=px) & self.covered(n) & ~have
            if keep_out and n in keep_out:
                rg &= ~keep_out[n]
            self.L[n] = F.nearest_fill(self.L[n], rg, (self.L[n][..., 3] == 255))
            self.report.setdefault('underlap_px', {})[n] = int(rg.sum())

    def decontaminate(self):
        for n in self.ORDER:
            dc = F.decontaminate(self.L[n]); mine = self.owner == self.idx[n]
            self.L[n][~mine] = dc[~mine]

    def inset(self, n, cover, zone, **kw):
        """Hidden contour of n under `cover` set back by the rig's real idle motion (needs <who>/spine/idle_frames.json;
        skipped on the first pass). No ink band: the R2 paint has no contour line."""
        from hidden_edge import inset_hidden
        if not (self.D / 'spine' / 'idle_frames.json').exists():
            self.report.setdefault('hidden_inset', {})[f'{n}<{cover}'] = 'skipped (no idle frames yet)'
            return
        kw.setdefault('band', 0.0)
        kw.setdefault('holes', 300)   # enclosed air (arm akimbo) counts as air
        r = inset_hidden(self.L, self.owner, self.idx, self.M, self.A, n, cover, self.who, zone,
                         np.zeros(3, np.uint8), **kw)
        self.report.setdefault('hidden_inset', {})[f'{n}<{cover}'] = r

    def tidy(self):
        for n in self.ORDER:
            Ln = self.L[n]; Ln[Ln[..., 3] < 8] = 0
            lab_, k_ = ndi.label(Ln[..., 3] >= 8, structure=np.ones((3, 3)))
            if k_ > 1:
                sz_ = ndi.sum(np.ones(lab_.shape), lab_, range(1, k_ + 1)); main_ = 1 + int(np.argmax(sz_))
                for j_ in range(1, k_ + 1):
                    if j_ == main_:
                        continue
                    pc_ = lab_ == j_
                    if not (pc_ & (self.owner == self.idx[n])).any():
                        Ln[pc_] = 0

    # ---------------------------------------------------------------- output
    def write(self, joints, revision, extra=()):
        """extra: [(after_layer, name, rgba)] -- pieces drawn between kit layers (added to the rig after the kit); saved in
        layers_extra/ and part of the composite check."""
        D = self.D
        out = D / 'layers'; out.mkdir(parents=True, exist_ok=True)
        for f in out.glob('*.png'):
            f.unlink()
        for n in self.ORDER:
            save(self.L[n], out / f'{n}.png')
        Lx, Ox = dict(self.L), list(self.ORDER)
        for after, n, a in extra:
            Lx[n] = a; Ox.insert(Ox.index(after) + 1, n); save(a, D / 'layers_extra' / f'{n}.png')
        comp = composite(Lx, Ox)
        save(comp, D / 'assembled.png')
        c, m = comp.astype(int), self.M.astype(int)
        vis = (c[..., 3] > 0) | (m[..., 3] > 0)
        diff = np.where(vis, np.maximum(np.abs(c[..., 3] - m[..., 3]),
                                        np.abs(c[..., :3] - m[..., :3]).max(-1) * (np.minimum(c[..., 3], m[..., 3]) > 0)), 0)
        self.report['composite_diff_px'] = int((diff > 8).sum())
        self.report['pieces'] = {n: int(ndi.label(self.L[n][..., 3] >= 8, structure=np.ones((3, 3)))[1]) for n in self.ORDER}
        json.dump({'canvas': {'width': W, 'height': H}, 'order': self.ORDER, 'revision': revision},
                  open(D / 'layers.json', 'w'), indent=1)
        json.dump({k: {'x': v[0], 'y': v[1]} for k, v in joints.items()}, open(D / 'joints.json', 'w'), indent=1)
        json.dump(self.report, open(D / 'split_report.json', 'w'), indent=1)
        np.save(D / 'owner.npy', self.owner); json.dump(self.ORDER, open(D / 'owner_names.json', 'w'))
        pal = np.array([(230, 25, 75), (60, 180, 75), (255, 225, 25), (0, 130, 200), (245, 130, 48), (145, 30, 180),
                        (70, 240, 240), (240, 50, 230), (210, 245, 60), (250, 190, 212), (0, 128, 128), (220, 190, 255),
                        (170, 110, 40), (128, 0, 0), (0, 0, 128), (128, 128, 0), (255, 255, 255), (0, 0, 0)], np.uint8)
        om = np.full((H, W, 3), 255, np.uint8)
        mk = self.owner >= 0
        om[mk] = (0.55 * pal[self.owner[mk] % len(pal)] + 0.45 * self.M[mk][:, :3]).astype(np.uint8)
        Image.fromarray(om).save(D / 'owner_map.png')
        print(json.dumps({k: v for k, v in self.report.items() if k in ('composite_diff_px', 'pieces', 'unclaimed_to_nearest', 'fragments_moved')}))
        return comp


def line_side(p0, p1):
    """Bool mask of pixels on the LEFT of the directed line p0 -> p1 (screen coords, y down: 'left' = cross > 0)."""
    (x0, y0), (x1, y1) = p0, p1
    return ((x1 - x0) * (yy - y0) - (y1 - y0) * (xx - x0)) > 0


def perp_cut(joint, a, b):
    """Pixels on the b side of the line through `joint` perpendicular to a -> b (knee / elbow cuts)."""
    d = np.array(b, float) - np.array(a, float); d /= np.linalg.norm(d)
    return ((xx - joint[0]) * d[0] + (yy - joint[1]) * d[1]) > 0
