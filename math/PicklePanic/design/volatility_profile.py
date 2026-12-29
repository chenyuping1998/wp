"""12-09 Stone (照相撲猴 A 版): copy of SumoMonkey/volatility_profile.py, run AFTER design/fg_cycle.py.
Approved Sumo Monkey A profile: deterministic post-optimizer selection spread.

Preserve RTP, zero-payout probability, feature/collection/meter-level group mass,
group RTP, and all max-win weights. Run after optimization, never compound an
already transformed table. No book events or payout amounts are modified.
"""
from pathlib import Path
from io import TextIOWrapper
import argparse,csv,hashlib,json,os,shutil,tempfile
import numpy as np
from scipy.optimize import linprog
import zstandard

PROFILE_ID='A-20261209'
GAINS={'base':1.2,'bonus':1.3,'superbonus':1.3}
COSTS={'base':1,'bonus':100,'superbonus':150}
APP=Path(__file__).resolve().parent.parent  # design/ -> game folder
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def metrics(a,w,cost):
    x=a[:,2].astype(float)/100/cost;p=w/w.sum();mu=float(p@x)
    quant={}
    order=np.argsort(x);cum=np.cumsum(p[order])
    for f in [.1,.25,.5,.75,.9,.95,.99,.999]:quant[str(f)]=float(x[order[min(len(order)-1,np.searchsorted(cum,f))]])
    fg=a[:,3]>0;has_fg=bool(fg.any());levels={str(i):float(p[fg&(a[:,6]==i)].sum()/p[fg].sum()) for i in range(4)} if has_fg else {}
    return {'cost':cost,'rtp':mu,'sd_cost_units':float(np.sqrt(p@((x-mu)**2))),
       'quantiles_cost_units':quant,'probability':{str(k):float(p[x>=k].sum()) for k in [1,2,5,10,20,100]},
       'zero':float(p[x==0].sum()),'any_pay':float(p[x>0].sum()),'cap_probability':float(p[a[:,2]==1000000].sum()),
       'fg_trigger':float(p[fg].sum()),'fg_rtp_contribution':float(p[fg]@x[fg]),
       'collect':float(p[a[:,5]>0].sum()),'base_collect':float(p[a[:,4]>0].sum()),
       'fg_mean_spins':float(p[fg]@a[fg,7]/p[fg].sum()) if has_fg else None,
       'feature_level_distribution':levels,
       'etl40_rtp_share':float(p[x>=40]@x[x>=40]/mu),'natural_max_base_bet':float(a[a[:,2]<1000000,2].max()/100)}


