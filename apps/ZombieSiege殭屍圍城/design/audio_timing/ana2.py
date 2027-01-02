# what is HEARD against the music and the picture
import sys; from ana import *
import re
ATT={k:float(v) for k,v in re.findall(r"	(\w+): (\d+),",open('E:/stake/wp/apps/ZombieSiege殭屍圍城/src/game/sfxAttack.ts',encoding='utf-8').read())}
def run(n,lim):
    d=json.load(open(f'sb/rec/{n}.json')); sy=np.array(d['sync']); sy=sy[sy[:,2]>0]
    heard=np.median(sy[:,2]-sy[:,3]*1000); raw=np.median(sy[:,0]-sy[:,1]*1000); print('==',n,'lag %.1f ms'%(heard-raw))
    rows=[]; cues=list(d['cues']); miss={}
    for s in d['starts']:
        if s['l'] or s['n']=='?' or s['n'].startswith('voice'): continue
        nm=s['n'].split('.')[0]; h=s['w']*1000+heard+ATT.get(nm,0)/s['r']
        c=min((c for c in cues if c['name']==nm),key=lambda c:abs(c['at']-h),default=None)
        if not c or abs(c['at']-h)>900: continue
        cues.remove(c)
        rows.append((nm,c,h,h-c['at']))
    late=[r for r in rows if abs(r[3])>6]
    print('cues',len(rows),'within 6 ms of their moment',len(rows)-len(late))
    print(' never started:',[(c['name'],round(c['at'])) for c in cues][:12])
    print(' late:',', '.join(f"{r[0]} {r[3]:+.0f}" for r in late)[:900])
    off=[]
    for nm,c,h,e in rows:
        if c['beat'] is None: continue
        b=c['beat']+e*c['bpm']/60000; g=min((abs(b*k-round(b*k))/k for k in (4,8)))*60000/c['bpm']; off.append((g,nm,b))
    print(' off the 1/32 grid by >8 ms:',', '.join(f'{n} {b:.2f}({g:.0f})' for g,n,b in off if g>8)[:900])
    st=[r for r in rows if re.match(r'reel_[1-5h]',r[0])]; prev=None; ar=[]
    for t,j in d['reels']:
        m=[q['motion'] for q in json.loads(j)]
        if prev:
            for i in range(5):
                if m[i]=='bouncing' and prev[i]!='bouncing': ar.append((i+1,t))
        prev=m
    print(' picture -> heard:',' '.join(f"{r[0][5:]}:{r[2]-t:+.0f}" for (i,t),r in zip(ar,st)))
    if lim: 
        for nm,c,h,e in rows[:lim]: print('   %-20s beat %s err %+.0f vol %.2f'%(nm,None if c['beat'] is None else round(c['beat'],3),e,c['volume']))
for a in sys.argv[1:]: n,_,l=a.partition(':'); run(n,int(l or 0))
