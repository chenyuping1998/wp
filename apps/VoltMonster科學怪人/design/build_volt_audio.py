"""Volt Monster original score + physical/electrical/nonverbal synthesis.
No recordings, samples, third-party melodies or inherited game audio are read.
Rebuild: python design/build_volt_audio.py
"""
from pathlib import Path
from functools import lru_cache
import hashlib,json,math,re,subprocess,sys
import numpy as np
import soundfile as sf
from scipy.signal import butter,sosfilt,resample_poly,iirpeak,lfilter
import pyloudnorm as pyln
import imageio_ffmpeg
D=Path(__file__).resolve().parent;APP=D.parent
OUT=APP/'static/assets/audio/volt';SRC=D/'source/volt_audio';MASTERS=SRC/'masters'
for p in [OUT,SRC,MASTERS]:p.mkdir(parents=True,exist_ok=True)
SR=44100;FF=imageio_ffmpeg.get_ffmpeg_exe();RNG=np.random.default_rng(11082026)
REPORT=[];SFX={}
LOOPS_ONLY='--loops-only' in sys.argv
if LOOPS_ONLY:
 previous=json.loads((SRC/'audio_manifest.json').read_text())
 REPORT=[r for r in previous['files'] if not (r['loop'] and not r['music'])]
 SFX={k:v for k,v in previous['effects'].items() if not any(r['name']==k and r['loop'] and not r['music'] for r in previous['files'])}

def hz(n):return 440*2**((n-69)/12)
def t(d):return np.arange(round(d*SR),dtype=np.float64)/SR
def fade(x,head=.003,tail=.04):
 x=np.array(x,copy=True);shape=(-1,)+(1,)*(x.ndim-1)
 a=min(len(x),max(1,round(head*SR)));b=min(len(x),max(1,round(tail*SR)))
 x[:a]*=np.linspace(0,1,a).reshape(shape);x[-b:]*=np.linspace(1,0,b).reshape(shape);return x

def noise(d,lo=200,hi=6000,decay=8,seed=0):
 q=t(d);g=np.random.default_rng(seed or 11082026)
 x=g.standard_normal(len(q));sos=butter(2,[lo,hi],btype='bandpass',fs=SR,output='sos')
 return fade(sosfilt(sos,x)*np.exp(-decay*q),.001,.025)

@lru_cache(maxsize=400)
def note(n,d,kind='glass'):
 q=t(d);p=2*np.pi*hz(n)*q
 if kind=='organ':
  x=sum(a*np.sin(h*p+.018*np.sin(2*np.pi*5.1*q)) for h,a in [(1,1),(2,.32),(3,.18),(4,.12),(6,.06)])
  env=(1-np.exp(-q/ .015))*np.exp(-q*.9)
 elif kind=='pizz':
  x=sum(np.sin(p*h+.004*h*np.sin(q*18))*np.exp(-q*(4+h*1.6))/h**1.25 for h in range(1,10));env=1-np.exp(-q/.0015)
 elif kind=='bass':
  x=np.sin(p)+.25*np.sin(2*p)+.09*np.sin(3*p);env=(1-np.exp(-q/.004))*np.exp(-q*4)
 elif kind=='glass':
  x=np.sin(p+1.8*np.exp(-q*12)*np.sin(2.01*p))+.17*np.sin(4.03*p)*np.exp(-q*12);env=(1-np.exp(-q/.002))*np.exp(-q*4.5)
 elif kind=='theremin':
  x=np.sin(p+.11*np.sin(2*np.pi*5.3*q))+.12*np.sin(2*p);env=np.minimum(q/.08,1)*np.minimum((d-q)/.12,1)*.75
 elif kind=='copper':
  x=sum(a*np.sin(p*h)*np.exp(-q*e) for h,a,e in [(1,1,7),(2.76,.42,11),(5.4,.13,18)]);env=1-np.exp(-q/.001)
 else:raise ValueError(kind)
 return fade(x*env,.002,min(.06,d*.2)).astype('float32')

