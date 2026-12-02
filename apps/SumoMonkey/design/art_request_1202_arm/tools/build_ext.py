"""Build the punch-arm layers from one fitted Codex candidate.
usage: python3 -I tools/build_ext.py <cast> <letter> [--install]

1. stitch: the new arm's top / bottom contours are bent onto the kept upper arm's at the hole edge (t0 = 40 % of
   the upper arm), fading out over STITCH px along the arm, so the outline runs on without a step;
2. split at the elbow pivot (rig foreArmF origin) across the bisector of the two bones: the upper part runs OV px
   past the cut, the lower part (drawn on top) fades in over +-FE px (no ink at the overlap);
3. the forearm is continued under the glove (hidden there in every punch frame: nearest-fur fill only inside the
   glove's own footprint);
4. mapped back to the layer canvas (1024x1536) through the hold frame's bone matrices: arm_front_upper_ext keeps the
   original arm_front_upper pixels byte-for-byte on the kept (shoulder) side; arm_front_lower_ext is all new.
Writes review/build/<cast>-<letter>/{arm_front_upper_ext,arm_front_lower_ext}.png + hold.png (the hold frame rebuilt
with them through the same renderer, for the 1:1 check against the fitted delivery). --install copies the two layers
to design/sumo_cast/<cast>/layers_ext/.
"""
import sys, json, shutil
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / 'tools'))
from fast import load_layers, render, sample  # noqa: E402
from proto import canvas_mats  # noqa: E402
APP = Path('/Users/stone/stake-engine/wp-banandit/apps/SumoMonkey')
STITCH, OV, FE, T0 = 110.0, 30.0, 14.0, 0.40
SHARP_SIGMA, SHARP_AMT = 1.1, 2.4
INSET = 14.0


def smooth(x):
    x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)


