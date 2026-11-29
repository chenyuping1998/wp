"""Original procedural score and nonverbal Count/cloth/bell cues; no sampled voices."""
from pathlib import Path
import json, math, hashlib
import numpy as np
import soundfile as sf
print('Importing loudness tools',flush=True)
import pyloudnorm as pyln
print('Audio imports ready',flush=True)
ROOT=Path(__file__).resolve().parent; APP=ROOT.parent; OUT=APP/'static/assets/audio/fang'; OUT.mkdir(parents=True,exist_ok=True)
SOURCE=ROOT/'source/fang_delivery/audio'; SOURCE.mkdir(parents=True,exist_ok=True)
SR=44100; rng=np.random.default_rng(121109); manifest=[]
def hz(n): return 440*2**((n-69)/12)
def env(t,d,a=.012): return np.minimum(1,t/a)*np.minimum(1,np.maximum(0,(d-t)/.075))
def bell(n,d):
 t=np.arange(round(d*SR))/SR; f=hz(n)
 return sum(np.sin(2*np.pi*f*k*t)*np.exp(-t*(1.8+j*.6))*(.6**j) for j,k in enumerate([1,2.01,3.93,6.02]))*env(t,d)
def pluck(n,d):
 t=np.arange(round(d*SR))/SR;f=hz(n)
 return sum(np.sin(2*np.pi*f*k*t)*np.exp(-t*(4+k*.75))/k**1.5 for k in range(1,8))*env(t,d,.004)
def voice(f0,d,formants=(550,1100,2500),end=None):
 t=np.arange(round(d*SR))/SR; end=end or f0*.82
 f=f0+(end-f0)*t/d; phase=2*np.pi*np.cumsum(f)/SR; y=np.zeros_like(t)
 for k in range(1,55):
  freq=f0*k; resonance=sum(np.exp(-((freq-v)/bw)**2)*g for v,bw,g in zip(formants,[130,220,400],[1,.7,.25]))
  y+=np.sin(k*phase)*(resonance+.025)/k**1.1
 return y*env(t,d,.03)*(1-.35*t/d)
def put(dst,mono,at,gain=1,pan=0):
 start=round(at*SR);end=min(len(dst),start+len(mono));mono=mono[:end-start]*gain
 if end>start: dst[start:end,0]+=mono*math.sqrt((1-pan)/2);dst[start:end,1]+=mono*math.sqrt((1+pan)/2)
