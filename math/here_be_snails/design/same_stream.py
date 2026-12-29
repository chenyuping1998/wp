"""C++ prototype and Python rules on the SAME random numbers, round by round: every result has to be identical.

    python design/same_stream.py [rounds per paid mode, default 1,200,000]

core.h is compiled from a temporary copy with a few edits that change only which random number is used where, not any
probability: splitmix64 instead of xorshift64, seeded plainly; no unused draw for the first cell; new cells are drawn top to bottom;
no draw when only one reward is possible. The Python side gets the same generator and core.h's `put` for picking cells.
"""
import os
import random
import subprocess
import sys
import tempfile
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, ".."), os.path.join(HERE, "..", "..", "..")]
import game_calculations as rules  # noqa: E402
import game_config as g  # noqa: E402

PROTO = "/Users/stone/stake-engine/new-games/marginalia/math-proto"
MASK = (1 << 64) - 1
EDITS = [
    ("inline u64 n(){s^=s<<13;s^=s>>7;s^=s<<17;return s;}",
     "inline u64 n(){u64 z=(s+=0x9E3779B97F4A7C15ULL);z=(z^(z>>30))*0xBF58476D1CE4E5B9ULL;z=(z^(z>>27))*0x94D049BB133111EBULL;return z^(z>>31);}"),
    ("Rng(u64 x):s(x*0x9E3779B97F4A7C15ULL+0x1234567){if(!s)s=1;for(int i=0;i<8;i++)n();}", "Rng(u64 x):s(x){}"),
    ("double x=r.u();if(x<p.stick&&(c||y))", "double x=(c||y)?r.u():1;if(x<p.stick&&(c||y))"),
    ("for(;y>=0;y--)b.g[c*R+y]=pickw(r,p.wf,6);", "for(int z=0;z<=y;z++)b.g[c*R+z]=pickw(r,p.wf,6);"),
    ("if(w[0]+w[1]+w[2]+w[3]+w[4]<=0)w[3]=1;int e=pickw(r,w,5);", "int e=w[0]+w[1]+w[2]+w[3]+w[4]<=0?3:pickw(r,w,5);"),
]
CPP = r"""
#include "params.h"
int main(int c,char**a){string k=a[1];long lo=atol(a[2]),n=atol(a[3]);P b=baseP(),sp=seasonP();Reward sr[4];seasonR(sr);
 if(k=="salted"){memcpy(b.hp0,H3,16);b.pF=.86;}if(k=="wounded"){memcpy(b.hp0,H6,16);b.pF=.92;}
 for(long i=lo;i<lo+n;i++){Rng r((u64)i*0xD1342543DE82EF95ULL);
  if(k=="season"){int hp[6];memcpy(hp,sp.hpN,16);hp[4]=hp[5]=sp.boss;int m=1,left=10,used=0,x[4]={0},add=0,cr=0,tum=0;long w=0;
   while(left-->0&&used<30){used++;Sp o;spin(r,sp,hp,o,m,1,true,sr,1,0);w+=o.win;left+=o.add;add+=o.add;cr+=o.crit;tum+=o.tum;for(int s=0;s<4;s++)x[s]+=o.kills[s];}
   printf("%ld %d %d %d %d %d %d %d %d %d %d %d\n",w,tum,x[0],x[1],x[2],x[3],cr,used,add,m,hp[4],hp[5]);}
  else if(k=="gold"){P q=b;BP f=goldB(10,2);memcpy(q.wi,f.wi,sizeof q.wi);memcpy(q.wf,f.wf,sizeof q.wf);q.stick=f.stick;int m=2,hp[6]={0},tum=0,pages=0;long w=0;
   for(int j=0;j<10;j++){Sp o;int one=1;spin(r,q,hp,o,one,0,false,b.rw,1,0);w+=o.win*m;tum+=o.tum;if(o.win>0){pages++;m*=2;}}printf("%ld %d %d %d\n",w,tum,pages,m);}
  else{int hp[6];memcpy(hp,b.hp0,16);hp[4]=hp[5]=b.boss;Sp o;int m=1;spin(r,b,hp,o,m,0,true,b.rw,0,0);
   printf("%ld %ld %d %d %d %d %d %d %d %d %d %d %d %d %d\n",o.win,o.clu,o.tum,o.kills[0],o.kills[1],o.kills[2],o.kills[3],o.crit,o.feat,hp[0],hp[1],hp[2],hp[3],hp[4],hp[5]);}}}
"""


