"""Weights for the published lookup tables, set directly instead of by the search optimizer.

    /Applications/anaconda3/envs/math-sdk/bin/python games/bounty_blade/design/weigh_books.py [--write]

Why not the optimizer's tables: on this game its first solution put two thirds of the base game's
return on a 0.6% slice of 50-100x wins and left almost nothing between 1x and 10x, and it cut the
VOLLEY to 1 spin in 22 (Stone's figure is about 1 in 14). Its answer also changes from run to run.

What this does instead. Every simulated book already sits in a cell: the kind of spin (plain,
VOLLEY, DUEL shown, DUEL not shown, free game, super free game, max win) and whether it paid. Each
cell gets the share of spins the SPEC asks for, and inside a cell the simulated (natural) spread of
wins is kept and only TILTED smoothly, weight proportional to (1 + win)^-a, with `a` solved so the
cell's mean is the one that makes the mode's RTP exact. So frequencies are what was agreed, the
shape has no holes, and the result is the same every time it is run.

Without --write it only prints the tables it would install. With --write the optimizer's tables
are first copied to design/logs/lut_optimizer/ and the new ones replace library/publish_files.
"""
import csv, json, os, shutil, subprocess, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__))
PUB = os.path.join(HERE, '..', 'library', 'publish_files')
TOTAL = 2 ** 50
CAP = 20000.0
NAT = json.load(open(os.path.join(HERE, 'natural_base.json')))

# ---- targets ---------------------------------------------------------------------------------
RTP = {'base': 0.9603, 'buy_fire': 0.9604, 'buy_vs': 0.9605, 'bonus': 0.9606, 'super_bonus': 0.9608}
COST = {'base': 1, 'buy_fire': 60, 'buy_vs': 60, 'bonus': 100, 'super_bonus': 200}
CAP_RTP = 0.001                       # share of each mode's RTP that comes from the 20,000x books
BASE = {
    'volley': 1 / 14,                 # Stone 2026-11-13: about one spin in 14
    'duel_lands': 1 / 9,              # about one spin in 9 ...
    'duel_shown': 1 / 12,             # ... about three quarters of them played out
    'free game': (1 / 200, 60.0),     # one in 200, average 60x
    'super free game': (1 / 1500, 150.0),
    'duel_shown_mean': 2.9,           # reference sample: 3.45x
}
# Super free game by number of SLASH SPINs unlocked. Simulated naturally 30% of bought super free
# games unlock none (median 8.6x for a 200x buy); the reference sample had 1 in 10. The shares are
# set here and one common tilt keeps the mode's mean. A count with no simulated book gives its
# share to the others in proportion.
SFG_SHARE = {0: 0.125, 1: 0.72, 2: 0.133, 3: 0.02, 4: 0.002}


def books(mode):
    p = subprocess.Popen(['zstd', '-dc', os.path.join(PUB, f'books_{mode}.jsonl.zst')], stdout=subprocess.PIPE)
    for line in p.stdout:
        yield json.loads(line)


def kind_of(b):
    ev = b['events']
    trig = [e for e in ev if e['type'] == 'freeSpinTrigger']
    if b['payoutMultiplier'] >= CAP * 100: return 'cap'
    if trig and trig[0]['bonusType'] == 'SFG': return f"sfg{sum(1 for e in ev if e['type'] == 'duelSpin')}"
    if trig: return 'free game'
    first = next(k for k, e in enumerate(ev) if e['type'] == 'setTotalWin'); head = ev[:first]
    if any(e['type'] == 'fireReel' for e in head): return 'volley'
    if any(e['type'] == 'duelReel' and e['expanded'] for e in head): return 'duel_shown'
    if any(e['type'] == 'duelReel' for e in head): return 'duel_idle'
    return 'plain'


