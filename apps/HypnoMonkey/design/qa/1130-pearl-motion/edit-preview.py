"""Edit actual wall-clock game recordings; preserve speed and the original mix."""
from pathlib import Path
import json,subprocess,os
from PIL import Image,ImageDraw,ImageFont

ROOT=Path(__file__).resolve().parent
VIDEO=Path(os.environ.get('HYPNO_VIDEO_DIR',ROOT/'video')).resolve()
OUT=VIDEO/'edit'
OUT.mkdir(parents=True,exist_ok=True)
FONT='/System/Library/Fonts/PingFang.ttc'
def probe(path):
    return json.loads(subprocess.check_output(['ffprobe','-v','error','-show_format','-show_streams','-of','json',str(path)]))
def duration(path):
    data=probe(path)
    if data['format'].get('duration'):return float(data['format']['duration'])
    # MediaRecorder's live WebM clusters can omit the duration header.
    raw=subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_packets','-show_entries','packet=pts_time,duration_time','-of','csv=p=0',str(path)],text=True)
    ends=[]
    for line in raw.splitlines():
        row=line.split(',')
        try:ends.append(float(row[0])+(float(row[1]) if len(row)>1 and row[1]!='N/A' else 1/30))
        except ValueError:pass
    if not ends:raise ValueError('No video packets: '+str(path))
    return max(ends)
report=json.loads((VIDEO/'desktop/report.json').read_text())['report']
by_name={r['name']:r for r in report}
plan=[]
def add(name,title,start=0,end=None):
    source=Path(by_name[name]['file']) if name in by_name else VIDEO/'mobile/mobile-turbo.webm'
    full=duration(source)
    start=max(0,start);end=min(full,end if end is not None else full)
    if end-start<.3:raise ValueError((name,start,end))
    plan.append({'name':name,'title':title,'source':str(source),'start':round(start,3),'duration':round(end-start,3)})
for sym,label in zip(['H1','H2','H3','H4','H5'],['禮帽彈起','棒棒糖回彈','水晶球旋動','鈴鐺擺動','香蕉展開']):
    r=by_name['symbol-'+sym]
    win=next(e for e in r['events'] if e['type']=='scatterWinsShow')['t']/1000
    tumble=next(e for e in r['events'] if e['type']=='tumbleRun')['t']/1000
    add('symbol-'+sym,'圖騰中獎｜'+label,win-1.2,tumble+1.9)
add('cascade-normal','一般速度｜完整連消與補位')
add('cascade-turbo','快轉｜圖騰、報獎框與消除同步')
add('watch-heavy','高倍數懷錶｜揭曉、結算與大獎')
fg=by_name['free-spins']['events']
intro=next(e for e in fg if e['type']=='freeSpinIntroShow')['t']/1000
second=next(e for e in fg if e['type']=='freeSpinCounterUpdate' and e.get('current')==2)['t']/1000
add('free-spins','免費遊戲｜進場與換角',max(0,intro-2.4),second+.8)
drops=[e for e in fg if e['type']=='hypnoWatchDrop' and e['t']/1000>second+1]
if drops:
    drop=drops[min(1,len(drops)-1)]['t']/1000
    after=next((e['t']/1000 for e in fg if e['type']=='freeSpinCounterUpdate' and e['t']/1000>drop),drop+12)
    old=next((e.get('mult') for e in reversed(fg) if e['type']=='hypnoThrow' and e['t']/1000<drop),0)
    new=next((e.get('mult') for e in fg if e['type']=='hypnoThrow' and e['t']/1000>drop),0)
    add('free-spins',f'免費遊戲｜TOTAL {old}x → {new}x',drop-1.0,after+.6)
outro=next(e for e in fg if e['type']=='freeSpinOutroShow')['t']/1000
add('free-spins','免費遊戲｜結算與返回主遊戲',outro-.5)
if (VIDEO/'mobile/mobile-turbo.webm').exists():
    add('mobile-turbo','手機直式｜快轉連消')

(VIDEO/'edit-plan.json').write_text(json.dumps({'speed':1,'original_audio':True,'segments':plan},ensure_ascii=False,indent=2)+'\n')
total=sum(c['duration'] for c in plan)
print('Editing',len(plan),'segments;',round(total,2),'seconds',flush=True)
for index,c in enumerate(plan):
    header=Image.new('RGBA',(1280,800),(0,0,0,0));d=ImageDraw.Draw(header)
    d.rectangle((0,0,1279,47),fill='#211829')
    d.rectangle((0,768,1279,799),fill='#211829')
    d.text((22,9),'催眠猴｜'+c['title'],font=ImageFont.truetype(FONT,23),fill='#f8e8c8')
    d.text((1088,12),f'{index+1:02d} / {len(plan):02d}',font=ImageFont.truetype(FONT,19),fill='#c9b5d5')
    d.text((22,773),os.environ.get('HYPNO_VIDEO_STATUS','開發示意版・遊戲原音・原速片段・角色細節仍待修'),font=ImageFont.truetype(FONT,17),fill='#cbbdd4')
    label=OUT/f'label-{index:02d}.png';header.save(label)
    output=OUT/f'clip-{index:02d}.mp4'
    fade=max(0,c['duration']-.12)
    filters=f"[0:v]scale=1152:720:force_original_aspect_ratio=decrease:flags=lanczos,pad=1280:800:(ow-iw)/2:48:color=0x18131d,setsar=1,fps=30,fade=t=in:st=0:d=0.12,fade=t=out:st={fade}:d=0.12[v];[v][1:v]overlay=0:0:format=auto,format=yuv420p[out]"
    cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-ss',str(c['start']),'-i',c['source'],'-loop','1','-i',str(label),'-filter_complex_threads','1','-filter_complex',filters,'-map','[out]','-map','0:a:0?', '-af',f'aresample=48000,afade=t=in:st=0:d=0.12,afade=t=out:st={fade}:d=0.12','-c:v','libx264','-preset','fast','-crf','20','-threads','2','-profile:v','high','-c:a','aac','-b:a','160k','-ac','2','-ar','48000','-t',str(c['duration']),'-movflags','+faststart',str(output)]
    subprocess.run(cmd,check=True)
    print(index+1,c['title'],c['duration'],'s',flush=True)
concat=OUT/'concat.txt'
concat.write_text(''.join("file '"+str(OUT/f'clip-{i:02d}.mp4')+"'\n" for i in range(len(plan))))
final=VIDEO/'催眠猴-PearlStorm動態示意.mp4'
subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','concat','-safe','0','-i',str(concat),'-c','copy','-movflags','+faststart',str(final)],check=True)
info=probe(final)
(VIDEO/'final-metadata.json').write_text(json.dumps(info,ensure_ascii=False,indent=2)+'\n')
print('FINAL',final,'bytes',final.stat().st_size,'seconds',info['format']['duration'],flush=True)
