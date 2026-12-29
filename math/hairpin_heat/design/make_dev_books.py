"""Hand-picked rounds for the frontend's dev mode, straight from the round logic.

    /Applications/anaconda3/envs/math-sdk/bin/python games/hairpin_heat/design/make_dev_books.py

Writes wp-bounty/apps/HairpinHeat/src/dev/devBooks.json: {name: [book, ...]} with books in
the RGS shape {id, payoutMultiplier, state: [events]}. Every category the presentation has to
handle gets a few rounds, found by playing seeded rounds until one fits.
"""
import json, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__)); GAME = os.path.abspath(os.path.join(HERE, '..')); ROOT = os.path.abspath(os.path.join(GAME, '..', '..'))
sys.path.insert(0, GAME); sys.path.insert(0, ROOT); os.chdir(ROOT)
from game_config import GameConfig  # noqa: E402
from gamestate import GameState  # noqa: E402
from src.wins.win_manager import WinManager  # noqa: E402

OUT = os.path.normpath(os.path.join(ROOT, '..', 'wp-bounty', 'apps', 'HairpinHeat', 'src', 'dev', 'devBooks.json'))
config = GameConfig(); st = GameState(config)


def setup(mode, criteria):
    st.betmode, st.criteria = mode, criteria
    st.win_manager = WinManager(config.basegame_type, config.freegame_type, config.wincap)
    st.library = {}; st.recorded_events = {}; st._recorded_book_ids = {}; st._payout_ints = []; st.num_sims = 1


def play(mode, criteria, seed):
    setup(mode, criteria); random.seed(seed)
    st.sim = seed; st.reset_book()
    st.play_round(st.get_current_distribution_conditions()['force_layout']); st.temp_wins = []
    ev = json.loads(json.dumps(st.book.events))
    return {'id': seed, 'payoutMultiplier': int(round(st.final_win * 100)), 'state': ev}


def first(ev):
    return next(i for i, e in enumerate(ev) if e['type'] == 'setTotalWin')


def has(ev, t, **kw):
    return [e for e in ev if e['type'] == t and all(e.get(k) == v for k, v in kw.items())]


def car_cells(b):
    return [len(e['cells']) for e in b['state'] if e['type'] == 'carReel']


WANT = {
    # name: (mode, criteria, predicate on (book), how many)
    'baseNoWin': ('base', 'basegame', lambda b: b['payoutMultiplier'] == 0 and len(b['state']) == 3, 2),
    'baseWin': ('base', 'basegame', lambda b: 0 < b['payoutMultiplier'] < 1000 and not has(b['state'], 'carReel') and not has(b['state'], 'duelReel'), 3),
    'baseScatter2': ('base', 'basegame', lambda b: sum(b['state'][0]['anticipation']) > 0, 2),
    'baseCar1': ('base', 'basegame', lambda b: car_cells(b) == [1], 2),
    'baseCar3': ('base', 'basegame', lambda b: car_cells(b) == [3] and 0 < b['payoutMultiplier'] < 1000, 2),
    'baseCar4': ('base', 'basegame', lambda b: car_cells(b) == [4] and 0 < b['payoutMultiplier'] < 1000, 2),
    'baseCar5': ('base', 'basegame', lambda b: car_cells(b) == [5] and 0 < b['payoutMultiplier'] < 1000, 2),
    'baseCarDry': ('base', 'basegame', lambda b: len(car_cells(b)) == 1 and car_cells(b)[0] >= 3 and b['payoutMultiplier'] == 0, 1),
    'baseCarBigMult': ('base', 'basegame', lambda b: len(car_cells(b)) == 1 and has(b['state'], 'carReel')[0]['multiplier'] >= 50, 1),
    'baseCarTwo': ('base', 'basegame', lambda b: len(car_cells(b)) == 2 and b['payoutMultiplier'] > 0, 2),
    'baseDuelShown': ('base', 'basegame', lambda b: len(has(b['state'], 'duelReel', expanded=True)) == 1 and len(has(b['state'], 'duelReel')) == 1, 3),
    'baseDuelIdle': ('base', 'basegame', lambda b: has(b['state'], 'duelReel') and not has(b['state'], 'duelReel', expanded=True), 2),
    'baseDuelTwo': ('base', 'basegame', lambda b: len(has(b['state'], 'duelReel', expanded=True)) == 2, 1),
    'midWin': ('base', 'basegame', lambda b: 1000 <= b['payoutMultiplier'] < 2500, 2),
    'bigWin': ('base', 'basegame', lambda b: 2500 <= b['payoutMultiplier'] < 5000, 1),
    'superWin': ('base', 'basegame', lambda b: 5000 <= b['payoutMultiplier'] < 10000, 1),
    'megaWin': ('base', 'basegame', lambda b: 10000 <= b['payoutMultiplier'] < 60000, 1),
    'buyCar': ('buy_car', 'basegame', lambda b: b['payoutMultiplier'] > 0, 2),
    'buyDuel': ('buy_vs', 'basegame', lambda b: len(has(b['state'], 'duelReel', expanded=True)) == 2, 2),
    'bonus': ('bonus', 'freegame', lambda b: len(has(b['state'], 'freeSpinRetrigger')) == 0, 1),
    'bonusRetrigger': ('bonus', 'freegame', lambda b: len(has(b['state'], 'freeSpinRetrigger')) >= 1, 2),
    'superNoSlash': ('super_bonus', 'superfreegame', lambda b: not has(b['state'], 'duelSpin'), 1),
    'superSlash1': ('super_bonus', 'superfreegame', lambda b: len(has(b['state'], 'duelSpin')) == 1, 2),
    'superSlash2': ('super_bonus', 'superfreegame', lambda b: len(has(b['state'], 'duelSpin')) == 2, 1),
    'superSlash3': ('super_bonus', 'superfreegame', lambda b: len(has(b['state'], 'duelSpin')) >= 3, 1),
    'naturalFg': ('base', 'freegame', lambda b: True, 1),
    'naturalSfg': ('base', 'superfreegame', lambda b: True, 1),
    'wincap': ('super_bonus', 'wincap', lambda b: b['payoutMultiplier'] == 2000000, 1),
}
out = {}
for name, (mode, criteria, pred, n) in WANT.items():
    got = []
    for seed in range(1, 400000):
        b = play(mode, criteria, seed)
        if pred(b):
            got.append(b)
            if len(got) == n: break
    out[name] = got
    print(f'{name:16s} {len(got)}/{n}  payouts {[b["payoutMultiplier"] / 100 for b in got]}  events {[len(b["state"]) for b in got]}')
json.dump(out, open(OUT, 'w'), separators=(',', ':'))
print('wrote', OUT, round(os.path.getsize(OUT) / 1024), 'KB')
