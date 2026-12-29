"""In-memory trial (no books): give HEAD TO HEAD (VS) its own base table, stronger than the car's, then weight
the base game the way weigh_books.py does under several car/duel budgets. Reports what a car board and a
shown duel pay and which plates they show. FG/SFG pays for the base weighting come from the cached hv sims
(their shape does not move the car/duel numbers; the FG cell is tilted to its 75x target anyway)."""
import json, math, os, random, sys, time
GAME = "/Users/stone/stake-engine/math-sdk/games/hairpin_heat"; ROOT = "/Users/stone/stake-engine/math-sdk"
sys.path.insert(0, GAME); sys.path.insert(0, ROOT); sys.path.insert(0, GAME + "/design"); os.chdir(ROOT)
import game_config as gc
from measure_raw import setup
import try_volatility as TV

VS_BASE = {2: 60, 4: 110, 5: 130, 6: 110, 7: 100, 8: 100, 9: 70, 10: 100,
           15: 90, 20: 55, 25: 35, 50: 12, 75: 4, 100: 2, 200: 0.6}
mean = lambda t: sum(k * v for k, v in t.items()) / sum(t.values())
print(f"table means: VS old (MULT_LOW) {mean(gc.MULT_LOW):.2f}  car {mean(gc.MULT_CAR_BASE):.2f}  VS new {mean(VS_BASE):.2f}")
variant = sys.argv[1] if len(sys.argv) > 1 else "new"
N = int(sys.argv[2]) if len(sys.argv) > 2 else 300000
VS_BASE5 = {5: 130, 6: 120, 7: 110, 8: 110, 9: 80, 10: 110, 15: 95, 20: 60, 25: 38, 50: 13, 75: 4.5, 100: 2.2, 200: 0.7}
print(f"VS from x5 mean {mean(VS_BASE5):.2f}")
if variant == "new":
    gc.MULTS["base"][gc.VS] = VS_BASE
if variant == "new5":
    gc.MULTS["base"][gc.VS] = VS_BASE5
from gamestate import GameState
config = gc.GameConfig(); state = GameState(config)
cache = os.path.join(GAME, "design", "logs", f"try_duel_base_{variant}_{N}.json")
if os.path.exists(cache):
    rows = json.load(open(cache))
else:
    random.seed(20261126); setup(state, "base", "basegame"); LAYOUT = state.get_current_distribution_conditions()["force_layout"]
    rows = []; t0 = time.time()
    for sim in range(N):
        state.sim = sim; state.reset_book(); state.play_round(LAYOUT); state.temp_wins = []
        win = round(state.final_win, 2); ev = state.book.events
        k = TV.kind_of(ev, win)
        first = next(i for i, e in enumerate(ev) if e["type"] == "setTotalWin")
        cars = [e["multiplier"] for e in ev[:first] if e["type"] == "carReel"]
        duels = [e["multiplier"] for e in ev[:first] if e["type"] == "duelReel" and e["expanded"]]
        rows.append((k, win, cars, duels))
        if sim % 50000 == 0: print(f"  {sim} {time.time()-t0:.0f}s", flush=True)
    json.dump(rows, open(cache, "w"))
print("rounds", len(rows))

# ── weighting (same cells as weigh_books.plan("base")) ───────────────────────────────────────────────
hv = json.load(open(GAME + "/design/logs/sims_hv_1.json"))
FG, SFG = hv["fg"]["fg"], hv["sfg"]["sfg"]
CAP = 20000.0; RTP = 0.9603; p_cap = 0.001 / CAP
by = {}
for i, (k, w, c, d) in enumerate(rows):
    by.setdefault(k, []).append(i)

def tilt(pays, target, b=0.0):
    logs = [math.log1p(p) for p in pays]
    if not (min(pays) < target < max(pays)): return None
    def build(a):
        e = [-a * l + b * l * l for l in logs]; m = max(e); w = [math.exp(x - m) for x in e]; s = sum(w); return [x / s for x in w]
    lo, hi = -8.0, 40.0
    for _ in range(90):
        mid = (lo + hi) / 2; w = build(mid)
        if sum(x * p for x, p in zip(w, pays)) > target: lo = mid
        else: hi = mid
    return build((lo + hi) / 2)

def wmed(pairs):
    pairs = sorted(pairs); half = sum(w for _, w in pairs) / 2; acc = 0
    for x, w in pairs:
        acc += w
        if acc >= half: return x
    return 0

