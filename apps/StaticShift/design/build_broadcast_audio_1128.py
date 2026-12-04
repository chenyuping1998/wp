"""Original, deterministic broadcast mix. 32 kHz PCM; no external samples.

Warm electric piano / plucked bass beds, tape keys, relay contacts and station
stings. Music and effects have separate loudness budgets rather than every cue
being peak-normalised to the same apparent volume.
"""
from pathlib import Path
import json
import wave
import numpy as np
from scipy.signal import butter, sosfilt

SR = 32000
OUT = Path(__file__).resolve().parents[1] / 'static/assets/audio/radio/overhaul1128'
OUT.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(28112026)
report = {}

def clock(d): return np.arange(round(d * SR)) / SR
def hz(m): return 440 * 2 ** ((m - 69) / 12)
def filtered(x, cutoff, kind='lowpass'):
    return sosfilt(butter(2, cutoff, btype=kind, fs=SR, output='sos'), x)
def noise(d): return filtered(rng.normal(size=round(d * SR)), 4600)
def add(dst, src, at, gain=1, wrap=False):
    start = round(at * SR)
    if wrap:
        np.add.at(dst, (np.arange(len(src)) + start) % len(dst), src * gain)
    elif start < len(dst):
        n = min(len(src), len(dst) - start)
        dst[start:start+n] += src[:n] * gain
def piano(m, d=.6):
    t = clock(d); f = hz(m)
    body = np.sin(2*np.pi*f*t + 1.1*np.sin(2*np.pi*2*f*t)*np.exp(-12*t))
    return body * (1-np.exp(-t*350)) * np.exp(-t*4.6) * np.minimum(1,(d-t)/.08)
def bass(m, d=.3):
    t = clock(d); f = hz(m)
    return (np.sin(2*np.pi*f*t)+.22*np.sin(2*np.pi*f*2*t))*np.minimum(1,t/.006)*np.exp(-7*t)*np.minimum(1,(d-t)/.035)
def kick():
    t=clock(.23); phase=2*np.pi*(48*t+42*.025*(1-np.exp(-t/.025)))
    return np.sin(phase)*np.exp(-23*t)*np.minimum(1,t/.002)
def snare():
    t=clock(.16)
    return (filtered(noise(.16),700,'highpass')*.55+np.sin(2*np.pi*176*t)*.18)*np.exp(-30*t)*np.minimum(1,t/.002)
def hat(d=.055):
    t=clock(d)
    return filtered(noise(d),2400,'highpass')*np.exp(-70*t)*np.minimum(1,t/.0015)*.36
def contact(d=.12, f=190):
    t=clock(d)
    return (np.sin(2*np.pi*f*t)*.45+noise(d)*.24)*np.exp(-45*t)*np.minimum(1,t/.0015)*np.minimum(1,(d-t)/.015)
