"""Acceptance checks for licensed recorded audio; validates actual decoded exports."""
from pathlib import Path
import json,subprocess,hashlib,sys
import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly
import imageio_ffmpeg
ROOT=Path(__file__).resolve().parents[1];FF=imageio_ffmpeg.get_ffmpeg_exe();SR=44100
out=ROOT/'static/assets/audio/wild_alchemy';theme=json.loads((ROOT/'src/game/theme.json').read_text(encoding='utf-8'))['id'];source=ROOT/'design/source'/f'{theme}_audio'
licenses=json.loads((source/'LICENSES.json').read_text(encoding='utf-8'));loops=json.loads((out/'loop_windows.json').read_text());arr=json.loads((source/'ARRANGEMENT.json').read_text(encoding='utf-8'));problems=[];report={}
def check(ok,message):
 if not ok:problems.append(message)
def db(x):return float(20*np.log10(max(float(x),1e-12)))
# 2026-11-28: the long cues are AAC (.m4a) in sfx/ too, and Lumina renders (theme_*) join the package (add_lumina_sfx.py)
for p in list((out/'sfx').glob('*.wav'))+list((out/'sfx').glob('*.m4a'))+list(out.glob('*.m4a')):
 name=p.stem;rel=p.relative_to(out).as_posix();rows=[r for r in licenses if r['output_filename']==rel]
 check(bool(rows),rel+': missing license coverage')
 for r in rows:
  check(r['license'] in ('CC0-1.0','LuminaOGAL-1.0'),rel+': unexpected license')
  raw=source/r['source_file'];check(raw.exists(),rel+': missing original recording')
  if raw.exists():check(hashlib.sha256(raw.read_bytes()).hexdigest()==r['sha256'],rel+': changed raw recording')
 if p.suffix=='.wav':
  sr,data=wavfile.read(p);check(sr==SR and data.dtype==np.int16 and data.ndim==2 and data.shape[1]==2,rel+': invalid PCM format');x=data.astype(np.float32)/32768
 else:
  raw=subprocess.check_output([FF,'-v','error','-i',str(p),'-f','f32le','-ar',str(SR),'-ac','2','-']);x=np.frombuffer(raw,dtype='<f4').reshape(-1,2)
 peak=db(np.max(np.abs(resample_poly(x,4,1,axis=0))));tail=db(np.sqrt(np.mean(x[-2205:]**2)));rms=db(np.sqrt(np.mean(x*x)));duration=len(x)/SR
 check(peak<=-1.,f'{rel}: true peak {peak:.2f} > -1 dBTP');check(tail< -42,f'{rel}: tail {tail:.2f} dBFS')
 if name in loops:
  a=round(loops[name]['start']*SR);b=round(loops[name]['end']*SR)
  check(b<=len(x),rel+': loop end outside decoded buffer')
  seam=float(np.max(np.abs(x[b-1]-x[a])));local=np.max(np.abs(np.diff(x[max(0,b-441):b],axis=0)))
  check(seam<.015 or seam<=local*1.5,f'{rel}: loop jump {seam:.5f}')
 else:
  active=np.where(np.max(np.abs(x),axis=1)>.001)[0];check(len(active)>0 and active[0]/SR<=.05,rel+': first accent after 50 ms')
  check(abs(duration-arr['files'][name]['duration'])<(.05 if p.suffix=='.m4a' else .003),rel+': unexpected duration')
 row={'duration':duration,'true_peak_db':peak,'tail_dbfs':tail,'rms_dbfs':rms,'sources':len(rows)}
 if name in loops:row['loop_jump']=seam;row['loop_end']=loops[name]['end']
 if p.suffix=='.m4a' and name.startswith('bgm_'):
  log=subprocess.run([FF,'-hide_banner','-i',str(p),'-af','loudnorm=I=-20:TP=-1:LRA=11:print_format=json','-f','null','-'],capture_output=True,text=True,encoding='utf-8',errors='replace').stderr
  loud=json.loads(log[log.rfind('{'):log.rfind('}')+1]);row['integrated_lufs']=float(loud['input_i']);check(abs(row['integrated_lufs']+20)<1.5,rel+': music not near -20 LUFS')
 
 expected={'btn':.14,'coin_shimmer':2.,'feature_bell':2.70,'fs_intro':3.3442,'fs_outro':3.2926,'ladder_step':1.5782,'line_win':.9095,'plus_spins':1.1495,'reel_stop':.23,'reel_stop_block':.56,'reel_tension':2.4,'scatter_1':.6797,'scatter_2':.78,'scatter_3':.85,'scatter_4':.883,'scatter_5':.9739,'spin':.52,'transition':2.0593,'vial_fill':.71,'wild_charge':1.65,'wild_release':1.1335,'win_cap':3.7252,'win_tier_big':1.6,'win_tier_super':2.2,'win_tier_mega':2.9,'win_tier_epic':3.6,'win_tier_max':4.6,'cast_release':.5,'cast_impact':.62,'convert_charge':.3,'convert_gold':.78,'convert_seal':.42,'bgm_base':48,'bgm_feature':37}
 if theme=='spray':expected.update(line_win=.52,bgm_base=32*4*60/90,bgm_feature=32*4*60/100)
 check(name.startswith(('theme_','amb_')) or (name in expected and .8*expected[name]<=duration<=1.2*expected[name]),rel+': duration outside brief tolerance')
 report[name]=row
for names in [[f'scatter_{i}' for i in range(1,6)],['win_tier_'+i for i in ['big','super','mega','epic','max']]]:
 for a,b in zip(names,names[1:]):check(report[b]['rms_dbfs']>report[a]['rms_dbfs']+.1,f'{a} -> {b}: loudness does not rise')
check(len(report)==34+sum(1 for k in report if k.startswith(('theme_','amb_'))),'Expected 32 effects (27 + the conversion\'s 5, 2026-11-23) and 2 music loops')
size=sum(p.stat().st_size for p in (ROOT/'static/assets/audio').rglob('*') if p.is_file());check(size<=10_000_000,f'Audio package {size} exceeds 10 MB target')
report={'theme':theme,'bytes':size,'files':report,'problems':problems,'passed':not problems};(source/'VALIDATION.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(theme,':',len(report['files']),'decoded files;',size,'bytes;',len(problems),'failures')
for p in problems:print('FAIL:',p)
sys.exit(bool(problems))
