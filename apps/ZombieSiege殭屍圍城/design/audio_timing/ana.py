import json,sys,numpy as np,subprocess,glob,os,imageio_ffmpeg
from scipy.signal import fftconvolve,resample_poly,butter,sosfiltfilt
F=imageio_ffmpeg.get_ffmpeg_exe(); AUD='E:/stake/wp/apps/ZombieSiege殭屍圍城/static/assets/audio/zombie_siege/'
def load(f,r): return np.frombuffer(subprocess.check_output([F,'-v','error','-i',f,'-f','f32le','-ar',str(r),'-ac','1','-']),'<f4').astype(float)
def onset(x,r):
    e=np.abs(x); w=max(1,int(.0015*r)); e=np.sqrt(np.convolve(x*x,np.ones(w)/w,'same')); p=e[:int(.6*r)].max(); return np.argmax(e>.5*p)/r
def analyse(name,show=True):
    d=json.load(open(f'sb/rec/{name}.json')); R=d['rate']; pcm=np.fromfile(f'sb/rec/{name}.pcm','<i2').reshape(-1,2)/32767
    sy=np.array(d['sync']); off=sy[:,0]/1000-sy[:,1]; 
    # perf = ctx + off ; min is the tightest pairing
    m=np.median(off); print(name,'rate',R,'lat',d['lat'],'perf-ctx ms: med %.1f spread %.1f'%(m*1000,(np.percentile(off,95)-np.percentile(off,5))*1000))
    L=pcm[:,0]; t0=d['first']/R
    bgm=load(AUD+'bgm_base.m4a',R); n=len(bgm); sos=butter(2,[300,6000],btype='band',fs=R,output='sos'); bf=sosfiltfilt(sos,np.concatenate([bgm,bgm[:3*R]]))
    print('bgm seconds %.4f loop should be %.4f, onset in file %.4f'%(n/R,32*4*60/118,0))
    starts=[]
    for s in np.arange(2,len(L)/R-3,4):
        seg=sosfiltfilt(sos,L[int(s*R):int((s+2)*R)])
        if np.sqrt((seg**2).mean())<.003: continue
        c=fftconvolve(bf,seg[::-1],'valid'); k=np.argmax(c); q=c[k]/np.sqrt((seg**2).sum()*(bf[k:k+len(seg)]**2).sum()+1e-9)
        starts.append((t0+s,(t0+s-k/R),q))
    for a in starts: print('  ctx %.1f music start ctx %.4f  fit %.2f'%a)
    return d,pcm,R,m,starts
if __name__=='__main__':
    for n in sys.argv[1:]:
        d,pcm,R,m,st=analyse(n)
        ms=np.median([s[1] for s in st if s[2]>.5]); b=60/118
        cl=[c['at']/1000-c['beat']*60/c['bpm'] for c in d['cues'] if c['beat'] is not None and abs(c['bpm']-118)<.1]
        print('clock says start (perf) med %.4f min %.4f max %.4f ; real start perf %.4f -> clock - real = %.1f ms'%(np.median(cl),min(cl),max(cl),ms+m,(np.median(cl)-ms-m)*1000))
        buf={}
        for s in d['starts']:
            f=s['n']; p=[x for x in glob.glob(AUD+'**/*',recursive=True) if os.path.basename(x)==f]
            if f not in buf and p: buf[f]=onset(load(p[0],R),R)
        rows=[(s['n'],(s['w']-ms)/b,(s['w']+buf.get(s['n'],0)/s['r']-ms)/b,buf.get(s['n'],0)*1000) for s in d['starts'] if not s['l']]
        for r in rows[:int(os.environ.get('N','60'))]:
            g=round(r[2]*4)/4; print('   %-24s start beat %8.3f  heard %8.3f  from 1/16 grid %+6.1f ms  (file onset %.1f ms)'%(*r[:3],(r[2]-g)*b*1000,r[3]))
