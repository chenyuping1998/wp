from pathlib import Path
import json,subprocess,hashlib,sys
import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly
import imageio_ffmpeg
R=Path('E:/stake');SR=44100;FF=imageio_ffmpeg.get_ffmpeg_exe()
def decode(p):
 if p.suffix=='.wav':return wavfile.read(p)[1].astype(np.float32)/32768
 b=subprocess.check_output([FF,'-v','error','-i',str(p),'-f','f32le','-ar',str(SR),'-ac','2','-']);return np.frombuffer(b,dtype='<f4').reshape(-1,2).copy()
def envelope(events,t):
 out=np.full(t.shape,events[0]['v'],dtype=np.float32);prev=events[0]
 for e in events[1:]:
  mask=(t>=prev['t'])&(t<e['t'])
  if e['k']=='linear' and e['t']>prev['t']:out[mask]=prev['v']+(e['v']-prev['v'])*(t[mask]-prev['t'])/(e['t']-prev['t'])
  else:out[mask]=prev['v']
  prev=e
 out[t>=prev['t']]=prev['v'];return out
def db(a):return float(20*np.log10(max(float(a),1e-12)))
selected=[(sys.argv[2],str(Path(sys.argv[1]).resolve()))] if len(sys.argv)>2 else [('fjord','FjordSaga維京長屋'),('gallery','GalleryNight夜博物館'),('spray','SprayMonkey塗鴉猴')]
for key,app in selected:
 root=Path(app) if Path(app).is_absolute() else R/'wp/apps'/app;src=root/f'design/source/{key}_audio';audio=root/'static/assets/audio/wild_alchemy';schedules=json.loads((src/'MIX_SCENARIOS.json').read_text());loops=json.loads((audio/'loop_windows.json').read_text());report={};samples={p.stem:decode(p) for p in (audio/'sfx').glob('*.wav')};bgm=decode(audio/'bgm_base.m4a')[:loops['bgm_base']['frames']]
 for name,plan in schedules.items():
  n=round(plan['duration']*SR);t=np.arange(n)/SR;mix=bgm[np.arange(n)%len(bgm)]*envelope(plan['music'],t)[:,None];stingers=np.zeros_like(mix)
  for s in plan['sources']:
   start=round(s['start']*SR);duration=plan['duration']-s['start'];x=samples[s['name']]
   if s['loop']:
    core=x[:loops[s['name']]['frames']];length=round(duration*SR);x=core[np.arange(length)%len(core)]
   elif s['rate']!=1:x=resample_poly(x,1000,round(1000*s['rate']),axis=0)
   length=min(len(x),n-start,round((s['end']-s['start'])*SR) if s['end'] is not None else n-start)
   if length<=0:continue
   contribution=x[:length]*envelope(s['gain'],t[start:start+length])[:,None];mix[start:start+length]+=contribution
   if s['name'].startswith('win_tier_') or s['name']=='coin_shimmer':stingers[start:start+length]+=contribution
  # Keep natural headroom; never normalize each audition to the same level.
  tail=round(.3*SR);mix[-tail:]*=np.linspace(1,0,tail)[:,None]
  peak=db(np.max(abs(resample_poly(mix,4,1,axis=0))));assert peak<-1,(key,name,peak)
  full_peak=peak+db(1/.5625);assert full_peak < -1,(key,name,'full volume',full_peak)
  row={'true_peak_db':peak,'full_volume_true_peak_db':full_peak,'duration':plan['duration'],'sources':len(plan['sources'])}
  if plan['skip_at'] is not None:
   silence=stingers[round((plan['skip_at']+.11)*SR):round((plan['skip_at']+.6)*SR)];row['post_skip_stinger_rms_db']=db(np.sqrt(np.mean(silence*silence)));assert row['post_skip_stinger_rms_db']< -80,row
  wavfile.write(src/(name+'.wav'),SR,(mix*32767).astype('<i2'));subprocess.run([FF,'-v','error','-y','-i',str(src/(name+'.wav')),'-c:a','libmp3lame','-b:a','128k',str(src/(name+'.mp3'))],check=True);report[name]=row
 # Repeated-play and skip masters derive only from the licensed delivered cues.
 licenses=json.loads((src/'LICENSES.json').read_text(encoding='utf-8'));by_source={r['source_file']:r for r in licenses};licenses=[r for r in licenses if not r['output_filename'].startswith(('twenty_spins.','wins_and_skip.'))]
 for name in schedules:
  ids=set(r['name'] for r in schedules[name]['sources']);outputs={'sfx/'+i+'.wav' for i in ids}|{'bgm_base.m4a'}
  used={r['source_file']:r for r in licenses if r['output_filename'] in outputs}
  for ext in ['wav','mp3']:
   for r in used.values():licenses.append({**r,'output_filename':name+'.'+ext})
 (src/'LICENSES.json').write_text(json.dumps(licenses,ensure_ascii=False,indent=2),encoding='utf-8')
 # Confirm music files stayed identical to the approved original arrangements.
 report['music_unchanged']=all(hashlib.sha256((audio/f).read_bytes()).digest()==hashlib.sha256((src/'archive/v1_20261116/wild_alchemy'/f).read_bytes()).digest() for f in ['bgm_base.m4a','bgm_feature.m4a'])
 assert report['music_unchanged'];report['passed']=True;(src/'MIX_VALIDATION.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(key,report,flush=True)
