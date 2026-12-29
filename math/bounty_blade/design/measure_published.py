"""What the optimized books actually give the player, read from library/publish_files.

    /Applications/anaconda3/envs/math-sdk/bin/python games/bounty_blade/design/measure_published.py [mode ...]

Per mode: RTP, hit rate, share of the weight at the cap, tail above 5,000x; for `base` also how
often the player sees a VOLLEY, a DUEL (landed / shown), a free game and a super free game.
Also asserts this game's own rules on every book (SPEC section 6, point 3).
"""
import csv, json, os, subprocess, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__))
PUB = os.path.join(HERE, '..', 'library', 'publish_files')
COST = {'base': 1, 'buy_fire': 60, 'buy_vs': 60, 'bonus': 100, 'super_bonus': 200}
WINCAP = 2000000


def books(mode):
    p = subprocess.Popen(['zstd', '-dc', os.path.join(PUB, f'books_{mode}.jsonl.zst')], stdout=subprocess.PIPE)
    for line in p.stdout:
        yield json.loads(line)


def check_rules(b, mode, bad):
    """Assert the mechanics on one book; append a message to `bad` for every breach."""
    ev = b['events']; i = 0; total = 0; points = 0; duels = 0; expect_fs = None; fs = 0; sfg = False
    while i < len(ev):
        e = ev[i]; t = e['type']
        if t == 'reveal':
            board = [[c['name'] for c in col[1:-1]] for col in e['board']]
            kinds = {n for col in board for n in col if n in ('FIRE', 'VS', 'KILL', 'S')}
            if len(kinds) > 1: bad.append(f'{mode} #{b["id"]}: two special kinds on a board {kinds}')
            for col in board:
                if sum(n in ('FIRE', 'VS', 'KILL', 'S') for n in col) > 1: bad.append(f'{mode} #{b["id"]}: two specials on a reel')
            if any(n == 'W' for col in board for n in col): bad.append(f'{mode} #{b["id"]}: WILD on a revealed board')
            j = i + 1; mult = {}; wilds = set(); wins = []
            fire_reels = [r for r, col in enumerate(board) if 'FIRE' in col]
            while j < len(ev) and ev[j]['type'] in ('fireReel', 'duelReel', 'winInfo', 'setWin', 'wincap', 'setTotalWin'):
                x = ev[j]
                if x['type'] == 'fireReel':
                    mult[x['reel']] = x['multiplier']
                    for w in x['wilds']:
                        cell = (w['reel'], w['row'] - 1)
                        if cell in wilds or w['reel'] in fire_reels or board[cell[0]][cell[1]] in ('S', 'FIRE', 'VS', 'KILL'):
                            bad.append(f'{mode} #{b["id"]}: bad throw target {w}')
                        wilds.add(cell)
                    if not 1 <= len(x['wilds']) <= 6: bad.append(f'{mode} #{b["id"]}: {len(x["wilds"])} throws')
                if x['type'] == 'duelReel': mult[x['reel']] = x['multiplier']
                if x['type'] == 'winInfo': wins = x['wins']
                j += 1
            for w in wins:
                want = sum(m for r, m in mult.items() if r < w['kind']) or 1
                if w['meta']['multiplier'] != want or w['win'] != w['meta']['winWithoutMult'] * want:
                    bad.append(f'{mode} #{b["id"]}: line multiplier {w["meta"]["multiplier"]} expected {want}')
            for x in ev[i + 1:j]:
                if x['type'] == 'duelReel' and x['expanded'] != any(w['kind'] > x['reel'] for w in wins):
                    bad.append(f'{mode} #{b["id"]}: expanded flag wrong on reel {x["reel"]}')
            i = j; continue
        if t == 'freeSpinTrigger':
            sfg = e['bonusType'] == 'SFG'; expect_fs = e['totalFs']
            if e['totalFs'] != 10 or len(e['positions']) != (4 if sfg else 3): bad.append(f'{mode} #{b["id"]}: trigger {e}')
        if t == 'updateFreeSpin': fs = e['amount']
        if t == 'freeSpinRetrigger':
            add = e['totalFs'] - expect_fs; expect_fs = e['totalFs']
            ok = add == 3 and not e['positions'] if sfg else (add, len(e['positions'])) in ((2, 2), (4, 3))
            if not ok: bad.append(f'{mode} #{b["id"]}: retrigger +{add} with {len(e["positions"])} cells')
        if t == 'duelProgress':
            points += e['added']
            if e['points'] != points: bad.append(f'{mode} #{b["id"]}: meter {e["points"]} expected {points}')
        if t == 'duelSpin':
            duels += 1
            if e['count'] != duels or e['kills'] != min(duels + 1, 5) or duels > 4 or duels > points // 6:
                bad.append(f'{mode} #{b["id"]}: duelSpin {e} after {points} points')
        i += 1
    capped = b['payoutMultiplier'] >= WINCAP
    if expect_fs is not None and not capped and fs != expect_fs: bad.append(f'{mode} #{b["id"]}: played {fs} of {expect_fs} spins')
    if sfg and not capped and duels != min(points // 6, 4): bad.append(f'{mode} #{b["id"]}: {duels} SLASH SPINs for {points} points')


for mode in (sys.argv[1:] or list(COST)):
    w = {}; pay = {}
    for i, wt, p in csv.reader(open(os.path.join(PUB, f'lookUpTable_{mode}_0.csv'))):
        w[int(i)] = int(wt); pay[int(i)] = int(p)
    W = sum(w.values()); cost = COST[mode] * 100
    rtp = sum(w[i] * pay[i] for i in w) / (W * cost)
    hit = sum(w[i] for i in w if pay[i] > 0) / W
    cap = sum(w[i] for i in w if pay[i] >= WINCAP) / W
    etl5 = sum(w[i] * pay[i] for i in w if pay[i] >= 500000) / (W * cost)
    tiers = [(1000, '10x'), (2500, '25x'), (10000, '100x'), (100000, '1000x')]
    line = f'{mode:12s} RTP {rtp:.4%}  hit {hit:6.2%}  books {len(w)}  cap rows {sum(pay[i] >= WINCAP for i in w)} (1 in {1 / cap:,.0f})  return above 5,000x {etl5:.3%}  ' if cap else f'{mode:12s} RTP {rtp:.4%}  NO CAP ROW  '
    line += '  '.join(f'>={n} 1 in {W / max(1, sum(w[i] for i in w if pay[i] >= t * COST[mode])):,.0f}' for t, n in tiers)
    print(line)
    cnt = collections.Counter(); bad = []; seen = 0; slash = collections.Counter(); crit = collections.Counter(); vals = collections.defaultdict(float)
    for b in books(mode):
        seen += 1; ev = b['events']; wt = w[b['id']]
        first = next(k for k, e in enumerate(ev) if e['type'] == 'setTotalWin')
        head = ev[:first]
        if any(e['type'] == 'fireReel' for e in head): cnt['volley'] += wt
        if any(e['type'] == 'duelReel' for e in head): cnt['duel lands'] += wt
        if any(e['type'] == 'duelReel' and e['expanded'] for e in head): cnt['duel shown'] += wt
        trig = [e for e in ev if e['type'] == 'freeSpinTrigger']
        if trig:
            k = 'super free game' if trig[0]['bonusType'] == 'SFG' else 'free game'
            cnt[k] += wt; vals[k] += wt * b['payoutMultiplier'] / 100
            if k == 'super free game': slash[sum(e['type'] == 'duelSpin' for e in ev)] += wt
        check_rules(b, mode, bad)
    if seen != len(w): bad.append(f'{mode}: {seen} books for {len(w)} table rows')
    for k, v in cnt.items():
        extra = f', average {vals[k] / v:.1f}x' if k in vals else ''
        print(f'    {k:16s} 1 in {W / v:,.1f}{extra}')
    if slash:
        tot = sum(slash.values()); print('    SLASH SPINs per super free game:', {k: f'{v / tot:.1%}' for k, v in sorted(slash.items())})
    print(f'    rule checks: {"all pass" if not bad else str(len(bad)) + " FAIL"}')
    for m in bad[:5]: print('     ', m)
