"""Hairpin Heat FG cycle (Stone 2026-12-04: 「降到120」 free games every 120 base spins).

Deterministic post-step on the BASE lookup table only, after the optimizer.
Books, payouts and the four buy modes are untouched.

- Free games (FG and SFG, wincap books included) exactly 1 in TRIGGER_SPINS.
- Kept at their exact weights (their rate PER SPIN does not move): wincap books,
  free games paying >= 100x, and paying base spins that show a car or a duel
  in the base game (Stone 11-26/12-02 car and duel rates).
- The other free-game books fill the rest of the probability; inside each
  (SFG, duel-in-FG) group, shares are kept and payouts are tilted down with one
  common exponential factor until free games return FG_RTP.
- Plain paying base spins keep their total probability and take the RTP
  difference with one tilt factor; zero spins take the rest of the probability.

Idempotent like SumoMonkey/fg_cycle_profile.py.

    /Applications/anaconda3/envs/math-sdk/bin/python games/hairpin_heat/design/fg_cycle.py [publish_dir]
"""
import csv, hashlib, io, json, os, shutil, sys
from pathlib import Path
import numpy as np
import zstandard
from scipy.optimize import brentq

PROFILE_ID = 'FGCYCLE-120-20261204'
TRIGGER_SPINS = 120
FG_RTP = 0.42
BIG_X = 100
GAME = Path(__file__).resolve().parent.parent
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def tags(pub):
    lut = np.array([[int(v) for v in r] for r in csv.reader(open(pub / 'lookUpTable_base_0.csv')) if r], dtype=np.int64)
    pos = {int(i): k for k, i in enumerate(lut[:, 0])}; seen = set()
    t = np.zeros((len(lut), 6), dtype=np.int64)  # fg, sfg, base car, base duel, duel in fg, wincap
    with open(pub / 'books_base.jsonl.zst', 'rb') as h:
        for line in io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(h), encoding='utf-8'):
            if not line.strip(): continue
            b = json.loads(line); k = pos[b['id']]; seen.add(b['id'])
            assert b['payoutMultiplier'] == lut[k, 2]
            fg = sfg = car = duel = ds = cap = 0; inbase = True
            for e in b['events']:
                ty = e['type']
                if ty == 'freeSpinTrigger': fg = 1; sfg = int(e.get('bonusType') == 'SFG'); inbase = False
                elif ty == 'carReel' and inbase: car = 1
                elif ty in ('duelReel', 'duelSpin') and inbase: duel = 1
                elif ty == 'duelSpin': ds = 1
                elif ty == 'wincap': cap = 1
            t[k] = [fg, sfg, car, duel, ds, cap]
    assert len(seen) == len(lut)
    return lut, t


def summary(lut, t, w):
    p = w / w.sum(); x = lut[:, 2] / 100; fg = t[:, 0] > 0; mu = float(p @ x)
    qb = p[fg] / p[fg].sum(); xb = x[fg]; o = np.argsort(xb); c = np.cumsum(qb[o])
    return {'rtp': mu, 'sd': float(np.sqrt(p @ (x - mu) ** 2)), 'fg_one_in': float(1 / p[fg].sum()),
            'fg_mean_x': float(p[fg] @ x[fg] / p[fg].sum()), 'fg_median_x': float(xb[o][np.searchsorted(c, .5)]),
            'fg_share_under_10x': float(qb[xb < 10].sum()),
            'sfg_one_in_spins': float(1 / p[fg & (t[:, 1] > 0)].sum()),
            'win_100x_one_in_spins': float(1 / p[x >= 100].sum()),
            'base_car_one_in': float(1 / p[~fg & (t[:, 2] > 0)].sum()), 'base_duel_one_in': float(1 / p[~fg & (t[:, 3] > 0)].sum()),
            'hit_one_in': float(1 / p[x > 0].sum()), 'at_least_1x_one_in': float(1 / p[x >= 1].sum()),
            'regular_rtp': float(p[~fg] @ x[~fg]), 'cap_probability': float(p[t[:, 5] > 0].sum())}