class Stream:
    """splitmix64 with core.h's u()."""

    def __init__(self, seed):
        self.s = seed & MASK

    def __call__(self):
        self.s = s = (self.s + 0x9E3779B97F4A7C15) & MASK
        z = ((s ^ s >> 30) * 0xBF58476D1CE4E5B9) & MASK
        z = ((z ^ z >> 27) * 0x94D049BB133111EB) & MASK
        return ((z ^ z >> 31) >> 11) * 1.1102230246251565e-16

    def sample(self, free, n):
        free, out, m = list(free), [], len(free)
        while n > 0 and m:
            j = int(self() * m)
            out.append(free[j])
            m -= 1
            free[j] = free[m]
            n -= 1
        return out


def play(mode, i):
    r = Stream(i * 0xD1342543DE82EF95)
    random.sample = r.sample
    if mode in g.SPIN:
        setup = g.SPIN[mode]
        hp = list(setup["hp"])
        o = rules.play_spin(g.BASE_TABLE, rules.deal_board(g.BASE_TABLE, r), hp, 1, rules.mute, rewards=g.BASE_REWARDS,
                            season_share=setup["season_share"], rnd=r)
        return (o.win, o.clusters, o.tumbles, *o.kills, o.strikes, {None: 0, "season": 1, "gold": 2}[o.feature], *hp)
    # play_season / play_gold draw from the module's generator: hand them ours
    seen, tally = [], [0]
    old_deal, old_spin = rules.deal_board, rules.play_spin
    rules.deal_board = lambda table: old_deal(table, r)
    rules.play_spin = lambda *a, **k: old_spin(*a, **{**k, "rnd": r})
    try:
        settle = lambda win, again: tally.__setitem__(0, tally[0] + win)  # noqa: E731
        if mode == "season":
            hp, mult, played = rules.play_season(g.NATURAL_FEATURE["season"], g.SEASON_TABLE, g.SEASON_REWARDS, g.MAX_SPINS,
                                                 rules.mute, lambda a, b: rules.HUGE, settle, lambda win: None, seen.append)
            kills = [sum(o.kills[s] for o in seen) for s in range(4)]
            return (tally[0], sum(o.tumbles for o in seen), *kills, sum(o.strikes for o in seen), played,
                    sum(o.added for o in seen), mult, hp[4], hp[5])
        pages, mult = rules.play_gold(g.NATURAL_FEATURE["gold"], g.GOLD_TABLE, rules.mute, lambda a, b: rules.HUGE, settle, seen.append)
        return tally[0], sum(o.tumbles for o in seen), pages, mult
    finally:
        rules.deal_board, rules.play_spin = old_deal, old_spin


def job(args):
    exe, mode, lo, n = args
    lines = subprocess.run([exe, mode, str(lo), str(n)], capture_output=True, text=True, check=True).stdout.splitlines()
    assert len(lines) == n
    bad, moved, long_ = [], 0, 0
    for i, line in enumerate(lines, lo):
        want = tuple(map(int, line.split()))
        got = tuple(map(int, play(mode, i)))
        if got != want:
            bad.append((i, want, got))
        moved += want[0] > 0
        long_ = max(long_, want[2] if mode in g.SPIN else want[1])
    return mode, n, bad, moved, long_


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 1_200_000
    g.check_params()
    with tempfile.TemporaryDirectory() as tmp:
        core = open(f"{PROTO}/core.h", encoding="utf-8").read()
        for old, new in EDITS:
            assert core.count(old) == 1, old
            core = core.replace(old, new)
        for name, text in (("core.h", core), ("params.h", open(f"{PROTO}/params.h", encoding="utf-8").read()), ("s.cpp", CPP)):
            open(f"{tmp}/{name}", "w", encoding="utf-8").write(text)
        subprocess.run(["clang++", "-O2", "-std=c++17", f"{tmp}/s.cpp", "-o", f"{tmp}/s"], check=True)
        total, wrong = {}, 0
        jobs = [(f"{tmp}/s", mode, 1 + size * k, size) for mode, size in
                [("base", n // 24), ("salted", n // 24), ("wounded", n // 24), ("season", n // 240), ("gold", n // 240)] for k in range(24)]
        with Pool(4) as pool:
            for mode, count, bad, moved, long_ in pool.imap_unordered(job, jobs):
                t = total.setdefault(mode, [0, 0, 0, 0])
                t[0] += count
                t[1] += len(bad)
                t[2] += moved
                t[3] = max(t[3], long_)
                wrong += len(bad)
                for b in bad[:1]:
                    print("  different:", mode, b)
    for mode, (count, bad, moved, long_) in total.items():
        print(f"{mode:<8} {count:>10,} rounds on the same random numbers, {bad} different ({moved:,} paid, longest {long_} tumbles)")
    print("RESULT:", "FAIL" if wrong else "PASS")
    sys.exit(bool(wrong))


if __name__ == "__main__":
    main()