def option(name, car, lands, shown, dmean, fg=(1 / 250, 75.0), sfg=(1 / 2000, 200.0)):
    prob = {}  # round index -> probability (base rounds only); fg/sfg tracked separately
    rest = RTP - p_cap * CAP
    pf, mf = fg; ps, ms = sfg
    rest -= pf * mf + ps * ms
    P = {"car": car, "duel_shown": shown, "duel_idle": lands - shown}
    P["plain"] = 1 - p_cap - pf - ps - sum(P.values())
    extra = []  # (pay, prob) of fg / sfg / cap for the profile
    for pays, p, m in ((FG, pf, mf), (SFG, ps, ms)):
        w = tilt(pays, m, 0.06); extra += [(x, p * wi) for x, wi in zip(pays, w)]
    extra.append((CAP, p_cap))
    for k in ("plain", "duel_idle"):
        ids = by[k]
        for i in ids: prob[i] = P[k] / len(ids)
        rest -= P[k] * sum(rows[i][1] for i in ids) / len(ids)
    ids = by["duel_shown"]; w = tilt([rows[i][1] for i in ids], dmean)
    if w is None: return print(f"{name}: duel mean {dmean} out of range")
    for i, wi in zip(ids, w): prob[i] = shown * wi
    rest -= shown * dmean
    ids = by["car"]; pay_ids = [i for i in ids if rows[i][1] > 0]; zero = [i for i in ids if rows[i][1] == 0]
    pw = car * len(pay_ids) / len(ids)
    if rest <= 0: return print(f"{name}: infeasible (car budget {rest:.3f})")
    w = tilt([rows[i][1] for i in pay_ids], rest / pw)
    if w is None: return print(f"{name}: car mean {rest / pw:.2f} out of range")
    for i, wi in zip(pay_ids, w): prob[i] = pw * wi
    for i in zero: prob[i] = (car - pw) / len(zero)
    out = {}
    for k, mi in (("car", 2), ("duel_shown", 3)):
        ids = by[k]; pk = sum(prob[i] for i in ids)
        paid = [(rows[i][1], prob[i]) for i in ids if rows[i][1] > 0]
        plates = [(m, prob[i]) for i in ids for m in rows[i][mi]]
        pl = sum(w for _, w in plates)
        out[k] = dict(freq=1 / pk, pays=sum(w for _, w in paid) / pk, mean=sum(rows[i][1] * prob[i] for i in ids) / pk, med=wmed(paid),
                      ge10=sum(prob[i] for i in ids if rows[i][1] >= 10) / pk, pmed=wmed(plates), pmean=sum(m * w for m, w in plates) / pl,
                      p2=sum(w for m, w in plates if m == 2) / pl, p10=sum(w for m, w in plates if m >= 10) / pl)
    allr = [(rows[i][1], p) for i, p in prob.items()] + extra
    tot = sum(p for _, p in allr); mu = sum(x * p for x, p in allr) / tot
    sd = math.sqrt(sum(p * (x - mu) ** 2 for x, p in allr) / tot); g1000 = sum(p for x, p in allr if x >= 1000) / tot
    hit = sum(p for x, p in allr if x > 0) / tot
    print(f"\n== {name}: RTP {mu:.4%} (total prob {tot:.6f}) hit {hit:.1%} std {sd:.1f} >=1000x 1 in {1 / g1000:,.0f}")
    for k, v in out.items():
        print(f"  {k:10s} 1 in {v['freq']:5.1f} pays {v['pays']:5.1%} mean {v['mean']:5.2f}x median-when-pays {v['med']:5.1f}x >=10x {v['ge10']:5.1%} | plate median x{v['pmed']} mean {v['pmean']:4.1f} x2 {v['p2']:5.1%} >=x10 {v['p10']:5.1%}")
    return out

nat = {k: len(v) / len(rows) for k, v in by.items()}
print("natural shares", {k: round(v, 4) for k, v in nat.items()})
print("natural duel shown mean", sum(rows[i][1] for i in by["duel_shown"]) / len(by["duel_shown"]), "car mean", sum(rows[i][1] for i in by["car"]) / len(by["car"]))
option("now (car 1/14, duel lands 1/9 shown 1/12 @2.0)", 1 / 14, 1 / 9, 1 / 12, 2.0)
option("same freq, duel 3.6", 1 / 14, 1 / 9, 1 / 12, 3.6)
option("duel shown 1/20 @5", 1 / 14, 1 / 15, 1 / 20, 5.0)
option("duel shown 1/24 @6", 1 / 14, 1 / 18, 1 / 24, 6.0)
option("duel shown 1/30 @6", 1 / 14, 1 / 22, 1 / 30, 6.0)
option("duel shown 1/30 @8", 1 / 14, 1 / 22, 1 / 30, 8.0)
option("duel shown 1/36 @8", 1 / 14, 1 / 26, 1 / 36, 8.0)
option("duel shown 1/30 @5.5", 1 / 14, 1 / 22, 1 / 30, 5.5)
option("duel shown 1/20 @4.5", 1 / 14, 1 / 15, 1 / 20, 4.5)