def drum(kind):
 d={'kick':.24,'snare':.14,'hat':.07,'wood':.10}[kind];q=t(d)
 if kind=='kick':x=np.sin(2*np.pi*(48*q+3*(1-np.exp(-q*38))))*np.exp(-q*23)
 elif kind=='snare':x=noise(d,700,6000,38,111)+.20*np.sin(2*np.pi*185*q)*np.exp(-q*30)
 elif kind=='hat':x=noise(d,3800,9500,65,112)*.45
 else:x=np.sin(2*np.pi*830*q)*np.exp(-q*70)+.27*np.sin(2*np.pi*1320*q)*np.exp(-q*95)
 return fade(x,.001,.015).astype('float32')
DRUMS={k:drum(k) for k in ['kick','snare','hat','wood']}

def blank(d,stereo=False):return np.zeros((round(d*SR),2) if stereo else round(d*SR),np.float32)
def add(dst,x,sec=0,gain=1,pan=0,wrap=False):
 x=np.asarray(x,dtype=np.float32)*gain
 if dst.ndim==2 and x.ndim==1:x=np.stack([x*math.sqrt((1-pan)/2),x*math.sqrt((1+pan)/2)],axis=1)
 start=round(sec*SR)
 if wrap:
  # Events are shorter than a bar; at most one boundary crossing.
  start%=len(dst);n=min(len(x),len(dst)-start);dst[start:start+n]+=x[:n]
  if n<len(x):dst[:len(x)-n]+=x[n:]
 else:
  n=min(len(x),len(dst)-start)
  if n>0:dst[start:start+n]+=x[:n]

def room(x,cyclic=False):
 y=x.copy()
 for i,(delay,gain) in enumerate([(.037,.11),(.061,.08),(.103,.05),(.157,.025)]):
  n=round(delay*SR)
  if cyclic:y+=np.roll(x,n,axis=0)*gain
  elif len(x)>n:y[n:]+=x[:-n]*gain
 return y

def arc(d=.4,up=True,seed=1):
 q=t(d);f=np.linspace(95 if up else 650,950 if up else 75,len(q));p=2*np.pi*np.cumsum(f)/SR
 buzz=np.sin(p+2.1*np.sin(p*.47))+ .35*np.sin(p*2.03)
 crack=noise(d,1200,7800,0,seed)*(0.35+.65*np.maximum(0,np.sin(q*2*np.pi*71)))
 return fade((.35*buzz+.22*crack)*np.sin(np.pi*q/d)**1.3,.004,.025)

def motor(d=.65,up=True,seed=2):
 q=t(d);f=np.linspace(45 if up else 140,140 if up else 35,len(q));p=2*np.pi*np.cumsum(f)/SR
 return fade((np.sin(p)+.22*np.sin(p*5)+noise(d,100,1300,0,seed)*.15)*np.sin(np.pi*q/d),.008,.035)

def relay(d=.18,heavy=False,seed=3):
 x=blank(d);add(x,noise(min(.07,d),350,5500,65,seed),0,.65)
 add(x,note(45 if heavy else 72,min(.16,d),'copper'),.008,.5)
 if d>.10:add(x,noise(min(.05,d-.06),400,3500,85,seed+5),.06,.28)
 return x

def voice(kind,level=1):
 # Original glottal excitation through moving vowel formants; no recorded voice.
 specs={
 'wave':[(.32,104,145,500,1300),(.38,138,108,680,1150)],
 'cheer':[(.62,95,165,430,1000),(.33,155,125,700,1350)],
 'laugh':[(.18,112,96,780,1200),(.20,119,99,760,1250),(.22,110,91,700,1150),(.31,100,85,640,1100)],
 'disappoint':[(.74,132,78,430,880)],
 'tesla':[(.31,90,120,650,1250),(.52,126,100,470,1050)],
 'level':[(.27,95+level*9,135+level*12,690,1350),(.42,140+level*9,115+level*7,460,1000)]}
 parts=specs[kind];dur=sum(p[0]+.055 for p in parts)+.16;x=blank(dur);at=0
 for i,(d,f0,f1,F1,F2) in enumerate(parts):
  q=t(d);f=np.linspace(f0,f1,len(q))*(1+.018*np.sin(2*np.pi*5.3*q));phase=2*np.pi*np.cumsum(f)/SR
  source=sum(np.sin(h*phase)*np.exp(-h*.16)/h**.75 for h in range(1,45))
  y=np.zeros_like(source)
  for fc,bw,g in [(F1,110,1),(F2,160,.60),(2500,220,.22)]:
   b,a=iirpeak(fc,fc/bw,fs=SR);y+=lfilter(b,a,source)*g
  y+=noise(d,250,3400,0,20+i)*.035
  y*=np.sin(np.pi*q/d)**.65
  add(x,fade(y,.012,.055),at,.9);at+=d+.055
 return room(x)