def tilt(pays, target):
    """Relative weights (1 + p)^-a over `pays` with mean `target`; returns (weights, a)."""
    import math
    lo, hi = -6.0, 12.0
    logs = [math.log1p(p) for p in pays]
    def mean(a):
        m = max(-a * l for l in logs)
        w = [math.exp(-a * l - m) for l in logs]
        return sum(wi * p for wi, p in zip(w, pays)) / sum(w), w
    assert min(pays) <= target <= max(pays), (min(pays), target, max(pays))
    for _ in range(80):
        mid = (lo + hi) / 2
        m, w = mean(mid)
        if m > target: lo = mid
        else: hi = mid
    m, w = mean((lo + hi) / 2)
    s = sum(w)
    return [wi / s for wi in w], (lo + hi) / 2


def tilt_group(groups, target):
    """groups: [(share, pays)]. One exponent `a` for all; inside a group weights are (1 + p)^-a
    normalised to the group's share. Returns ([weights per group], a, [group means])."""
    import math
    def build(a):
        out, means = [], []
        for share, pays in groups:
            logs = [math.log1p(p) for p in pays]; m = max(-a * l for l in logs)
            w = [math.exp(-a * l - m) for l in logs]; t = sum(w)
            out.append([share * wi / t for wi in w]); means.append(sum(wi * p for wi, p in zip(w, pays)) / t)
        return out, means
    lo, hi = -6.0, 12.0
    for _ in range(80):
        mid = (lo + hi) / 2; _, means = build(mid)
        if sum(sh * m for (sh, _), m in zip(groups, means)) > target: lo = mid
        else: hi = mid
    a = (lo + hi) / 2; out, means = build(a)
    got = sum(sh * m for (sh, _), m in zip(groups, means))
    assert abs(got - target) < 1e-6 * max(1, target), (got, target)
    return out, a, means