def spread(a,mode,cost):
    x=a[:,2].astype(float)/100/cost;w=a[:,1].astype(float);p=w/w.sum();direction=np.zeros(len(a));pools=[];directions=[]
    GAIN=GAINS[mode]
    # Preserve zero payout and the joint distribution of feature trigger,
    # collection and maximum meter level. Spread outcomes only inside each group.
    groups=np.unique(a[:,[3,4,5,6]],axis=0)
    for key in groups:
        group=(a[:,[3,4,5,6]]==key).all(axis=1)&(x>0)&(a[:,2]<1000000)
        if group.sum()<3:continue
        ids=np.flatnonzero(group);ordered=ids[np.argsort(x[ids])];cum=np.cumsum(p[ordered])
        low_cut=float(x[ordered[np.searchsorted(cum,cum[-1]*.25)]])
        low=group&(x<=low_cut)
        high=group&(x>=max(float(x[group].max())*.8,low_cut+1e-8))
        mid=group&~low&~high
        if not all(p[k].sum()>0 for k in [low,mid,high]):continue
        L=float(p[low]@x[low]/p[low].sum());M=float(p[mid]@x[mid]/p[mid].sum());H=float(p[high]@x[high]/p[high].sum());mass=float(p[mid].sum())
        assert L<M<H,(mode,key.tolist(),L,M,H)
        upper=mass*(M-L)/(H-L);lower=mass-upper
        d=np.zeros(len(a));d[mid]=-p[mid];d[low]=p[low]/p[low].sum()*lower;d[high]=p[high]/p[high].sum()*upper
        assert abs(d.sum())<1e-12 and abs(d@x)<1e-10
        direction+=d;directions.append(d);pools.append({'joint_feature_group':key.tolist(),'low_mean':L,'middle_mean':M,'high_mean':H,'middle_mass':mass})
    before=metrics(a,w,cost);var=before['sd_cost_units']**2
    change=float(direction@(x*x));fraction=var*(GAIN*GAIN-1)/change
    assert 0<fraction<.95, (mode,'Target exceeds available existing-book spread',fraction)
    if mode=='base':
        D=np.array(directions);variance_change=D@(x*x);etl_change=D@(x*(x>=40))
        baseline_etl=float(p@(x*(x>=40)))
        result=linprog([r['middle_mass'] for r in pools],
            A_ub=[etl_change],b_ub=[.78*before['rtp']-baseline_etl],
            A_eq=[variance_change],b_eq=[var*(GAIN*GAIN-1)],
            bounds=[(0,.95)]*len(pools),method='highs')
        assert result.success,result.message
        candidate=p+result.x@D
        for r,f in zip(pools,result.x):r['fraction_moved']=float(f)
        fraction=float(np.average(result.x,weights=[r['middle_mass'] for r in pools]))
    else:candidate=p+fraction*direction
    assert candidate.min()>0
    total=int(a[:,1].sum());raw=candidate*total
    rounded=np.floor(raw).astype(np.int64);remainder=total-int(rounded.sum())
    assert 0<=remainder<=len(rounded)
    if remainder:rounded[np.argsort(raw-rounded)[-remainder:]]+=1
    cap=a[:,2]==1000000;rounded[cap]=a[cap,1]
    # Put any at-most-one-unit cap-rounding difference on a zero/low book.
    remainder=total-int(rounded.sum());rounded[np.argmin(a[:,2])]+=remainder
    assert rounded.min()>0 and int(rounded.sum())==total
    after=metrics(a,rounded.astype(float),cost)
    assert abs(after['rtp']-before['rtp'])<1e-9
    assert abs(after['fg_trigger']-before['fg_trigger'])<1e-9
    assert abs(after['fg_rtp_contribution']-before['fg_rtp_contribution'])<1e-9
    assert np.array_equal(rounded[cap],a[cap,1])
    assert abs(after['any_pay']-before['any_pay'])<1e-9
    assert abs(after['collect']-before['collect'])<1e-9
    for k in before['feature_level_distribution']:assert abs(after['feature_level_distribution'][k]-before['feature_level_distribution'][k])<1e-9
    assert abs(after['sd_cost_units']/before['sd_cost_units']-GAIN)<1e-7
    if mode=='base':
        assert after['etl40_rtp_share']<=.78000001
    return rounded,{'before':before,'after':after,'fraction_of_middle_moved':fraction,'pools':pools}


def tagged_rows(root,mode,tags_dir=None):
    table=root/f'lookUpTable_{mode}_0.csv';book=root/f'books_{mode}.jsonl.zst'
    raw=np.loadtxt(table,delimiter=',',dtype=np.int64)
    if tags_dir:
        manifest=json.loads((tags_dir/'source-manifest.json').read_text())[mode]['hashes']
        assert sha(table)==manifest[table.name] and sha(book)==manifest[book.name],'Cached audit is stale'
        a=np.loadtxt(tags_dir/f'book-tags-{mode}.csv',delimiter=',',skiprows=1,dtype=np.int64)
        assert np.array_equal(a[:,:3],raw),'Cached IDs/payouts/weights differ'
        return a
    a=np.zeros((len(raw),9),dtype=np.int64);a[:,:3]=raw
    positions={int(v):i for i,v in enumerate(raw[:,0])};seen=set()
    with book.open('rb') as handle,zstandard.ZstdDecompressor().stream_reader(handle) as reader:
        for line in TextIOWrapper(reader):
            d=json.loads(line);ident=d['id'];assert ident not in seen;seen.add(ident)
            i=positions[ident];assert d['payoutMultiplier']==a[i,2]
            fg=base_collect=any_collect=spins=collects=0;level=1 if mode=='superbonus' else 0;game='basegame'
            for e in d['events']:
                kind=e['type']
                if kind=='reveal':game=e.get('gameType',game);spins+=int(game=='freegame')
                elif kind=='freeSpinTrigger':fg=1
                elif kind=='collect':
                    any_collect=1
                    if game=='basegame':base_collect=1
                    else:collects+=1
                elif kind=='banditMeter':level=max(level,e.get('level',0))
            a[i,3:]=[fg,base_collect,any_collect,level,spins,collects]
    assert len(seen)==len(a)
    return a


