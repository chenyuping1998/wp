"""12-13 third round (HEROSQUAD_第三輪動作生圖單): cut the delivered keys + in-betweens into castbig sheets
without re-running the whole build_hero_cels.main (which redoes every hero, symbol and the scene).

castbig/<hero>_win_small.json  <- K-win-small-b (knight only: keeps sword and shield)
castbig/<hero>_flourish.json   <- <P>-flourish-a      (15)
castbig/<hero>_sigh_kneel.json <- <P>-sigh-kneel-a    (15)
castbig/<hero>_standup.json    <- <P>-standup-a       (12)
Same placement as build_hero_cels.hero_extras (BIG canvas, BIG_X, foot line)."""
import build_hero_cels as hc

HEROES = {'knight': 'K', 'mage': 'M', 'archer': 'A'}
for name, p in HEROES.items():
    idle = hc.columns(hc.key(hc.src(f'{p}-idle-a')), 6)
    hc.REST[p] = hc.pixelize(idle[0][0], hc.REST_H / idle[0][0].shape[0])
    jobs = [(f'{p}-flourish-a', 'flourish'), (f'{p}-sigh-kneel-a', 'sigh_kneel'), (f'{p}-standup-a', 'standup')]
    if p == 'K':
        jobs.insert(0, ('K-win-small-b', 'win_small'))
    for code, act in jobs:
        d = hc.assemble(code, 'body')
        if not d:
            hc.report.append(f'  {code}: not assembled')
            continue
        (bw, bh), bfoot, f = hc.BIG
        hc.sheet(f'castbig/{name}_{act}.json', hc.place(d, (bw, bh), (hc.BIG_X, bfoot), f), bfoot / bh, f, code, hc.BIG_X / bw)
print('\n'.join(hc.report))