def save(name,a,loop=False,bgm=False):
 print('Mastering '+name,flush=True)
 a=np.asarray(a,dtype=np.float64);a-=a.mean(axis=0)
 if a.ndim==1:a=np.stack([a,a],axis=1)
 fade=min(round(.09*SR),len(a)//4)
 a[:fade]*=np.linspace(0,1,fade)[:,None];a[-fade:]*=np.linspace(1,0,fade)[:,None]
 if bgm:
  loud=pyln.Meter(SR).integrated_loudness(a);a=pyln.normalize.loudness(a,loud,-20)
 else:a*=.52/max(np.abs(a).max(),1e-9)
 peak=np.abs(a).max()
 if peak>.72:a*=.72/peak
 if not loop:a=np.pad(a,((0,round(.08*SR)),(0,0)))
 filename=name+'.ogg';p=OUT/filename
 with sf.SoundFile(p,'w',samplerate=SR,channels=2,format='OGG',subtype='VORBIS') as stream:
  for offset in range(0,len(a),4096):stream.write(a[offset:offset+4096])
 manifest.append(dict(file=filename,loop=loop,bgm=bgm,provenance='Original procedural synthesis; no external recordings',source_file='design/build_fang_audio.py',sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
def score(name,bpm,bright=False,vault=False):
 print('Building '+name,flush=True)
 beat=60/bpm;bars=16;d=bars*3*beat;a=np.zeros((round(d*SR),2))
 chords=[[50,57,62,65],[46,53,58,62],[43,50,55,58],[45,52,57,61]]
 melody=[74,77,81,80,77,76,74,73,74,77,79,81,77,76,73,74]
 for bar in range(bars):
  chord=chords[(bar//2)%4];at=bar*3*beat
  put(a,pluck(chord[0]-12,beat*2.5),at,.22,-.05)
  for b in [1,2]:
   for j,n in enumerate(chord[1:]):put(a,pluck(n+(12 if bright else 0),beat*.82),at+b*beat,.09,(-.35+j*.35))
  n=melody[bar]+(-12 if vault else 0)
  put(a,bell(n,beat*2.65),at,.055 if vault else .12,.35*math.sin(bar))
  if bright:put(a,pluck(n+7,beat*.7),at+1.5*beat,.07,-.3)
  # Quiet, bowed harmonic support with a rounded attack and release.
  tt=np.arange(round(3*beat*SR))/SR
  pad=sum(np.sin(2*np.pi*hz(n)*tt+.04*np.sin(tt*4))/5 for n in chord)*np.sin(np.pi*tt/(3*beat))**2
  put(a,pad,at,.07 if vault else .09,.1)
 save(name,a,True,True)
score('bgm_main',116);score('bgm_freespin',142,True);score('bgm_hold',98,vault=True)
for name,freqs,form in [('count_wave',[135,178],(350,850,2400)),('count_laugh',[172,158,146,118],(680,1200,2600)),('count_cheer',[135,180,215],(400,900,2300)),('count_scared',[190,105],(350,800,2400))]:
 a=np.zeros((round((len(freqs)*.23+.2)*SR),2))
 for i,f in enumerate(freqs):put(a,voice(f,.22,form),i*.23,.9,(-.08 if i%2 else .08))
 save(name,a)
for name,notes in {
 'moon_intro':[62,69,74],'moon_level1':[65,69,74],'moon_level2':[67,74,79],'moon_level3':[69,76,81],
 'fg_trigger':[62,65,69,74],'fg_intro':[74,77,81,86],
 'sun_show':[50,62,69,74],'sun_start':[62,69,74,81],'sun_levelup':[74,77,81,86],
 'sun_win_1':[62,65,69],'sun_win_2':[65,69,74],'sun_win_3':[67,74,79],'sun_win_4':[74,77,81,86],
 'win_big':[62,65,69],'win_super':[65,69,74],'win_mega':[67,74,79],'win_epic':[69,74,81],'win_max':[74,77,81,86],
}.items():
 a=np.zeros((round((.14*len(notes)+1.3)*SR),2))
 for i,n in enumerate(notes):put(a,bell(n,1.2),i*.14,.34,(-.4+i*.8/max(1,len(notes)-1)))
 save(name,a)
for name,d in [('cape_sweep',1.25),('bat_rise',.75),('bat_fly',.55),('bat_sink',.65),('bat_press',.35)]:
 t=np.arange(round(d*SR))/SR;noise=rng.normal(0,1,len(t));noise=np.convolve(noise,np.ones(11)/11,mode='same')
 flutter=(.4+.6*np.sin(t*math.pi*19)**2);y=noise*np.sin(math.pi*t/d)**2*flutter
 y+=.08*np.sin(2*np.pi*(110*t+35*t*t))*np.sin(math.pi*t/d)**2
 save(name,y)
for name,n in [('bat_tick',78),('moon_tick',86),('bat_stop',62),('moon_stop',74)]:save(name,bell(n,.32 if 'tick' in name else .65))
line=np.zeros((round(1.15*SR),2))
for i,n in enumerate([74,77,81,86,89]):put(line,pluck(n,.42),i*.135,.3,-.5+i*.25)
save('moon_line',line)
(SOURCE/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
for item in manifest:
 old=OUT/Path(item['file']).with_suffix('.wav')
 if old.exists():old.unlink()
print(f'Built {len(manifest)} original Fang audio assets, including three seamless gothic waltz loops.')
