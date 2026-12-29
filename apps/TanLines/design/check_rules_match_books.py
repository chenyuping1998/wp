"""Tan Lines: do the published books pay what the rules say? (Engine self-check [24] [26] [29] + "wins match the rules")
Every figure comes from what the player is shown (src/game/config.ts: paytable, paylines, feature) and is compared with
upload/TanLines/math/books_<mode>.jsonl.zst. Usage: check_rules_match_books.py <mode> [max books] (stops after 50 s; `pnpm check:rules` = all modes, 3,000 books each).
Replaces check_rules_match_wins.mjs, which is Hard Time's (Neon Frames, Collector) and crashes on this game."""
import sys,io,json,re,time,collections,zstandard
A='/Users/stone/stake-engine/wp-tanlines/apps/TanLines/src/game/config.ts'; M='/Users/stone/stake-engine/upload/TanLines/math/'
t=open(A).read(); cfg,_=json.JSONDecoder().raw_decode(t,t.index('{'))
mode=sys.argv[1]; N=int(sys.argv[2]) if len(sys.argv)>2 else 10**9; T0=time.time()
pay={s:{int(k):float(v) for e in (d.get('paytable') or []) for k,v in e.items()} for s,d in cfg['symbols'].items()}
lines=[cfg['paylines'][k] for k in sorted(cfg['paylines'],key=int)]; F=cfg['feature']; CAP=cfg['betModes'][mode]['max_win']*100
bad=[]; c=collections.Counter()
def err(b,m): c['BAD']+=1; len(bad)<8 and bad.append(f'book {b}: {m}')
def expect(bd,mult):
    out={}
    for i,l in enumerate(lines):
        names=[bd[r][l[r]] for r in range(len(bd))]; first=next((x for x in names if x!='W'),'W')
        best=0
        for s in {first,'W'}:
            n=0
            while n<len(names) and names[n] in (s,'W'): n+=1
            if s=='W': n=next((k for k,x in enumerate(names) if x!='W'),len(names))
            if s!='S': best=max(best,max((v for k,v in pay.get(s,{}).items() if k==n),default=0))
        if best: out[i]=round(best*100*mult)
    return out
for raw in io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(open(M+f'books_{mode}.jsonl.zst','rb')),encoding='utf8'):
    if c['books']>=N or time.time()-T0>50: break
    b=json.loads(raw); c['books']+=1; i=b['id']; mult=1; fs=False; total=0; pend=None; capd=b['payoutMultiplier']>=CAP; pts=None; tot=None; won=True
    def settle():
        global total
        if pend is not None and expect(*pend): (capd or err(i,f'board pays {sum(expect(*pend).values())} by the rules, book shows no win'))
    for e in b['events']:
        k=e['type']
        if k=='reveal':
            if pend: settle()
            bd=[[x['name'] for x in r] for r in e['board']]; pend=(bd,mult); c['spins']+=1
            sc=sum(x=='S' for r in bd for x in r)
        elif k=='updateGlobalMult': mult=e['globalMult']; pend=(pend[0],mult) if pend and fs and False else pend; c[f'x{mult}']+=1; (mult in F['ladder']) or err(i,f'multiplier {mult} is not on the ladder')
        elif k=='winInfo':
            c['wins']+=1; m={w['meta']['globalMult'] for w in e['wins']}; gm=m.pop() if len(m)==1 else err(i,'mixed multipliers')
            ex=expect(pend[0],gm); got={w['meta']['lineIndex']:round(w['win']) for w in e['wins']}
            if not capd and ex!=got: err(i,f'lines by the rules {ex} book {got}')
            if not capd and sum(got.values())!=round(e['totalWin']): err(i,'win total is not the sum of its lines')
            if not fs and gm!=1: err(i,f'base spin paid at x{gm}')
            if fs and gm!=mult: err(i,f'free spin paid at x{gm}, ladder shows x{mult}')
            for w in e['wins']:
                l=lines[w['meta']['lineIndex']]
                if [(p['reel'],p['row']) for p in w['positions']]!=[(r,l[r]) for r in range(w['kind'])]: err(i,f"line {w['meta']['lineIndex']} positions")
            total+=e['totalWin']; pend=None
        elif k=='freeSpinTrigger':
            fs=True; c['fg']+=1; tot=e['totalFs']; sc>=F['triggerCells'] or err(i,f'triggered on {sc} scatter cells')
            if tot not in {F['freeSpins']+F['spinsPerStep']*s for s in range(len(F['ladder']))}: err(i,f'{tot} free spins')
        elif k=='freeSpinRetrigger': c['retrig']+=1; n=e.get('totalFs',e.get('total')); (tot is None or n is None or (n-tot)%F['spinsPerStep']==0 and n>tot) or err(i,f'retrigger {tot}->{n}'); tot=n or tot
    if pend: settle()
    if capd: c['capped']+=1; b['payoutMultiplier']==CAP or err(i,'over the cap')
    elif round(total)!=b['payoutMultiplier']: err(i,f'sum of wins {total} payout {b["payoutMultiplier"]}')
    if not fs and sc>=F['triggerCells']: err(i,f'{sc} scatter cells, no free spins')
print(mode,'OK' if not bad else 'FAIL',dict(c),f'{time.time()-T0:.0f}s'); [print('   ',x[:420]) for x in bad]
sys.exit(bool(bad))
