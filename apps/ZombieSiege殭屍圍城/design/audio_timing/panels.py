# panels.py <prefix> <w> <h> <coords json>  -> steps opening each panel
import json,sys
W,H=1600,900
CARD="[...document.querySelectorAll('button')].filter(x=>/sheriff/i.test(x.innerText+(x.getAttribute('aria-label')||'')))"
def pre(w,h,lang='en',dev='desktop',extra='',word='CONTINUE'):
    return [{"size":[w,h]},{"go":f"http://localhost:8171/?sessionID=x&rgs_url=mock.local&lang={lang}&currency=USD&device={dev}&hmdebug=1{extra}"},
      {"until":f"/{word}/i.test(document.body.innerText)","max":30000},{"wait":500},{"click":[w*.3,h*.5]},
      {"until":f"{CARD}.length>0","max":6000},{"wait":600},{"js":f"{CARD}[0]?.click();{CARD}.length"},{"wait":1500}]
WIDE=dict(EDGE=44,FLOOR=40,TILE_W=236,TILE_H=196,TILE_UP=96,S=62,GAP=14)
COMPACT=dict(EDGE=30,FLOOR=34,TILE_W=300,TILE_H=262,TILE_UP=140,S=122,GAP=18)
TALL=dict(EDGE=34,FLOOR=50,TILE_W=266,TILE_H=226,TILE_UP=122,S=96,GAP=18)
def spots(w,h):
    p=h>w; k=min(w/1080,h/1920) if p else min(w/1920,h/1080)
    if p: G=TALL
    else:
        m=max(0,min(1,(.6-k)/.22)); G={a:WIDE[a]+(COMPACT[a]-WIDE[a])*m for a in WIDE}
    L,R,F=G['EDGE']*k,w-G['EDGE']*k,h-G['FLOOR']*k
    ty=-G['TILE_UP']-G['TILE_H']; my=ty-G['GAP']-G['S']; ay=ty+(G['TILE_H']-G['S']*2-G['GAP'])/2; sx=-G['S']-G['GAP']-G['TILE_W']
    f=lambda x:round(x)
    return dict(menu=[f(L+G['S']*k/2),f(F+(my+G['S']/2)*k)],auto=[f(R-G['S']*k/2),f(F+(ay+G['S']/2)*k)],bet=[f(R+(sx+G['S']-G['S'])*k/2),f(F-26*k)],spin=[f(R+(sx+G['TILE_W']/2)*k),f(F+(ty+G['TILE_H']/2)*k)])
def row(i): return {"js":f"document.querySelectorAll('.gs-row')[{i}]?.click();document.querySelectorAll('.gs-row').length"}
E=[{"key":"Escape"},{"wait":250}]
def small(w,h,n,**o):
    s=spots(w,h); return pre(w,h,**o)+[{"click":s['auto']},{"wait":450},{"shot":n+'1'}]+E+[{"click":s['bet']},{"wait":450},{"shot":n+'2'}]+E+[{"click":s['menu']},{"wait":450},{"shot":n+'3'}]
def pages(w,h,n,**o):
    s=spots(w,h); a=pre(w,h,**o)
    for i in range(3): a+=[{"click":s['menu']},{"wait":450},row(i),{"wait":500},{"shot":n+str(i+1)}]+E
    return a