def reweight(lut, t):
    w = lut[:, 1].astype(np.int64); p = w / w.sum(); x = lut[:, 2] / 100
    fg = t[:, 0] > 0; cap = t[:, 5] > 0; car = ~fg & (t[:, 2] > 0); duel = ~fg & (t[:, 3] > 0)
    keep = cap | (fg & (x >= BIG_X)) | ((car | duel) & (x > 0))
    F = fg & ~keep; R = ~fg & (x > 0) & ~keep; Z = ~fg & (x == 0) & ~keep
    parts = [(t[:, 1] == a) & (t[:, 4] == b) & ((x == 0) == z) for a in (0, 1) for b in (0, 1) for z in (0, 1)]

    def tilt(mask, mass, rtp, groups):
        def build(lam):
            q = np.zeros(len(p))
            for g in groups:
                m = mask & g
                if p[m].sum() == 0: continue
                e = p[m] * np.exp(-lam * x[m] / 100); q[m] = e / e.sum() * p[m].sum() / p[mask].sum() * mass
            return q
        return build(brentq(lambda l: build(l) @ x - rtp, -100, 500))

    mu = float(p @ x); kf = keep & fg
    q = np.where(keep, p, 0.0)
    q += tilt(F, 1 / TRIGGER_SPINS - p[kf].sum(), FG_RTP - p[kf] @ x[kf], parts)
    q += tilt(R, p[R].sum(), mu - FG_RTP - p[keep & ~fg] @ x[keep & ~fg], [np.ones(len(p), bool)])
    q[Z] = p[Z] / p[Z].sum() * (1 - q.sum())
    total = int(w.sum()); raw = q * total; out = np.floor(raw).astype(np.int64); out[keep] = w[keep]
    rest = total - int(out.sum()); free = np.flatnonzero(~keep)
    if rest > 0: out[free[np.argsort((raw - np.floor(raw))[free])[-rest:]]] += 1
    lifted = int((out < 1).sum()); out[out < 1] = 1
    zid = np.flatnonzero(Z); out[zid[np.argmax(out[zid])]] -= lifted
    assert out.min() > 0 and int(out.sum()) == total and np.array_equal(out[keep], w[keep])
    s = summary(lut, t, out.astype(float))
    assert abs(s['rtp'] - mu) < 2e-6, (s['rtp'], mu)
    assert abs(s['fg_one_in'] - TRIGGER_SPINS) < 0.01, s['fg_one_in']
    return out


def apply_fg_cycle(pub=None):
    pub = Path(pub or GAME / 'library/publish_files').resolve(); lib = pub.parent
    table = pub / 'lookUpTable_base_0.csv'; book = pub / 'books_base.jsonl.zst'
    state = lib / 'fg_cycle_applied.json'; policy = sha(__file__)
    if state.exists():
        prev = json.loads(state.read_text())
        if sha(table) == prev['output_sha256']:
            assert prev['book_sha256'] == sha(book) and prev['policy_sha256'] == policy, 'Books or policy changed; restore baseline'
            print('FG cycle already applied; unchanged.', flush=True); return prev
        assert sha(table) == prev['input_sha256'] or os.environ.get('FG_CYCLE_NEW_BASELINE') == '1', \
            'Base table is neither the recorded input nor output (set FG_CYCLE_NEW_BASELINE=1 after a fresh optimisation)'
    lut, t = tags(pub); out = reweight(lut, t)
    archive = lib / 'fg_cycle_baselines' / (PROFILE_ID + '-' + sha(table)[:12]); archive.mkdir(parents=True, exist_ok=True)
    shutil.copy2(table, archive / table.name)
    report = {'profile': PROFILE_ID, 'trigger_spins': TRIGGER_SPINS, 'fg_rtp': FG_RTP, 'policy_sha256': policy,
              'input_sha256': sha(table), 'book_sha256': sha(book), 'baseline_archive': str(archive),
              'before': summary(lut, t, lut[:, 1].astype(float)), 'after': summary(lut, t, out.astype(float))}
    tmp = table.with_suffix('.tmp')
    with tmp.open('w', newline='') as f:
        csv.writer(f, lineterminator='\n').writerows((int(i), int(v), int(pp)) for i, v, pp in zip(lut[:, 0], out, lut[:, 2]))
    os.replace(tmp, table); report['output_sha256'] = sha(table)
    state.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    for k in report['after']:
        print(f"{k:24s} {report['before'][k]:12.4f} -> {report['after'][k]:12.4f}", flush=True)
    return report


if __name__ == '__main__':
    apply_fg_cycle(sys.argv[1] if len(sys.argv) > 1 else None)
