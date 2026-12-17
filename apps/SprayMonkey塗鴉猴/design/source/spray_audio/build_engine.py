"""Original arrangements made only from CC0 recordings. No oscillators/noise generators.
Copied into each game's source folder so the delivered build is self-contained.
"""
from pathlib import Path
import json,sys,subprocess,math,shutil,hashlib
import numpy as np
from scipy import signal
from scipy.io import wavfile
import imageio_ffmpeg
SR=44100
FF=imageio_ffmpeg.get_ffmpeg_exe()
DUR={'btn':.14,'coin_shimmer':2.,'feature_bell':2.70,'fs_intro':3.3442,'fs_outro':3.2926,'ladder_step':1.5782,'line_win':.9095,'plus_spins':1.1495,'reel_stop':.23,'reel_stop_block':.56,'reel_tension':2.4,'scatter_1':.6797,'scatter_2':.78,'scatter_3':.85,'scatter_4':.883,'scatter_5':.9739,'spin':.52,'transition':2.0593,'vial_fill':.71,'wild_charge':1.65,'wild_release':1.1335,'win_cap':3.7252,'win_tier_big':1.6,'win_tier_super':2.2,'win_tier_mega':2.9,'win_tier_epic':3.6,'win_tier_max':4.6}

class Studio:
 def __init__(self,root,theme):
  self.root=Path(root);self.theme=theme;self.src=self.root/'design/source'/f'{theme}_audio';self.raw=self.src/'raw';self.out=self.root/'static/assets/audio/wild_alchemy';(self.out/'sfx').mkdir(parents=True,exist_ok=True)
  self.sources={x['id']:x for x in json.loads((self.src/'SOURCES.json').read_text(encoding='utf-8'))};self.cache={};self.notes={};self.used=set();self.licenses=[];self.metrics={};self.loops={}
 def rawsound(self,key):
  self.used.add(key)
  if key not in self.cache:
   b=subprocess.check_output([FF,'-v','error','-i',str(self.raw/self.sources[key]['file']),'-f','f32le','-ar',str(SR),'-ac','2','-'])
   x=np.frombuffer(b,dtype='<f4').reshape(-1,2).copy();peak=np.max(np.abs(x));x/=max(peak,.0001)
   # Trim recording lead-in only, preserving real attack. Longer field recordings
   # remain continuous and are sliced explicitly by the cue producer.
   if key not in ['fire','spray','clock_bell','choir']:
    env=np.max(np.abs(x),axis=1);idx=np.flatnonzero(env>.015)
    if len(idx):x=x[max(0,int(idx[0]) - 80):]
   self.cache[key]=x
  return self.cache[key]
 def sample(self,key,duration=.5,note=None,offset=0):
  self.used.add(key);cachekey=(key,round(duration,4),note,offset)
  if cachekey in self.notes:return self.notes[cachekey].copy()
  x=self.rawsound(key);start=int(offset*SR);x=x[start:]
  if note is not None:
   ratio=2**((note-self.sources[key]['midi'])/12);n=min(len(x),int(duration*SR*ratio)+4);x=signal.resample(x[:n],max(1,round(n/ratio)))
  n=int(duration*SR);x=x[:n].copy()
  if len(x)<n:x=np.pad(x,((0,n-len(x)),(0,0)))
  f=min(int(.045*SR),len(x)//3);attack=min(int(.002*SR),len(x)//8)
  x[:attack]*=np.linspace(0,1,attack)[:,None];x[-f:]*=np.linspace(1,0,f)[:,None]
  self.notes[cachekey]=x.copy();return x
 def new(self,sec):return np.zeros((round(sec*SR),2),np.float32)
 def put(self,mix,key,t=0,gain=.2,duration=.5,note=None,pan=0,offset=0,wrap=False,reverse=False):
  x=self.sample(key,duration,note,offset)
  if reverse:x=x[::-1].copy();a=min(int(.02*SR),len(x)//3);x[:a]*=np.linspace(0,1,a)[:,None]
  x*=gain;x[:,0]*=min(1,1-pan);x[:,1]*=min(1,1+pan);pos=round(t*SR)
  if wrap:
   for a in range(0,len(x),len(mix)):
    part=x[a:a+len(mix)];p=(pos+a)%len(mix);n=min(len(part),len(mix)-p);mix[p:p+n]+=part[:n];mix[:len(part)-n]+=part[n:]
  else:
   n=min(len(x),len(mix)-pos)
   if n>0:mix[pos:pos+n]+=x[:n]
 def room(self,x,amount=.12,circular=False):
  y=x.copy()
  for sec,g in [(.031,.43),(.073,.28),(.127,.16),(.211,.09)]:
   d=round(sec*SR)
   if circular:y+=np.roll(x[:,::-1],d,axis=0)*amount*g
   elif d<len(x):y[d:]+=x[:-d,::-1]*amount*g
  return y
 def provenance(self,file):
  for key in sorted(self.used):
   a=self.sources[key];self.licenses.append(dict(output_filename=file,source_url=a['source_url'],author=a['author'],license=a['license'],original_filename=a['original_filename'],source_file='raw/'+a['file'],sha256=a['sha256']))
 def write(self,name,x,peak=None,loop=False,bgm=False):
  x=self.room(x,.14 if bgm else .09,loop)
  if not bgm:
   # Remove handling rumble/DC and soften the repeated cues without replacing
   # the recorded attacks. This is sample post-production, not synthesis.
   cutoff={'btn':4500,'spin':5800,'reel_stop':3600 if self.theme=='spray' else 4800,'reel_stop_block':5200,'vial_fill':4800,'line_win':5500,'coin_shimmer':3200,'reel_tension':3000}.get(name,9000)
   x=signal.sosfilt(signal.butter(2,32,fs=SR,btype='highpass',output='sos'),x,axis=0).astype(np.float32)
   x=signal.sosfilt(signal.butter(3,cutoff,fs=SR,btype='lowpass',output='sos'),x,axis=0).astype(np.float32)
   if name in ['coin_shimmer','reel_tension']:
    target=-29.5 if name=='coin_shimmer' else -31
    x*=10**(target/20)/max(np.sqrt(np.mean(x*x)),1e-9)
    peak=None
  if peak is not None:x*=10**(peak/20)/max(np.max(np.abs(x)),1e-9)
  # Sampled transient overshoot is measured at 4x, retain at least 1.4dB headroom.
  tp=np.max(np.abs(signal.resample_poly(x,4,1,axis=0)))
  if tp>10**(-1.5/20):x*=10**(-1.5/20)/tp
  if loop:
   core=len(x)
   # A short recording-derived crossfade makes the exact musical join continuous.
   # 2026-11-26: not for the music. Its notes and room are placed circularly (wrap / circular), so the end
   # already runs into the start; this fade-out + fade-in was a ~30 ms hole at every loop (the user heard
   # the music "cut out and replay"). Kept for the short sfx loops.
   if not bgm:
    n=min(round(.016*SR),len(x)//20);q=np.linspace(0,1,n)[:,None]
    x[:n]*=q;x[-n:]*=1-q
   # Source buffers loop over the core only. The file post-roll fades to silence,
   # satisfying delivery tails without adding a gap to gameplay loops.
   tail=x[:round(.12*SR)].copy();tail*=np.linspace(1,0,len(tail))[:,None]**2;tail[-round(.055*SR):]=0
   x=np.concatenate([x,tail]);self.loops[name]={'start':0,'end':core/SR,'frames':core,'sample_rate':SR,'postroll':.12}
  else:
   n=min(round(.075*SR),len(x)//3);x[-n:]*=np.linspace(1,0,n)[:,None]**2;x[-round(.052*SR):]=0
  filename=('' if bgm else 'sfx/')+name+('.m4a' if bgm else '.wav');p=self.out/filename
  master=self.src/'masters'/f'{name}.wav';master.parent.mkdir(exist_ok=True)
  wavfile.write(master,SR,(np.clip(x,-1,1)*32767).astype('<i2'))
  if bgm:
   # Prefer linear gain. Loudnorm can control peaks when linear gain would miss
   # the loudness target. The true-peak target leaves room for AAC overshoot.
   target='loudnorm=I=-20:TP=-2.55:LRA=11'
   cmd=[FF,'-hide_banner','-i',str(master),'-af',target+':print_format=json','-f','null','-']
   log=subprocess.run(cmd,check=True,capture_output=True,text=True,encoding='utf-8',errors='replace').stderr
   data=json.loads(log[log.rfind('{'):log.rfind('}')+1])
   measured=(f":measured_I={data['input_i']}:measured_TP={data['input_tp']}"
             f":measured_LRA={data['input_lra']}:measured_thresh={data['input_thresh']}"
             f":offset={data['target_offset']}:linear=true")
   subprocess.run([FF,'-v','error','-y','-i',str(master),'-af',target+measured,'-c:a','aac','-b:a','96k','-ar',str(SR),str(p)],check=True)
  else:shutil.copy2(master,p)
  self.provenance(filename);self.metrics[name]={'duration':len(x)/SR,'recordings':sorted(self.used),'arrangement':'original; recorded samples only'}
  return x
 def music(self,feature):
  self.used=set();theme=self.theme
  bpm={'fjord':(84,108),'gallery':(84,104),'spray':(90,100)}[theme][feature];meter=3 if theme=='gallery' else 4;bars=24 if meter==3 else 16;beat=60/bpm;sec=bars*meter*beat;x=self.new(sec)
  # Eight-bar original motif, repeated with register and instrument variations.
  motifs={'fjord':[62,65,69,67,64,62,57,60,62,67,65,64,69,67,64,62],'gallery':[62,69,65,64,67,72,69,65,64,62,57,60,65,67,64,62],'spray':[62,65,69,72,69,67,64,60,62,69,67,65,64,60,57,62]}
  roots=[50,50,48,53,50,55,48,45];mel=motifs[theme]
  for bar in range(bars):
   t=bar*meter*beat;root=roots[(bar//2)%8]
   if theme=='fjord':
    for b in range(4):
     self.put(x,'frame' if b%2==0 else 'tek',t+b*beat,.15 if feature else .09,.3,wrap=True)
     if feature or b%2==1:self.put(x,'shaker',t+(b+.5)*beat,.035,.15,pan=.25,wrap=True)
    for degree in [0,7,12]:self.put(x,'bow',t,.075 if feature else .065,meter*beat,note=root+degree,pan=-.15,wrap=True)
    self.put(x,'pluck',t,.13,1.0,note=root+12,pan=.15,wrap=True)
    for b in [0,1.5,2.5]:self.put(x,'recorder',t+b*beat,.065 if feature else .055,.4,note=mel[(bar*2+int(b))%16]+12,pan=.12,wrap=True)
    if feature:
     self.put(x,'horn',t,.09,1.2,note=root,wrap=True)
     if bar%4==0:self.put(x,'choir',t,.065,1.3,note=62,offset=.4,wrap=True)
    if bar%4==0:self.put(x,'fire',t,.014,min(4*meter*beat,12),offset=2,wrap=True)
   elif theme=='gallery':
    self.put(x,'bass',t,.20,.7,note=root-12,wrap=True)
    for b in [1,2]:
     for d in [0,3,7]:self.put(x,'pizz',t+b*beat,.075,.34,note=root+12+d,pan=-.15,wrap=True)
     self.put(x,'shaker',t+b*beat,.025,.14,pan=.25,wrap=True)
    inst='harp' if feature else 'harpsi'
    for b in [0,1,2]:self.put(x,inst,t+b*beat,.10,.58,note=mel[(bar*2+b)%16]+12,pan=.1,wrap=True)
    if feature:
     for d in [0,7]:self.put(x,'violin',t,.052,meter*beat,note=root+12+d,pan=.22,wrap=True)
     if bar%4==0:self.put(x,'choir',t,.028,1.2,note=65,offset=.4,wrap=True)
   else:
    # 2026-11-26 (user: the main-game music kept cutting out and replaying): every part here was a short
    # hit, so the groove fell to silence before each downbeat (57 gaps a loop, up to 0.34 s) and the
    # same two bars came round again and again. Now a bowed-string chord bed holds under every two bars
    # (a horn bed joins in the free games), the bass holds to its next note, the piano chords ring into
    # each other, an open hat on the 'and' of 4 drives into each downbeat, a snare fill closes every
    # fourth bar, and bars 9-16 answer the tune an octave up on another instrument.
    for b in [0,1.75,2,3.5]:self.put(x,'bassdrum',t+b*beat,.18,.24,wrap=True)
    for b in [1,3]:self.put(x,'snare',t+b*beat,.105,.25,wrap=True)
    for b in range(8):self.put(x,'hat',t+(b*.5+(.075 if b%2 else 0))*beat,.035,.1,pan=.2 if b%2 else -.2,wrap=True)
    self.put(x,'hat',t+3.5*beat,.03,.34,pan=.25,wrap=True)
    if bar%4==3:
     for k in range(4):self.put(x,'snare',t+(3+k*.25)*beat,.05+.012*k,.14,pan=(-.15,.15)[k%2],wrap=True)
    if bar%2==0:
     for d,pn in [(0,-.3),(3,.3),(7,-.1),(10,.15)]:self.put(x,'bow',t,.034,2*meter*beat+.4,note=root+12+d,pan=pn,wrap=True)
     if feature:self.put(x,'horn',t,.05,2*meter*beat,note=root,pan=.1,wrap=True)
    self.put(x,'bass',t,.20,1.55*beat,note=root-12,wrap=True);self.put(x,'bass',t+1.5*beat,.12,1.0*beat,note=root-12+7,wrap=True);self.put(x,'bass',t+2.5*beat,.15,1.6*beat,note=root-5,wrap=True)
    for b in [0,1.65,3]:
     for d in [0,3,7,10]:self.put(x,'piano',t+b*beat,.06,1.5,note=root+12+d,pan=-.2,wrap=True)
    if bar%2==0:
     second=bar>=8
     lead=('horn' if second else 'brass') if feature else ('piano' if second else 'clarinet')
     for b in [0,1.5,2.75]:self.put(x,lead,t+b*beat,.075 if not second else .06,.32 if lead in ('clarinet','brass') else .5,note=mel[(bar*2+int(b)+(4 if second else 0))%16]+(12 if second else 0),pan=.2,wrap=True)
    if bar%4==3:self.put(x,'spray',t+3*beat,.022,.3,offset=1.2,reverse=True,wrap=True)
  self.write('bgm_feature' if feature else 'bgm_base',x,peak=-5.5,loop=True,bgm=True)
 def cue(self,name):
  self.used=set();theme=self.theme;sec=DUR[name];loop=name in ['coin_shimmer','reel_tension'];x=self.new(sec)
  lead={'fjord':'pluck','gallery':'harpsi','spray':'piano'}[theme];body={'fjord':'wood1','gallery':'wood2','spray':'metal'}[theme];swish={'fjord':'cloth','gallery':'cloth','spray':'spray'}[theme]
  def hit(key=body,t=0,g=.3,d=.22,n=None,**kw):self.put(x,key,t,g,d,note=n,**kw)
  def phrase(notes,t=0,step=.13,g=.24,inst=lead,hold=.3):
   for i,n in enumerate(notes):hit(inst,t+i*step,g,hold,n)
  target=-8.0
  if name=='btn':hit(body,g=.22,d=.07);target=-20
  elif name=='spin':
   if theme=='fjord':hit('frame',g=.3,d=.26);hit(body,t=.025,g=.17,d=.15)
   elif theme=='gallery':phrase([62,65,69],step=.065,g=.16,inst='pizz',hold=.22);hit('cloth',g=.06,d=.3)
   else:hit('spray',g=.18,d=.32,offset=.1);hit('bassdrum',g=.24,d=.22)
   target=-14
  elif name=='reel_stop':hit(body,g=.2,d=.13);target=-16
  elif name=='reel_stop_block':
   hit(body,g=.35,d=.27);hit('thump',t=.012,g=.18,d=.3)
   if theme=='fjord':hit('metal',t=.025,g=.045,d=.15)
   target=-12
  elif name.startswith('scatter_'):
   level=int(name[-1]);phrase([62,65,69,72,74][:level],step=.08,g=.25,inst='chime',hold=.4)
   hit(lead,t=.01,g=.10+.015*level,d=.4,n=62)
   x*=10**((-26+1.8*(level-1))/20)/max(np.sqrt(np.mean(x*x)),1e-9);target=None
  elif name in ['coin_shimmer','reel_tension']:
   # Overlap attack-free recorded sustain with Hann windows. Five grains fit
   # the 2s core exactly; no piano/bell attack restarts at the file boundary.
   inst={'fjord':'bow','gallery':'violin','spray':'piano'}[theme]
   hop=sec/5;grain_seconds=hop*2;grain_n=round(grain_seconds*SR)
   for ni,note in enumerate([50,57,62]):
    source=self.sample(inst,1.35,note);start=round((.16+ni*.04)*SR);grain=source[start:start+grain_n].copy()
    if len(grain)<grain_n:grain=np.pad(grain,((0,grain_n-len(grain)),(0,0)))
    grain*=np.hanning(grain_n)[:,None]*(.22 if ni==0 else .13)
    for j in range(5):
     pos=round((j*hop+ni*.11)*SR)%len(x);count=min(len(grain),len(x)-pos);x[pos:pos+count]+=grain[:count];x[:len(grain)-count]+=grain[count:]
   if name=='reel_tension':
    for t in [0,.24,1.2,1.44]:hit('frame' if theme=='fjord' else 'thump' if theme=='gallery' else 'bassdrum',t,g=.035 if t%1.2==0 else .02,d=.18,wrap=True)
   target=None
  elif name.startswith('win_tier_'):
   level=['big','super','mega','epic','max'].index(name.removeprefix('win_tier_'));phrase([62,65,69,74],step=.16,g=.24,hold=.55)
   if level>=1:phrase([69,72,74,77],t=.68,step=.16,g=.19,hold=.6)
   if level>=2:phrase([74,72,69,77,74],t=1.35,step=.13,g=.17,hold=.6)
   if level>=3:phrase([65,69,72,77],t=1.98,step=.13,g=.16,hold=.55)
   if level>=4:phrase([74,77,81,86],t=2.42,step=.13,g=.14,hold=.5)
   if level>0:
    for j in range(level+1):hit('frame' if theme=='fjord' else 'thump' if theme=='gallery' else 'bassdrum',j*.64,g=.12,d=.3)
   if level>=2:
    for n in [50,57,62]:hit('horn' if theme=='fjord' else 'violin' if theme=='gallery' else 'brass',g=.05,d=sec-.12,n=n)
   if level>=3 and theme=='fjord':hit('choir',t=.3,g=.05+(level-3)*.015,d=min(1.7,sec-.45),n=62,offset=.4)
   target=-10+level*1.25
  elif name=='line_win':phrase([62,65,69],step=.12,g=.2,hold=.32);target=-15
  elif name=='vial_fill':
   hit(swish,g=.055,d=.22,offset=.4);phrase([62,69],step=.09,g=.13,inst='harp' if theme=='gallery' else lead,hold=.2);target=-17
  elif name=='ladder_step':phrase([62,65,69,74],step=.16,g=.22,inst='horn' if theme=='fjord' else lead,hold=.5);hit('frame' if theme=='fjord' else body,g=.14,d=.22);target=-10
  elif name=='plus_spins':phrase([69,72,74,77],step=.14,g=.20,hold=.4);target=-11
  elif name=='wild_charge':
   hit(swish,g=.18,d=1.25,offset=.1,reverse=True)
   for i,n in enumerate([50,57,62,65]):hit('bow' if theme=='fjord' else 'violin' if theme=='gallery' else 'piano',i*.18,g=.12,d=.85,n=n)
   if theme=='fjord':
    for i in range(12):hit('frame',i*.115,g=.035+i*.009,d=.14)
    hit('choir',g=.05,d=1.1,n=50,offset=.4)
   target=-11
  elif name=='wild_release':hit(body,g=.28,d=.3);phrase([62,69,74],step=.13,g=.24,inst='horn' if theme=='fjord' else lead,hold=.55);target=-8
  elif name=='transition':hit(swish,g=.2,d=1.6,offset=.3);hit('stone_scrape' if theme=='gallery' else body,g=.13,d=1.5,offset=.05);target=-12
  elif name=='feature_bell':
   phrase([62,65,69,74],step=.23,g=.22,inst='horn' if theme=='fjord' else lead,hold=.9)
   if theme=='gallery':hit('clock_bell',g=.17,d=2.1,offset=50)
   else:hit('horn' if theme=='fjord' else 'brass',g=.16,d=1.3,n=50)
   target=-7
  elif name in ['fs_intro','fs_outro','win_cap']:
   notes=[62,65,69,74,77,74] if name=='fs_intro' else [62,69,74,77,81,74] if name=='win_cap' else [77,74,69,65,62]
   phrase(notes,step=.23,g=.23,hold=.8)
   for n in [50,57,62]:hit('horn' if theme=='fjord' else 'harp' if theme=='gallery' else 'brass',g=.08,d=1.5,n=n)
   hit('frame' if theme=='fjord' else 'thump' if theme=='gallery' else 'bassdrum',g=.13,d=.35)
   if name=='fs_intro' and theme=='fjord':hit('choir',t=.3,g=.10,d=1.2,n=62,offset=.4)
   if name=='win_cap' and theme=='fjord':hit('choir',t=.2,g=.09,d=1.6,n=62,offset=.4);hit('metal',g=.08,d=.25)
   target=-4.5 if name=='win_cap' else -8
  else:raise ValueError(name)
  return self.write(name,x,peak=target,loop=loop)
 def run(self):
  self.music(False);self.music(True);audio={name:self.cue(name) for name in DUR}
  order=['spin']+['reel_stop']*5+['reel_stop_block','line_win']+[f'scatter_{i}' for i in range(1,6)]+['wild_charge','wild_release','vial_fill','ladder_step','feature_bell','transition','fs_intro']
  parts=[]
  for name in order:parts.extend([audio[name],self.new(.22)])
  for name in ['win_tier_big','win_tier_super','win_tier_mega','win_tier_epic','win_tier_max']:
   cue=audio[name].copy();bed=audio['coin_shimmer'][:round(2*SR)];count=self.new(max(5.,len(cue)/SR+1));count[:len(cue)]+=cue
   for i in range(0,len(count),len(bed)):
    n=min(len(bed),len(count)-i);count[i:i+n]+=bed[:n]*.6
   count[-round(.12*SR):]*=np.linspace(1,0,round(.12*SR))[:,None];parts.extend([count,audio['win_cap'],self.new(.3)])
  parts.append(audio['fs_outro']);preview=np.concatenate(parts);wavfile.write(self.src/'preview.wav',SR,(np.clip(preview,-1,1)*32767).astype('<i2'))
  subprocess.run([FF,'-v','error','-y','-i',str(self.src/'preview.wav'),'-c:a','libmp3lame','-b:a','128k',str(self.src/'preview.mp3')],check=True)
  self.used=set().union(*(set(row['recordings']) for name,row in self.metrics.items() if not name.startswith('bgm_')))
  self.provenance('preview.wav');self.provenance('preview.mp3')
  (self.src/'LICENSES.json').write_text(json.dumps(self.licenses,ensure_ascii=False,indent=2),encoding='utf-8')
  (self.out/'loop_windows.json').write_text(json.dumps(self.loops,indent=2),encoding='utf-8')
  (self.root/'src/game/audioLoopWindows.json').write_text(json.dumps(self.loops,indent=2),encoding='utf-8')
  (self.src/'ARRANGEMENT.json').write_text(json.dumps({'version':2,'theme':self.theme,'policy':'Original arrangements from CC0 real recordings; no generated oscillator, noise or AI audio.','polish':'Repeated-cue EQ/levels; bounded runtime voices; attack-free sustained counting loop; audio-clock releases and priority music duck.','key':'D minor / D Dorian','tempos':{'fjord':[84,108],'gallery':[84,104],'spray':[90,100]}[self.theme],'meter':'3/4 (24 bars)' if self.theme=='gallery' else '4/4 (16 bars)','files':self.metrics},ensure_ascii=False,indent=2),encoding='utf-8')
  print(self.theme,'built',len(self.metrics),'original sampled cues;',sum(p.stat().st_size for p in self.out.rglob('*') if p.is_file()),'bytes',flush=True)

if __name__=='__main__':Studio(sys.argv[1],sys.argv[2]).run()
