"""Published figures of each mode, weighted by the published lookup tables (house-rules A8/A9/A10; SPEC 3.1a, 3.1b).

Every mode: RTP, sd / cost (stakecli's sigma), median / cost, share of rounds getting back under half the price, at
least the price, 5x the price, and how many rounds per 25,000x. Spin modes (base and the ante tiers, wins on the 1x
bet) add the free-game period and mean (books with a freeSpinTrigger), the hit rate, ETL40 (stakecli's: the RTP
share paid by wins of 40x the MODE PRICE or more, i.e. 120x / 240x of the 1x bet in the 3x / 6x tiers) and how
often a spin wins 100x / 1,000x / 5,000x of the 1x bet.

  python published_numbers.py          (all modes; the json is rewritten with exactly the modes asked for)
"""
import csv, json, math, sys
import check_books as cb

COST = {"base": 1, "ante": 3, "ante_vip": 6, "matinee": 50, "bonus": 100, "super_bonus": 200, "gala": 500,
        "revue": 1000}
SPIN_MODES = ("base", "ante", "ante_vip")


def lut(mode):
    w = {}
    for r in csv.reader(open(f"library/publish_files/lookUpTable_{mode}_0.csv")):
        w[int(r[0])] = (int(r[1]), int(r[2]) / 100)
    return w


out = {}
for mode in sys.argv[1:] or list(COST):
    t = lut(mode); W = sum(x for x, _ in t.values())
    cost = COST[mode]
    mean = sum(x * p for x, p in t.values()) / W
    rtp = mean / cost
    sd = math.sqrt(sum(x * (p - mean) ** 2 for x, p in t.values()) / W) / cost
    pays = sorted((p, x) for x, p in t.values())
    acc, med = 0, None
    for p, x in pays:
        acc += x
        if med is None and acc >= W / 2:
            med = p
    share = lambda f: round(sum(x for x, p in t.values() if f(p)) / W, 4)
    caps = sum(x for x, p in t.values() if p >= 25000)
    row = dict(cost=cost, rtp=round(rtp, 6), sd=round(sd, 2), median_x_cost=round(med / cost, 2),
               below_half=share(lambda p: p < cost / 2), at_least_cost=share(lambda p: p >= cost),
               at_least_5x_cost=share(lambda p: p >= 5 * cost), every_cap=round(W / caps) if caps else None)
    if mode in SPIN_MODES:
        fs_w = fs_win = 0
        for b in cb.books(mode):
            if any(e["type"] == "freeSpinTrigger" for e in b["events"]):
                x, p = t[b["id"]]; fs_w += x; fs_win += x * p
        big = {k: sum(x for x, p in t.values() if p >= k) / W for k in (100, 1000, 5000)}
        row.update(fs_every=round(W / fs_w, 1), fs_mean_x=round(fs_win / fs_w, 1),
                   fs_rtp_share=round(fs_win / W / cost, 4), hit=round(sum(x for x, p in t.values() if p > 0) / W, 4),
                   etl40=round(sum(x * p for x, p in t.values() if p >= 40 * cost) / W / mean, 4),
                   every_100x=round(1 / big[100]), every_1000x=round(1 / big[1000]), every_5000x=round(1 / big[5000]))
    else:
        row.update(at_least_1000x=share(lambda p: p >= 1000))
    out[mode] = row
    print(mode, json.dumps(row), flush=True)
json.dump(out, open("published_numbers.json", "w"), indent=1)
