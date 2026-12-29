"""Tunnel Teller BONUS cycle (Stone 2026-12-04: 「Tunnel也降週期」→ every 80 spins, buy_coin untouched).

Deterministic post-step on the BASE lookup table only, after reweight_bonus.py.
Books, payouts and the other three modes are untouched.

- BONUS played (wincap books included) exactly 1 in TRIGGER_SPINS.
- Kept at their exact weights (so their rate PER SPIN does not move):
  wincap books; BONUS books paying >= 100x, landing the teller or opening the
  vault; base spins showing a prize ore (Stone 12-02 「每 12 手一次，倍數大小不變」).
- The other BONUS books fill the rest of the BONUS probability, tilted towards
  lower payouts with one exponential factor until all BONUS books return FG_RTP.
- Non-ore paying base spins keep their total probability (hit rate) and are
  tilted with one factor so the mode RTP does not move; zero spins take the rest.

Idempotent: a table equal to the recorded output is left alone; a table that is
neither the recorded input nor output refuses unless BONUS_CYCLE_NEW_BASELINE=1.

    /Applications/anaconda3/envs/math-sdk/bin/python games/TunnelTeller/design/bonus_cycle.py [publish_dir]
"""
import csv, hashlib, io, json, os, shutil, sys
from pathlib import Path
import numpy as np
import zstandard
from scipy.optimize import brentq

PROFILE_ID = 'BONUSCYCLE-80-20261204'
TRIGGER_SPINS = 80
FG_RTP = 0.36
CAP = 1500000
GAME = Path(__file__).resolve().parent.parent
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def tags(pub):
    lut = np.array([[int(v) for v in r] for r in csv.reader(open(pub / 'lookUpTable_base_0.csv')) if r], dtype=np.int64)
    pos = {int(i): k for k, i in enumerate(lut[:, 0])}; seen = set()
    t = np.zeros((len(lut), 4), dtype=np.int64)  # bonus, teller, vault, prize ore
    with open(pub / 'books_base.jsonl.zst', 'rb') as h:
        for line in io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(h), encoding='utf-8'):
            if not line.strip(): continue
            b = json.loads(line); k = pos[b['id']]; seen.add(b['id']); ev = b['events']; ty = [e['type'] for e in ev]
            assert b['payoutMultiplier'] == lut[k, 2]
            t[k] = ['freeSpinTrigger' in ty, 'bonusCollector' in ty,
                    any(e['type'] == 'bonusVault' and e.get('action') == 'open' for e in ev),
                    any(c['type'] == 'multiplier' for e in ev if e['type'] == 'coinReveal' for c in e['coins'])]
    assert len(seen) == len(lut)
    return lut, t


def summary(lut, t, w):
    p = w / w.sum(); x = lut[:, 2] / 100; B = t[:, 0] > 0; mu = float(p @ x)
    qb = p[B] / p[B].sum(); xb = x[B]; o = np.argsort(xb); c = np.cumsum(qb[o])
    return {'rtp': mu, 'sd': float(np.sqrt(p @ (x - mu) ** 2)), 'bonus_one_in': float(1 / p[B].sum()),
            'bonus_mean_x': float(p[B] @ x[B] / p[B].sum()), 'bonus_median_x': float(xb[o][np.searchsorted(c, .5)]),
            'bonus_share_under_10x': float(qb[xb < 10].sum()),
            'teller_one_in_spins': float(1 / p[B & (t[:, 1] > 0)].sum()), 'vault_one_in_spins': float(1 / p[B & (t[:, 2] > 0)].sum()),
            'bonus_1000x_one_in_spins': float(1 / p[B & (x >= 1000)].sum()), 'win_100x_one_in_spins': float(1 / p[x >= 100].sum()),
            'prize_ore_one_in': float(1 / p[t[:, 3] > 0].sum()), 'hit_one_in': float(1 / p[x > 0].sum()),
            'at_least_1x_one_in': float(1 / p[x >= 1].sum()), 'regular_rtp': float(p[~B] @ x[~B]),
            'cap_probability': float(p[lut[:, 2] == CAP].sum())}


def reweight(lut, t):
    w = lut[:, 1].astype(np.int64); p = w / w.sum(); x = lut[:, 2] / 100
    B = t[:, 0] > 0; cap = lut[:, 2] == CAP; ore = t[:, 3] > 0
    keep = (B & ~cap & ((x >= 100) | (t[:, 1] > 0) | (t[:, 2] > 0))) | (~B & ore & (x > 0)) | cap
    F = B & ~keep; R = ~B & (x > 0) & ~keep; Z = ~B & (x == 0) & ~keep
    assert not (Z & ore).any()

    def tilt(mask, mass, rtp):
        def build(lam):
            e = p[mask] * np.exp(-lam * x[mask] / 100); q = np.zeros(len(p)); q[mask] = e / e.sum() * mass; return q
        return build(brentq(lambda l: build(l) @ x - rtp, -50, 300))

    mu = float(p @ x); kb = keep & B
    q = np.where(keep, p, 0.0)
    q += tilt(F, 1 / TRIGGER_SPINS - p[kb].sum(), FG_RTP - p[kb] @ x[kb])
    q += tilt(R, p[R].sum(), mu - FG_RTP - p[keep & ~B] @ x[keep & ~B])
    q[Z] = p[Z] / p[Z].sum() * (1 - q.sum())
    total = int(w.sum()); raw = q * total; out = np.floor(raw).astype(np.int64); out[keep] = w[keep]
    rest = total - int(out.sum()); free = np.flatnonzero(~keep)
    if rest > 0: out[free[np.argsort((raw - np.floor(raw))[free])[-rest:]]] += 1
    lifted = int((out < 1).sum()); out[out < 1] = 1
    zid = np.flatnonzero(Z); out[zid[np.argmax(out[zid])]] -= lifted
    assert out.min() > 0 and int(out.sum()) == total and np.array_equal(out[keep], w[keep])
    s = summary(lut, t, out.astype(float))
    assert abs(s['rtp'] - mu) < 2e-6, (s['rtp'], mu)
    assert abs(s['bonus_one_in'] - TRIGGER_SPINS) < 0.01, s['bonus_one_in']
    return out


def apply_bonus_cycle(pub=None):
    pub = Path(pub or GAME / 'library/publish_files').resolve(); lib = pub.parent
    table = pub / 'lookUpTable_base_0.csv'; book = pub / 'books_base.jsonl.zst'
    state = lib / 'bonus_cycle_applied.json'; policy = sha(__file__)
    if state.exists():
        prev = json.loads(state.read_text())
        if sha(table) == prev['output_sha256']:
            assert prev['book_sha256'] == sha(book) and prev['policy_sha256'] == policy, 'Books or policy changed; restore baseline'
            print('BONUS cycle already applied; unchanged.', flush=True); return prev
        assert sha(table) == prev['input_sha256'] or os.environ.get('BONUS_CYCLE_NEW_BASELINE') == '1', \
            'Base table is neither the recorded input nor output (set BONUS_CYCLE_NEW_BASELINE=1 after a fresh optimisation)'
    lut, t = tags(pub); out = reweight(lut, t)
    archive = lib / 'bonus_cycle_baselines' / (PROFILE_ID + '-' + sha(table)[:12]); archive.mkdir(parents=True, exist_ok=True)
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
        print(f"{k:26s} {report['before'][k]:12.4f} -> {report['after'][k]:12.4f}", flush=True)
    return report


if __name__ == '__main__':
    apply_bonus_cycle(sys.argv[1] if len(sys.argv) > 1 else None)