def jingle(d=1.4,tier=1,tesla=False):
 x=blank(d,True)
 phrases=[[62,65,69,74],[62,65,69,72,74],[62,69,74,77,76,74],[62,65,69,74,77,81,86],[50,62,65,69,74,77,81,86,89]]
 notes=phrases[min(4,max(0,tier-1))];step=min(.15,(d-.42)/len(notes))
 for k,n in enumerate(notes):
  add(x,note(n,min(.85,d-k*step),'glass' if tesla else 'organ'),k*step,.4,(-1)**k*.25)
  add(x,note(n-12,min(.52,d-k*step),'pizz'),k*step,.27,-.2)
 for n in [50,57,62,65,69]:add(x,note(n,min(1.0,d),'organ'),0,.11,.1)
 add(x,DRUMS['kick'],0,.55)
 if tier>2:add(x,arc(min(.65,d),True,101+tier),.04,.18,.3)
 return room(x)

def write(name,x,loop=False,music=False,target=-21,notes=None):
 x=np.asarray(x,np.float32);x-=x.mean(axis=0);x=room(x,loop)
 if loop:x=fade(x,.002,.002)
 else:x=np.pad(fade(x,.002,min(.05,len(x)/SR*.15)),((0,round(.07*SR)),(0,0)) if x.ndim==2 else (0,round(.07*SR)))
 # All cues have headroom before the runtime buses and user volume controls.
 peak=max(float(np.max(np.abs(x))),1e-9);x/=peak
 if music or (len(x)/SR>=.5 and name.startswith(('win_','tesla_award','fg_'))):
  loud=pyln.Meter(SR).integrated_loudness(x);x*=10**((target-loud)/20)
  if float(np.max(np.abs(x)))>.68:x*=.68/float(np.max(np.abs(x)))
 else:
  ceiling=.32 if name in ['button','volt_tick','tesla_tick','tesla_count'] else .60
  rms_target=.12 if name.startswith(('monster_','voice_')) else .095
  x*=min(ceiling,rms_target/max(float(np.sqrt(np.mean(x*x))),1e-8))
 master=MASTERS/(name+'.wav')
 sf.write(master,resample_poly(x,160,147,axis=0),48000,subtype='PCM_24')
 # Short looping machinery uses PCM to retain exact zero-crossing boundaries.
 ext='.ogg' if music or (not loop and len(x)>SR*1.4) else '.wav';out=OUT/(name+ext)
 alternate=OUT/(name+('.wav' if ext=='.ogg' else '.ogg'))
 if alternate.exists():alternate.unlink()
 if ext=='.wav':sf.write(out,x,SR,subtype='PCM_16')
 else:
  subprocess.run([FF,'-y','-v','error','-f','f32le','-ar',str(SR),'-ac',str(1 if x.ndim==1 else 2),'-i','pipe:0','-c:a','libvorbis','-q:a','4',str(out)],input=x.astype('<f4').tobytes(),check=True)
 # Protect decoded true peaks as well, including codec overshoot.
 a,sr=sf.read(out,always_2d=True,dtype='float32');tp=float(np.max(np.abs(resample_poly(a,4,1,axis=0))))
 if tp>10**(-1.8/20):raise ValueError(f'{name}: decoded true peak {20*np.log10(tp):.2f}')
 row={'name':name,'file':out.name,'loop':loop,'music':music,'duration':len(a)/sr,'sampleRate':sr,'channels':a.shape[1],'truePeakDbTP':round(20*math.log10(max(tp,1e-10)),3),'rmsDbFS':round(20*math.log10(max(float(np.sqrt(np.mean(a*a))),1e-10)),3),'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'bytes':out.stat().st_size,'provenance':'Original deterministic synthesis; no samples or inherited audio','master':str(master.relative_to(SRC))}
 if music:row.update(notes);row['targetLufs']=target;row['lufs']=round(pyln.Meter(sr).integrated_loudness(a),3)
 REPORT.append(row)
 if not music:SFX[name]='volt/'+out.name
 print(name,round(row['duration'],2),flush=True)

# A 32-bar original D-minor/dorian laboratory score, with an eight-bar B section.
def score(name,bpm,mode):
 beat=60/bpm;bars=32;dur=bars*4*beat;mix=blank(dur,True)
 progression=[(50,3),(50,3),(58,4),(57,4),(55,3),(53,4),(57,4),(57,4)]
 A=[[74,77,76,69],[72,69,65,69],[74,77,81,79],[76,73,69,73]]
 B=[[81,79,77,74],[79,77,76,72],[77,74,72,69],[73,76,81,76]]
 for bar in range(bars):
  root,third=progression[(bar//2)%8];base=bar*4*beat;section='B' if 16<=bar<24 else 'A'
  for k,interval in enumerate([0,7,12,7]):add(mix,DRUMS['kick'],base+k*beat,.13 if k%2==0 else .045,wrap=True);add(mix,note(root-12+interval,round(beat*.72,4),'bass'),base+k*beat,.30,0,True)
  for k in range(8):
   pos=(k*.5+(1/6 if k%2 else 0))*beat
   add(mix,DRUMS['hat'],base+pos,.065,.42,True)
   if mode!='hold' or k%2==0:add(mix,DRUMS['wood'],base+pos,.045,-.5,True)
  for k in [1,3]:add(mix,DRUMS['snare'],base+k*beat,.10,.1,True)
  for k in [0.5,1.5,2.5,3.5]:
   for n in [root,root+third,root+7]:add(mix,note(n+12,round(beat*.31,4),'pizz'),base+k*beat,.075,-.35,True)
  # The organ breathes on alternating bars; it is not a continuous wall of sound.
  if bar%2==0:
   for n in [root+12,root+12+third,root+19]:add(mix,note(n,round(beat*1.25,4),'organ'),base,.045,.25,True)
  if mode=='hold':
   melody=[root+24,root+19,root+24+third,root+19]
   if bar%2==0:
    for k,n in enumerate(melody):add(mix,note(n,round(beat*.7,4),'glass'),base+(k*.75+.25)*beat,.12,.35,True)
  else:
   melody=(B if section=='B' else A)[bar%4]
   if bar%4!=3 or mode=='feature':
    for k,n in enumerate(melody):
     add(mix,note(n,round(beat*.63,4),'glass' if mode=='feature' else 'organ'),base+(k*.75+.25)*beat,.17,-.1,True)
   if bar%4==3:
    add(mix,note(81 if section=='A' else 86,round(beat*1.35,4),'theremin'),base+1.5*beat,.09,.35,True)
  if mode=='feature':
   for k,n in enumerate([root+24,root+27,root+31,root+36]):add(mix,note(n,round(beat*.25,4),'copper'),base+(k*.5+1.75)*beat,.06,.45,True)
  if bar%8==7:
   for k in range(4):add(mix,DRUMS['snare'],base+(3+k*.25)*beat,.08+k*.012,(-1)**k*.25,True)
 write(name,mix,True,True,-21 if mode=='feature' else -22,{'bpm':bpm,'bars':bars,'meter':'4/4 swing eighths','key':'D minor / D dorian','instruments':['drawbar organ','pizzicato strings','plucked bass','FM glass mallet','theremin','mechanical percussion'],'arrangement':'A A B A-prime, eight-bar B section at bars 17-24','composition':'Original motifs and score in build_volt_audio.py'})

if not LOOPS_ONLY:
 score('bgm_workshop',100,'base');score('bgm_overcharge',128,'feature');score('bgm_battery_bank',112,'hold')

# Effects: every runtime cue is newly rendered from its own mechanical purpose.
def effect(name):
 seed=int(hashlib.sha256(name.encode()).hexdigest()[:8],16);loop=False
 if name=='button':x=relay(.115,seed=seed)
 elif name=='spin':
  x=blank(.60);add(x,relay(.12,True,seed),0,.75);add(x,motor(.52,True,seed),.06,.65)
 elif name.startswith('reel_stop_'):
  i=int(name[-1]);x=blank(.22+i*.012);add(x,relay(.14,True,seed),0,.7);add(x,note([50,53,55,57,60][i-1],.17,'copper'),.025,.55)
 elif name.startswith('plasma_land_'):
  i=int(name[-1]);x=blank(.48+i*.045);add(x,note([74,77,79,81,86][i-1],.45,'glass'),0,.6);add(x,arc(.18,True,seed),.025,.19)
 elif name in ['win_small','win_medium']:x=jingle(.85 if name=='win_small' else 1.5,1 if name=='win_small' else 2,True)
 elif name=='current_line':x=arc(.31,True,seed)*.65
 elif name=='monster_land':
  x=blank(.35);add(x,DRUMS['kick'],0,.9);add(x,relay(.2,True,seed),.025,.65)
 elif name in ['volt_lift','volt_lower']:
  x=motor(.72 if name=='volt_lift' else .46,name=='volt_lift',seed)
 elif name=='volt_press':x=relay(.18,True,seed)
 elif name in ['volt_tick','tesla_tick']:
  x=blank(.065);add(x,noise(.035,900 if name=='volt_tick' else 1800,6500,130,seed),0,.30);add(x,note(79 if name=='volt_tick' else 86,.05,'copper'),0,.65)
 elif name in ['volt_stop','tesla_stop']:
  x=blank(.65);add(x,motor(.24,False,seed),0,.35);add(x,relay(.25,True,seed),.06,.8);add(x,note(62 if name=='volt_stop' else 74,.48,'glass'),.10,.45)
 elif name=='volt_transfer':x=arc(.44,True,seed)
 elif name.startswith('volt_charge_'):x=jingle(.85+int(name[-1])*.17,int(name[-1]),True)
 elif name=='tesla_count':x=note(81,.17,'glass')+relay(.17,seed=seed)*.22
 elif name.startswith('tesla_award_'):x=jingle(1.3+int(name[-1])*.5,int(name[-1]),True)
 elif name=='energy_coin_land':
  x=blank(.48);add(x,note(86,.43,'copper'),0,.7);add(x,relay(.13,seed=seed),.02,.3)
 elif name=='energy_pop':x=arc(.21,True,seed)*.5+relay(.21,seed=seed)*.4
 elif name=='bigwin_hit':
  x=blank(1.1,True);add(x,noise(.8,45,1800,7,seed),0,.45,-.2);add(x,DRUMS['kick'],0,1);add(x,arc(.6,True,seed),.07,.30,.3)
 elif name in ['win_big','win_super','win_mega','win_epic','win_max']:
  tier=['win_big','win_super','win_mega','win_epic','win_max'].index(name)+1;x=jingle(1.5+tier*.55,tier)
 elif name=='win_panel':x=jingle(.78,1,True)
 elif name=='win_cap':x=jingle(1.7,4,True)
 elif name in ['fg_trigger','fg_intro']:x=jingle(2.1 if name=='fg_trigger' else 2.6,3 if name=='fg_trigger' else 4,True)
 elif name=='energy_reset':
  x=blank(.63);add(x,relay(.18,True,seed),0,.5)
  for i,n in enumerate([74,79,86]):add(x,note(n,.35,'glass'),i*.10,.35)
 elif name=='energy_tally':
  x=blank(.35)
  for i in range(4):add(x,relay(.08,seed=seed+i),i*.055,.26)
  add(x,note(86,.18,'copper'),.14,.35)
 elif name=='win_rollup_end':x=jingle(.7,2,True)
 elif name in ['volt_idle_loop','tesla_wait_loop','reel_tension_loop','tesla_score_loop','win_rollup_loop']:
  loop=True;dur=4 if name=='tesla_wait_loop' else 2;x=blank(dur,True);q=t(dur)
  if name=='tesla_wait_loop':
   for f,g in [(60,.25),(120,.10),(180,.04)]:add(x,np.sin(2*np.pi*f*q)*( .65+.35*np.cos(np.pi*q)),0,g,.1)
   add(x,noise(dur,80,1600,0,seed),0,.10,-.3)
  elif name=='reel_tension_loop':
   add(x,(np.sin(2*np.pi*88*q+.5*np.sin(2*np.pi*3*q))+.25*np.sin(2*np.pi*352*q))*(.6+.25*np.sin(2*np.pi*4*q)),0,.4)
   add(x,noise(dur,200,4000,0,seed),0,.10,.2)
  else:
   step=.5 if name=='volt_idle_loop' else .125 if name=='tesla_score_loop' else .25
   for i in range(round(dur/step)):
    add(x,note([74,79,81,79][i%4],.17,'glass' if name=='volt_idle_loop' else 'copper'),i*step,.10,(-1)**i*.25,True)
    if name!='volt_idle_loop':add(x,relay(.06,seed=seed+i),i*step,.09,0,True)
 elif name.startswith('monster_'):x=voice(name[8:])
 elif name=='voice_tesla_start':x=voice('tesla')
 elif name.startswith('voice_levelup_'):x=voice('level',int(name[-1]))
 elif name=='lightning_sweep':
  x=blank(1.3,True);add(x,motor(.32,True,seed),0,.4);add(x,arc(.68,True,seed),.25,.65,-.2);add(x,noise(.62,45,3000,10,seed),.60,.5,.15)
 elif name=='generator_rumble':x=motor(.85,True,seed)*.6+noise(.85,40,650,5,seed)*.35
 elif name=='tesla_show':
  x=blank(1.45,True);add(x,motor(1.05,True,seed),0,.6,-.25);add(x,arc(.72,True,seed),.56,.45,.25)
 elif name=='tesla_start':x=motor(1.15,True,seed)+arc(1.15,True,seed)*.24
 elif name=='tesla_levelup':x=jingle(1.5,3,True)
 elif name=='energy_shimmer':
  x=blank(1.45,True)
  for i,n in enumerate([86,81,89,86,93]):add(x,note(n,.60,'glass'),i*.17,.22,(-1)**i*.40)
 else:raise ValueError(name)
 write(name,x,loop)

names=['button','spin']+[f'reel_stop_{i}' for i in range(1,6)]+[f'plasma_land_{i}' for i in range(1,6)]+['win_small','win_medium','current_line','monster_land','volt_lift','volt_press','volt_tick','volt_stop','volt_transfer','volt_lower','tesla_tick','tesla_count','tesla_stop','energy_coin_land','energy_pop']+[f'volt_charge_{i}' for i in range(1,4)]+[f'tesla_award_{i}' for i in range(1,5)]+['bigwin_hit','win_big','win_super','win_mega','win_epic','win_max','win_panel','win_cap','fg_trigger','fg_intro','energy_reset','energy_tally','win_rollup_end','volt_idle_loop','reel_tension_loop','tesla_wait_loop','tesla_score_loop','win_rollup_loop','monster_wave','monster_laugh','monster_cheer','monster_disappoint','voice_tesla_start','voice_levelup_1','voice_levelup_2','voice_levelup_3','lightning_sweep','generator_rumble','tesla_show','tesla_start','tesla_levelup','energy_shimmer']
for name in names:
 if not LOOPS_ONLY or name in ['volt_idle_loop','tesla_wait_loop','reel_tension_loop','tesla_score_loop','win_rollup_loop']:effect(name)
BGM={'base':'volt/bgm_workshop.ogg','feature':'volt/bgm_overcharge.ogg','hold':'volt/bgm_battery_bank.ogg'}
(APP/'src/game/voltAudio.ts').write_text('/** Original Volt Monster audio. Rebuild: design/build_volt_audio.py. */\nexport const VOLT_SFX_FILES = '+json.dumps(SFX,indent=2)+' as const;\nexport type VoltSfxName = keyof typeof VOLT_SFX_FILES;\nexport const VOLT_MUSIC_FILES = '+json.dumps(BGM,indent=2)+' as const;\nexport type VoltMusicScene = keyof typeof VOLT_MUSIC_FILES;\n',encoding='utf-8')
(SRC/'audio_manifest.json').write_text(json.dumps({'creation':'Original procedural composition and sound design, including synthetic nonverbal monster vocals. No prerecorded samples, external generation service or inherited audio.','seed':11082026,'music':BGM,'effects':SFX,'files':REPORT},indent=2),encoding='utf-8')
(SRC/'PROVENANCE.md').write_text('# Volt Monster audio\n\nAll tracks and cues are original deterministic compositions and synthesis authored for this game. No third-party recording, melody, cloned human voice or inherited game audio is used. Source: `../../build_volt_audio.py`. Masters: 48 kHz / 24-bit WAV. Runtime: 44.1 kHz WAV/Vorbis. Monster vocals are nonverbal glottal/formant synthesis, not a recording.\n',encoding='utf-8')
print('DONE',len(REPORT),'files',round(sum(r['bytes'] for r in REPORT)/1024**2,2),'MiB',flush=True)