def apply_profile(root=None,tags_dir=None,approved=None):
    root=Path(root or APP/'library/publish_files').resolve();library=root.parent
    state_path=library/'volatility_profile_applied.json'
    inputs={m:sha(root/f'lookUpTable_{m}_0.csv') for m in COSTS}
    books={m:sha(root/f'books_{m}.jsonl.zst') for m in COSTS}
    policy=sha(__file__)
    if state_path.exists():
        previous=json.loads(state_path.read_text())
        matching=[inputs[m]==previous['output_sha256'][m] for m in COSTS]
        if all(matching):
            assert previous['book_sha256']==books,'Books changed under already-profiled weights'
            assert previous['profile']==PROFILE_ID and previous['policy_sha256']==policy,'Restore archived optimizer baselines before changing profile'
            print('Volatility A already applied; exact outputs unchanged, no compounding.',flush=True)
            return previous
        assert not any(matching),'Mixed optimizer/profiled tables; restore archived baselines or optimize all modes'
    prepared={};report={'profile':PROFILE_ID,'policy_sha256':policy,'input_sha256':inputs,'book_sha256':books,'modes':{}}
    for mode,cost in COSTS.items():
        a=tagged_rows(root,mode,tags_dir);weights,info=spread(a,mode,cost)
        if approved:
            chosen=np.loadtxt(approved/f'lookUpTable_{mode}_0.csv',delimiter=',',dtype=np.int64)
            assert np.array_equal(chosen[:,0],a[:,0]) and np.array_equal(chosen[:,2],a[:,2])
            assert np.array_equal(chosen[:,1],weights),mode+' differs from approved A'
        prepared[mode]=(a,weights);report['modes'][mode]=info
    key=hashlib.sha256(json.dumps(inputs,sort_keys=True).encode()).hexdigest()[:12]
    archive=library/'volatility_baselines'/(PROFILE_ID+'-'+key);archive.mkdir(parents=True,exist_ok=True)
    for mode in COSTS:shutil.copy2(root/f'lookUpTable_{mode}_0.csv',archive/f'lookUpTable_{mode}_0.csv')
    (archive/'book_sha256.json').write_text(json.dumps(books,indent=2)+'\n')
    report['baseline_archive']=str(archive)
    pending=Path(tempfile.mkdtemp(prefix='.volatility-',dir=root))
    try:
        for mode,(a,w) in prepared.items():
            with (pending/f'lookUpTable_{mode}_0.csv').open('w',newline='') as f:
                csv.writer(f,lineterminator='\n').writerows((int(i),int(v),int(p)) for i,v,p in zip(a[:,0],w,a[:,2]))
        report['output_sha256']={m:sha(pending/f'lookUpTable_{m}_0.csv') for m in COSTS}
        # Every mode and invariant is checked before replacing any official LUT.
        for mode in COSTS:os.replace(pending/f'lookUpTable_{mode}_0.csv',root/f'lookUpTable_{mode}_0.csv')
        temporary=state_path.with_suffix('.tmp');temporary.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');os.replace(temporary,state_path)
    finally:shutil.rmtree(pending)
    for m,d in report['modes'].items():print(m,'SD',d['before']['sd_cost_units'],'->',d['after']['sd_cost_units'],'RTP',d['after']['rtp'],flush=True)
    return report

def dry(root=None):
    root=Path(root or APP/'library/publish_files').resolve();out={}
    for mode,cost in COSTS.items():
        a=tagged_rows(root,mode);w,info=spread(a,mode,cost);out[mode]=info
        b,f=info['before'],info['after']
        print(mode,'SD %.3f -> %.3f'%(b['sd_cost_units'],f['sd_cost_units']),'RTP %.5f'%f['rtp'],'P(>=10x) %.5f -> %.5f'%(b['probability']['10'],f['probability']['10']),
              'P(>=100x) %.6f -> %.6f'%(b['probability']['100'],f['probability']['100']),'median %.2f -> %.2f'%(b['quantiles_cost_units']['0.5'],f['quantiles_cost_units']['0.5']),
              'P(>=1x) %.4f -> %.4f'%(b['probability']['1'],f['probability']['1']),flush=True)
    return out

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path);parser.add_argument('--tags-dir',type=Path);parser.add_argument('--approved',type=Path);parser.add_argument('--dry',action='store_true')
    args=parser.parse_args()
    if args.dry: dry(args.root)
    else: apply_profile(args.root,args.tags_dir,args.approved)
