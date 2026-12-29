"""Pickle Panic / Static Shift FG cycle (Stone 2026-12-06: 「每 120 手」 free games every 120 base spins).

Same machine family as Sumo Monkey (Go Banandit: collect + free-game meter).
Deterministic post-step on the BASE lookup table only. Books, payouts and the
two buy modes are untouched; RTP stays at the published figure.

- Free games (wincap books included) exactly 1 in TRIGGER_SPINS.
- Kept at their exact weights (their rate PER SPIN does not move): wincap
  books, free games paying >= BIG_X, and paying base spins with a base-game
  collect (the jar / Pack collection is the base game's signature event).
- The other free-game books fill the rest of the probability; inside each
  (top meter level, zero-paying) group the shares are kept and payouts are
  tilted down with one common exponential factor until free games return FG_RTP.
- Plain paying base spins keep their total probability and take the RTP
  difference with one tilt factor; zero spins take the rest of the probability.

Idempotent like SumoMonkey/fg_cycle_profile.py and hairpin_heat/design/fg_cycle.py.

    /Applications/anaconda3/bin/python3 fg_cycle.py <publish_dir> [--dry FG_RTP,...]
"""
import csv, hashlib, io, json, os, shutil, sys
from pathlib import Path
import numpy as np
import zstandard
from scipy.optimize import brentq

PROFILE_ID = 'FGCYCLE-120-20261206'
TRIGGER_SPINS = 120
FG_RTP = float(os.environ.get('FG_RTP', '0.45'))
BIG_X = 100
CAP_PAYOUT = 1000000  # 10,000x in hundredths
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def tags(pub):
    lut = np.loadtxt(pub / 'lookUpTable_base_0.csv', delimiter=',', dtype=np.int64)
    pos = {int(i): k for k, i in enumerate(lut[:, 0])}; seen = set()
    t = np.zeros((len(lut), 5), dtype=np.int64)  # fg, base collect, top level, fg spins, wincap
    with open(pub / 'books_base.jsonl.zst', 'rb') as h:
        for line in io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(h), encoding='utf-8'):
            if not line.strip(): continue
            b = json.loads(line); k = pos[b['id']]; assert b['id'] not in seen; seen.add(b['id'])
            assert b['payoutMultiplier'] == lut[k, 2]
            fg = bc = level = spins = cap = 0; game = 'basegame'
            for e in b['events']:
                ty = e['type']
                if ty == 'reveal': game = e.get('gameType', game); spins += int(game == 'freegame')
                elif ty == 'freeSpinTrigger': fg = 1
                elif ty == 'collect' and game == 'basegame': bc = 1
                elif ty == 'banditMeter': level = max(level, e.get('level', 0))
                elif ty == 'wincap': cap = 1
            t[k] = [fg, bc, level, spins, cap or int(lut[k, 2] >= CAP_PAYOUT)]
    assert len(seen) == len(lut)
    return lut, t


def summary(lut, t, w):
    p = w / w.sum(); x = lut[:, 2] / 100; fg = t[:, 0] > 0; mu = float(p @ x)
    qb = p[fg] / p[fg].sum(); xb = x[fg]; o = np.argsort(xb); c = np.cumsum(qb[o])
    return {'rtp': mu, 'sd': float(np.sqrt(p @ (x - mu) ** 2)), 'fg_one_in': float(1 / p[fg].sum()),
            'fg_mean_x': float(p[fg] @ x[fg] / p[fg].sum()), 'fg_median_x': float(xb[o][np.searchsorted(c, .5)]),
            'fg_share_zero': float(qb[xb == 0].sum()), 'fg_share_under_10x': float(qb[xb < 10].sum()),
            'fg_share_100x_plus': float(qb[xb >= 100].sum()),
            'fg_100x_plus_one_in_spins': float(1 / p[fg & (x >= 100)].sum()),
            'win_100x_one_in_spins': float(1 / p[x >= 100].sum()),
            'fg_level_shares': [float(qb[t[fg, 2] == i].sum()) for i in range(4)],
            'base_collect_one_in': float(1 / p[~fg & (t[:, 1] > 0)].sum()),
            'hit_one_in': float(1 / p[x > 0].sum()), 'at_least_1x_one_in': float(1 / p[x >= 1].sum()),
            'regular_rtp': float(p[~fg] @ x[~fg]), 'cap_probability': float(p[t[:, 4] > 0].sum())}


def reweight(lut, t, fg_rtp=FG_RTP):
    w = lut[:, 1].astype(np.int64); p = w / w.sum(); x = lut[:, 2] / 100
    fg = t[:, 0] > 0; cap = t[:, 4] > 0; coll = ~fg & (t[:, 1] > 0)
    keep = cap | (fg & (x >= BIG_X)) | (coll & (x > 0))
    F = fg & ~keep; R = ~fg & (x > 0) & ~keep; Z = ~fg & (x == 0) & ~keep
    parts = [(t[:, 2] == lv) & ((x == 0) == z) for lv in range(4) for z in (0, 1)]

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
    q += tilt(F, 1 / TRIGGER_SPINS - p[kf].sum(), fg_rtp - p[kf] @ x[kf], parts)
    q += tilt(R, p[R].sum(), mu - fg_rtp - p[keep & ~fg] @ x[keep & ~fg], [np.ones(len(p), bool)])
    q[Z] = p[Z] / p[Z].sum() * (1 - q.sum())
    assert q[Z].min() > 0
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


def apply_fg_cycle(pub):
    pub = Path(pub).resolve(); lib = pub.parent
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
    report = {'profile': PROFILE_ID, 'trigger_spins': TRIGGER_SPINS, 'fg_rtp': FG_RTP, 'big_x_kept': BIG_X, 'policy_sha256': policy,
              'input_sha256': sha(table), 'book_sha256': sha(book), 'baseline_archive': str(archive),
              'before': summary(lut, t, lut[:, 1].astype(float)), 'after': summary(lut, t, out.astype(float))}
    tmp = table.with_suffix('.tmp')
    with tmp.open('w', newline='') as f:
        csv.writer(f, lineterminator='\n').writerows((int(i), int(v), int(pp)) for i, v, pp in zip(lut[:, 0], out, lut[:, 2]))
    os.replace(tmp, table); report['output_sha256'] = sha(table)
    state.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    for k, v in report['after'].items():
        b = report['before'][k]
        print(f"{k:26s} {b if isinstance(b, list) else round(b, 4)} -> {v if isinstance(v, list) else round(v, 4)}", flush=True)
    return report


if __name__ == '__main__':
    pub = Path(sys.argv[1])
    if '--dry' in sys.argv:
        lut, t = tags(pub); base = summary(lut, t, lut[:, 1].astype(float))
        print('before', json.dumps({k: (round(v, 3) if isinstance(v, float) else [round(u, 3) for u in v]) for k, v in base.items()}))
        for r in map(float, sys.argv[sys.argv.index('--dry') + 1].split(',')):
            try:
                s = summary(lut, t, reweight(lut, t, r).astype(float))
                print(r, json.dumps({k: (round(v, 3) if isinstance(v, float) else [round(u, 3) for u in v]) for k, v in s.items()}))
            except Exception as e: print(r, 'FAIL', e)
    else:
        apply_fg_cycle(pub)