def plan(mode):
    """{book id: probability} for one mode, and a report."""
    ids = collections.defaultdict(list); pay = {}
    for b in books(mode):
        k = kind_of(b); p = b['payoutMultiplier'] / 100
        ids[(k, p > 0)].append(b['id']); pay[b['id']] = p
    cost = COST[mode]; target = RTP[mode] * cost
    prob = {}; rep = []
    p_cap = CAP_RTP * cost / CAP
    cap_ids = ids[('cap', True)]
    for i in cap_ids: prob[i] = p_cap / len(cap_ids)
    remaining_rtp = target - p_cap * CAP

    def uniform(cell, p):
        for i in ids[cell]: prob[i] = p / len(ids[cell])

    def sfg(p, mean):
        """All super-free-game books: probability p in total, mean `mean`, shares by SLASH SPIN count."""
        have = {n: ids[(f'sfg{n}', True)] + ids[(f'sfg{n}', False)] for n in SFG_SHARE}
        have = {n: v for n, v in have.items() if v}
        tot = sum(SFG_SHARE[n] for n in have)
        groups = [(SFG_SHARE[n] / tot, [pay[i] for i in have[n]]) for n in have]
        w, a, means = tilt_group(groups, mean)
        for (n, cell_ids), wg, m in zip(have.items(), w, means):
            for i, wi in zip(cell_ids, wg): prob[i] = p * wi
            rep.append(f'    SFG {n} SLASH SPIN  {SFG_SHARE[n] / tot:6.1%} of super free games  mean {m:8.1f}x  books {len(cell_ids)}')
        rep.append(f'    super free game  1 in {1 / p:9.1f}  mean {mean:8.2f}x  tilt a={a:+.3f}')

    def tilted(cell, p, mean):
        w, a = tilt([pay[i] for i in ids[cell]], mean)
        for i, wi in zip(ids[cell], w): prob[i] = p * wi
        rep.append(f'    {cell[0]:16s} 1 in {1 / p:9.1f}  mean {mean:8.2f}x  tilt a={a:+.3f}  books {len(ids[cell])}')

    if mode == 'base':
        nat = NAT['base']
        pf, mf = BASE['free game']; ps, ms = BASE['super free game']
        tilted(('free game', True), pf, mf); sfg(ps, ms)
        remaining_rtp -= pf * mf + ps * ms
        P = {'volley': BASE['volley'], 'duel_shown': BASE['duel_shown'], 'duel_idle': BASE['duel_lands'] - BASE['duel_shown']}
        P['plain'] = 1 - p_cap - pf - ps - sum(P.values())
        nat_mean = lambda cell: sum(pay[i] for i in ids[cell]) / len(ids[cell])
        for k in ('plain', 'duel_idle'):                       # natural spread, natural pay share
            pw = P[k] * nat[k]['pays']
            uniform((k, True), pw); uniform((k, False), P[k] - pw)
            remaining_rtp -= pw * nat_mean((k, True))
            rep.append(f'    {k:16s} 1 in {1 / P[k]:9.1f}  pays {nat[k]["pays"]:.1%}  mean when it pays {nat_mean((k, True)):.2f}x (natural)')
        tilted(('duel_shown', True), P['duel_shown'], BASE['duel_shown_mean'])
        remaining_rtp -= P['duel_shown'] * BASE['duel_shown_mean']
        pw = P['volley'] * nat['volley']['pays']
        uniform(('volley', False), P['volley'] - pw)
        tilted(('volley', True), pw, remaining_rtp / pw)
        rep.append(f'    (VOLLEY pays {nat["volley"]["pays"]:.1%} of the time; mean over all VOLLEY spins {remaining_rtp / P["volley"]:.2f}x)')
    elif mode == 'super_bonus':
        assert all(c[0].startswith('sfg') or c[0] == 'cap' for c in ids), sorted(ids)
        sfg(1 - p_cap, remaining_rtp / (1 - p_cap))
    else:
        zero = [c for c in ids if not c[1]]
        win = [c for c in ids if c[1] and c[0] != 'cap']
        n_zero = sum(len(ids[c]) for c in zero)
        if mode in ('buy_fire', 'buy_vs'):
            nat = NAT[mode]
            p_zero = sum(v['share'] * (1 - v['pays']) for v in nat.values())
        else:
            p_zero = 0.0
            assert n_zero == 0, f'{mode}: {n_zero} zero-win books but no share for them'
        for c in zero: uniform(c, p_zero * len(ids[c]) / n_zero)
        merged = ('paying', True); ids[merged] = [i for c in win for i in ids[c]]
        pw = 1 - p_cap - p_zero
        tilted(merged, pw, remaining_rtp / pw)
        if p_zero: rep.append(f'    pays nothing     {p_zero:.2%} of the time (natural share)')
    assert abs(sum(prob.values()) - 1) < 1e-9, sum(prob.values())
    assert len(prob) == len(pay)
    return prob, pay, rep


for mode in COST:
    prob, pay, rep = plan(mode)
    rows = [(int(i), int(w), int(p)) for i, w, p in csv.reader(open(os.path.join(PUB, f'lookUpTable_{mode}_0.csv')))]
    assert all(abs(pay[i] * 100 - p) < 0.5 for i, _, p in rows), 'table payouts differ from the books'
    new = [(i, max(1, round(prob[i] * TOTAL)), p) for i, _, p in rows]
    W = sum(w for _, w, _ in new)
    rtp = sum(w * p for _, w, p in new) / (W * COST[mode] * 100)
    print(f'{mode:12s} RTP {rtp:.6%}  hit {sum(w for _, w, p in new if p > 0) / W:.2%}  total weight {W}')
    for line in rep: print(line)
    if '--write' in sys.argv:
        keep = os.path.join(HERE, 'logs', 'lut_optimizer'); os.makedirs(keep, exist_ok=True)
        src = os.path.join(PUB, f'lookUpTable_{mode}_0.csv')
        if not os.path.exists(os.path.join(keep, os.path.basename(src))): shutil.copy(src, keep)
        with open(src, 'w', newline='') as fh:
            for i, w, p in new: fh.write(f'{i},{w},{p}\n')
if '--write' in sys.argv: print('written to library/publish_files (optimizer tables kept in design/logs/lut_optimizer)')