def main(cast, letter, install=False):
    geo = json.loads((HERE / 'inputs' / f'{cast}-geom.json').read_text()); win = geo['win']
    D = json.loads((HERE / 'tools' / f'{cast}_seqpunch_b.json').read_text()); f = D['frames'][geo['frame']]
    hole = np.load(HERE / 'inputs' / f'{cast}-hole.npy')
    a_arm = np.load(HERE / 'inputs' / f'{cast}-alpha-arm.npy').astype(np.float32)
    a_fist = np.load(HERE / 'inputs' / f'{cast}-alpha-fist.npy').astype(np.float32)
    new = np.load(HERE / 'review' / 'fit' / f'{cast}-{letter}-arm.npz')['rgba'].astype(np.float32)   # RGB 0..255 + alpha
    Hh, Ww = hole.shape
    S, E, Hn = map(np.array, (geo['shoulder'], geo['elbow'], geo['hand']))
    u = (E - S) / np.linalg.norm(E - S); n = np.array([-u[1], u[0]])
    fdir = (Hn - E) / np.linalg.norm(Hn - E); nb = (fdir + u) / np.linalg.norm(fdir + u)
    yy, xx = np.mgrid[0:Hh, 0:Ww].astype(np.float32)
    t = (xx - S[0]) * u[0] + (yy - S[1]) * u[1]; v = (xx - S[0]) * n[0] + (yy - S[1]) * n[1]
    t0 = T0 * geo['upper_len']

    # 1. stitch contours at t0
    def contour(alpha, lo, hi):
        sel = (alpha > 0.5) & (t >= lo) & (t < hi)
        return v[sel].min(), v[sel].max()
    top_o, bot_o = contour(a_arm * (~hole), t0 - 8, t0 - 1)
    top_d, bot_d = contour(new[..., 3], t0 + 1, t0 + 8)
    dT, dB = top_o - top_d, bot_o - bot_d
    # per-t delivery contour (for the across-arm position) in the stitch zone
    tb = np.arange(int(t0), int(t0 + STITCH) + 2)
    tops, bots = [], []
    for k in tb:
        sel = (new[..., 3] > 0.5) & (t >= k) & (t < k + 1)
        tops.append(v[sel].min() if sel.any() else np.nan); bots.append(v[sel].max() if sel.any() else np.nan)
    tops = np.interp(tb, tb[~np.isnan(tops)], np.array(tops)[~np.isnan(tops)])
    bots = np.interp(tb, tb[~np.isnan(bots)], np.array(bots)[~np.isnan(bots)])
    zone = (t >= t0 - 2) & (t < t0 + STITCH)
    ti = np.clip(t - t0, 0, STITCH)
    w = 1 - smooth(ti / STITCH)
    vt = np.interp(t, tb, tops) + w * dT; vbm = np.interp(t, tb, bots) + w * dB   # target contours
    lam = np.clip((v - vt) / np.maximum(vbm - vt, 1), 0, 1)
    delta = w * (dT * (1 - lam) + dB * lam)
    sx = np.where(zone, xx - delta * n[0], xx); sy = np.where(zone, yy - delta * n[1], yy)
    pm = new.copy(); pm[..., :3] *= pm[..., 3:4]   # alpha is 0..1, colour 0..255
    pm[..., 3] *= 1.0
    st = np.stack([ndi.map_coordinates(pm[..., k], [sy, sx], order=1, mode='constant') for k in range(4)], -1)
    band = ndi.binary_dilation(hole, iterations=4)   # 4 px under the kept upper arm at the hole edge: no gap line
    st[..., 3] *= band
    st[..., :3] *= band[..., None]

    # 2. split
    s = (xx - E[0]) * nb[0] + (yy - E[1]) * nb[1]
    # the upper part's run past the cut lies under the forearm at the drawn angle; inset it from the outline (more the
    # further past the cut, from FE on, where the forearm is fully opaque) so its end never shows as a straight edge
    # when the elbow closes toward the swap-back (MG 81 deg / FG 82 deg vs drawn 50 / 64)
    dist_in = ndi.distance_transform_edt(st[..., 3] > 0.5)
    need = INSET * smooth((s - FE) / 10)
    keep_up = np.where(s > FE, np.clip((dist_in - need) / 2 + 0.5, 0, 1), 1.0)
    up = st * ((s < OV) * keep_up)[..., None]
    lw = st * smooth((s + FE) / (2 * FE))[..., None]
    # 3. forearm under the glove: nearest fur fill inside the glove footprint, near the lower part, forearm side
    fist = a_fist > 0.02
    have = lw[..., 3] > 0.9
    zonef = fist & (s > 0) & ndi.binary_dilation(have, iterations=60)
    if zonef.any():
        src = ndi.binary_erosion(have, iterations=6)   # fur only: not the outline ink at the arm's edge
        idx = ndi.distance_transform_edt(~src, return_distances=False, return_indices=True)
        fill = lw[idx[0], idx[1]]; fill[..., :3] /= np.maximum(fill[..., 3:4], 1e-3); fill[..., 3] = 1; fill[..., :3] *= 1
        add = zonef & ~have
        lw[add] = fill[add]
    report = {'dT': round(float(dT), 1), 'dB': round(float(dB), 1), 'fist_fill_px': int((zonef & ~have).sum())}

    # 4. back to the layer canvas
    Mu, Mf = canvas_mats(D, f)
    off = np.array([[1, 0, -win[0]], [0, 1, -win[1]], [0, 0, 1.]])
    Lorig = load_layers(str(APP / 'design' / 'sumo_cast' / cast / 'layers'), ('arm_front_upper', 'arm_front_lower', 'fist_front'))
    cy, cx = np.mgrid[0:1536, 0:1024].astype(np.float32)
    outs = {}
    for name, M, scr in (('arm_front_upper_ext', off @ Mu, up), ('arm_front_lower_ext', off @ Mf, lw)):
        # canvas pixel index -> world (y down) -> input pixel index (the renderer samples pixel centres: world = win0 + i + .5)
        px = M[0, 0] * cx + M[0, 1] * cy + M[0, 2] - 0.5; py = M[1, 0] * cx + M[1, 1] * cy + M[1, 2] - 0.5
        smp = np.stack([ndi.map_coordinates(scr[..., k], [py, px], order=1, mode='constant') for k in range(4)], -1)
        alpha = np.clip(smp[..., 3], 0, 1); col = smp[..., :3] / np.maximum(alpha[..., None], 1e-3)
        lay = np.zeros((1536, 1024, 4), np.float32); lay[..., :3] = col / 255; lay[..., 3] = alpha
        pxi = np.clip(np.round(px).astype(int), 0, Ww - 1); pyi = np.clip(np.round(py).astype(int), 0, Hh - 1)
        tq = (px - S[0]) * u[0] + (py - S[1]) * u[1]
        keep = (tq < t0) & ~hole[pyi, pxi] if name == 'arm_front_upper_ext' else np.zeros((1536, 1024), bool)
        # the new drawing is softer than the kept fur (Codex 30 vs 45 Laplacian std, then four bilinear resamples):
        # unsharp mask (alpha-normalised blur, no halo at the outline) + luminance mean/std matched to the original arm
        o_up = Lorig['arm_front_upper']; ref = ndi.binary_erosion(o_up[..., 3] > 0.99, iterations=10)
        Lref = (o_up[..., :3] @ [0.299, 0.587, 0.114])[ref]
        newm = (alpha > 0.02) & ~keep
        a3 = alpha[..., None]
        blur = np.stack([ndi.gaussian_filter(lay[..., k] * alpha, SHARP_SIGMA) for k in range(3)], -1) / np.maximum(ndi.gaussian_filter(alpha, SHARP_SIGMA)[..., None], 1e-3)
        sharp = lay[..., :3] + SHARP_AMT * (lay[..., :3] - blur)
        inner = ndi.binary_erosion(alpha > 0.98, iterations=2)
        wgt = ndi.gaussian_filter(inner.astype(np.float32), 1.5)[..., None]
        rgbn = lay[..., :3] * (1 - wgt) + sharp * wgt
        Ln = rgbn @ [0.299, 0.587, 0.114]
        fistc = ndi.map_coordinates(fist.astype(np.float32), [py, px], order=0, mode='constant') > 0.5
        sel = newm & inner & ~fistc   # tone stats over what shows (not the fill under the glove)
        if sel.any():
            mn, sd = Ln[sel].mean(), Ln[sel].std()
            Lt = (Ln - mn) * (Lref.std() / max(sd, 1e-3)) + Lref.mean()
            rgbn = rgbn + ((Lt - Ln)[..., None]) * wgt
        lay[..., :3] = np.where(newm[..., None], np.clip(rgbn, 0, 1), lay[..., :3])
        if name == 'arm_front_upper_ext':
            # keep the original upper arm byte-for-byte where it maps outside the hole on the shoulder side
            lay[keep] = o_up[keep]
        lay[lay[..., 3] < 1 / 255] = 0
        outs[name] = lay
    od = HERE / 'review' / 'build' / f'{cast}-{letter}'; od.mkdir(parents=True, exist_ok=True)
    for name, lay in outs.items():
        Image.fromarray((np.clip(lay, 0, 1) * 255 + .5).astype(np.uint8)).save(od / f'{name}.png')
    # hold frame rebuilt through the renderer
    Lall = load_layers(str(APP / 'design' / 'sumo_cast' / cast / 'layers'))
    for name in outs: Lall[name] = np.asarray(Image.open(od / f'{name}.png').convert('RGBA')).astype(np.float32) / 255
    a, c, tx, b, d, ty = Mu[0, 0], Mu[0, 1], Mu[0, 2], Mu[1, 0], Mu[1, 1], Mu[1, 2]
    a2, c2, tx2, b2, d2, ty2 = Mf[0, 0], Mf[0, 1], Mf[0, 2], Mf[1, 0], Mf[1, 1], Mf[1, 2]
    parts = []
    for p in f['parts']:
        if p['name'] == 'arm_front_upper': parts.append({'name': 'arm_front_upper_ext', 'M': [a, c, tx, b, d, ty]})
        elif p['name'] == 'arm_front_lower': parts.append({'name': 'arm_front_lower_ext', 'M': [a2, c2, tx2, b2, d2, ty2]})
        else: parts.append(p)
    render({'parts': parts}, Lall, win, S=1.0, bg=(255, 0, 255)).save(od / 'hold.png')
    (od / 'report.json').write_text(json.dumps(report, indent=1))
    print(cast, letter, report)
    if install:
        dst = APP / 'design' / 'sumo_cast' / cast / 'layers_ext'; dst.mkdir(exist_ok=True)
        for name in outs: shutil.copyfile(od / f'{name}.png', dst / f'{name}.png')
        print('installed ->', dst)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], '--install' in sys.argv)