def write(name, x, db=-18, loop=False):
    x=np.asarray(x,dtype=float)
    x-=x.mean(axis=0)
    x=np.tanh(x*1.08)
    rms=np.sqrt(np.mean(x*x)); x*=min(10**(db/20)/max(rms,1e-8),.84/max(np.max(np.abs(x)),1e-8))
    if not loop:
        n=min(round(.012*SR),len(x)//2)
        x[:n]*=np.linspace(0,1,n);x[-n:]*=np.linspace(1,0,n)
    with wave.open(str(OUT/(name+'.wav')),'wb') as w:
        w.setparams((1,2,SR,0,'NONE','not compressed'));w.writeframes((x*32767).astype('<i2').tobytes())
    spectrum=np.abs(np.fft.rfft(x))**2; f=np.fft.rfftfreq(len(x),1/SR)
    report[name]={'seconds':round(len(x)/SR,3),'peak':round(float(abs(x).max()),4),'rms_db':round(float(20*np.log10(np.sqrt(np.mean(x*x))+1e-12)),2),'above_6khz_percent':round(float(spectrum[f>6000].sum()/max(spectrum.sum(),1e-8)*100),3)}

def bed(name, bpm, lively=False):
    beat=60/bpm; x=np.zeros(round(beat*32*SR))
    chords=[[50,57,60,64],[46,53,57,60],[48,55,58,62],[45,52,55,59]]
    for bar in range(8):
        chord=chords[bar%4]; at=bar*4*beat
        for pos in ([0,.75,1.5,2.75] if lively else [0,1.5,2.75]):
            for j,m in enumerate(chord):add(x,piano(m,beat*1.5),at+pos*beat+j*.007,.13,True)
        for k,off in enumerate([0,1,1.75,2.5,3.25]):add(x,bass(chord[0]-12+(12 if k==3 else 0),beat*.7),at+off*beat,.52,True)
        for off in [0,2,2.75] if lively else [0,2]:add(x,kick(),at+off*beat,.5,True)
        for off in [1,3]:add(x,snare(),at+off*beat,.3,True)
        for i in range(8):add(x,hat(),at+(i*.5+(.045 if i%2 else 0))*beat,.22 if i%2 else .14,True)
        if lively and bar%2==1:
            for j,m in enumerate([69,72,74]):add(x,piano(m,.35),at+(2.5+j*.5)*beat,.13,True)
    # A circular slap delay retains the last bar's tails at the loop boundary.
    x+=np.roll(filtered(x,3800),round(beat*.75*SR))*.13
    write(name,x,-22,True)

def sting(name, notes, db=-19, beat=.15):
    x=np.zeros(round((len(notes)*beat+.6)*SR))
    add(x,contact(.14,140),0,.32)
    for i,m in enumerate(notes):
        add(x,piano(m,.65),i*beat,.52)
        if i==len(notes)-1:
            add(x,piano(m-12,.7),i*beat,.35)
            add(x,piano(m-5,.65),i*beat+.012,.24)
    x+=np.roll(x,round(.11*SR))*.10
    write(name,x,db)

bed('bgm_main',96)
bed('bgm_freespin',112,True)
for name,notes,db in [('win_small',[62,69],-22),('win_mid',[62,65,69],-21),('win_big',[50,57,62,65],-19),('win_super',[50,57,62,65,69],-18.5),('win_mega',[50,57,62,65,69,74],-18),('win_epic',[50,57,62,65,69,74,77],-17.5),('win_max',[50,57,62,65,69,74,77,81],-17),('win_cap',[69,65,62],-22),('fs_intro',[62,65,69,74],-19),('cash_register',[69,74],-21)]:
    sting(name,notes,db,.17 if 'win_' in name else .13)
for i,m in enumerate([62,65,69,74,77],1):sting('scatter_'+str(i),[m-12,m],-22+i*.4,.08)
for name,d,f,db in [('btn',.055,310,-28),('reel_stop',.15,160,-24),('bandit_land',.24,108,-21),('collect_stamp',.25,130,-20),('bigwin_slam',.32,70,-18),('sack_land',.12,225,-27),('dial_tick',.065,380,-29),('shutter_slam',.25,102,-21)]:
    t=clock(d);x=contact(d,f)
    if d>.2:x+=np.sin(2*np.pi*(f*.55*t+1.7*(1-np.exp(-12*t))))*np.exp(-18*t)*.4
    write(name,x,db)
for name,notes,db in [('coin_in',[69],-26),('tumbler_up',[62,69,74],-20),('alarm_bell',[62,69,74],-21),('alarm_trip',[57,62,69,74],-20),('safe_open',[50,57,62],-24),('collect_grab',[50,57],-26),('sack_throw',[57,62],-25)]:sting(name,notes,db,.095)
for name,d,db in [('spin',.25,-26),('shutter_down',.5,-26)]:
    t=clock(d);x=filtered(noise(d),1200)*np.sin(np.pi*t/d)**2*.4
    add(x,contact(.07,260),0,.7);write(name,x,db)
t=clock(2.4)
write('reel_tension',filtered(noise(2.4),1300)*( .18+.09*np.sin(2*np.pi*4*t)),-29,True)
x=np.zeros(round(1.2*SR))
for i in range(10):add(x,contact(.035,420+i*16),i*.09,.15)
write('bill_counter',x,-31)
(OUT/'manifest.json').write_text(json.dumps(report,indent=2))
print(f'{len(report)} original broadcast clips -> {OUT}')
