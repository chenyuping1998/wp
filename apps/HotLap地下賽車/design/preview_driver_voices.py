"""Self-contained audition page for the final game-encoded lines."""
from base64 import b64encode
from html import escape
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
DEST = APP.parents[2] / "proposals/HotLap地下賽車/車手語音試聽.html"
LINES = [
    ("opening", "進場", "Ready for a hot lap?", "Wanna take a ride?"),
    ("pick", "選角", "Good choice, babe.", "I'm all yours."),
    ("cast", "出手", "Light it up!", "Hit the boost!"),
    ("moon", "紅燈鎖定", "Red hot!", "Locked in."),
    ("fg", "免費遊戲開始", "Let's turn up the heat!", "Let's make it wild!"),
    ("fgexit", "免費遊戲結束", "What a ride.", "Mmm, that was fun."),
    ("idle1", "待機 1", "Miss me already?", "Come a little closer."),
    ("idle2", "待機 2", "Like what you see?", "Still thinking about me?"),
    ("idle3", "待機 3", "Don't keep me waiting.", "I don't bite."),
    ("spin1", "轉動 1", "Catch me if you can!", "Think you can keep up?"),
    ("spin2", "轉動 2", "Keep up, babe.", "Hold on tight."),
    ("spin3", "轉動 3", "Faster!", "Here we go!"),
    ("inside1", "局中 1", "Mmm, nice.", "Oh, yes!"),
    ("inside2", "局中 2", "Oh, I like that.", "Smooth moves."),
    ("inside3", "局中 3", "Feel that rush?", "I like your style."),
    ("inside4", "局中 4", "You're on fire!", "That's my speed!"),
]

def button(role, cue, text):
    path = APP / "static/assets/audio/hotlap" / f"voice_{cue}_{role}.ogg"
    src = b64encode(path.read_bytes()).decode()
    return f'<button class="{role}" data-track="data:audio/ogg;base64,{src}" aria-label="{role} {cue}"><b>▶</b>{escape(text)}</button>'


page = """<!doctype html><html lang="zh-Hant"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>HOT LAP • 車手語音試聽</title>
<style>
body{margin:0;background:#101117;color:#f5f3ec;font:16px system-ui,sans-serif}
main{max-width:880px;margin:auto;padding:4vw}
h1{font:italic 900 clamp(38px,7vw,72px) Arial;margin:0;color:#ff8628;letter-spacing:-.06em}
h2{margin:4px 0 26px;font-size:20px}
section,header{display:grid;grid-template-columns:16% 1fr 1fr;gap:8px;align-items:center;margin-bottom:8px}
header{position:sticky;top:0;background:#101117;padding:12px 0;font:bold italic 22px Arial}
small{color:#afb3bf}button{border:1px solid #333743;font:500 clamp(13px,2vw,17px) system-ui,sans-serif;color:#f5f3ec;
background:#1c1f28;text-align:left;border-radius:8px;padding:13px;display:flex;align-items:center;min-height:56px;height:100%;cursor:pointer}
.roxy{--c:#ff923f}.jade{--c:#63cef7}b,span{color:var(--c);margin-right:12px}
button:hover,button:focus-visible,button.active{border-color:var(--c);background:#2c303a}
@media(max-width:560px){section,header{gap:4px}button{padding:8px}small{font-size:11px}b{margin-right:6px}}
</style>
<main><h1>HOT LAP</h1><h2>車手語音試聽　<small>點選台詞播放，再按一次停止</small></h2>
<header><small>時機</small><span class="roxy">ROXY</span><span class="jade">JADE</span></header>"""
for cue, label, roxy, jade in LINES:
    page += f'<section><small>{label}</small>{button("roxy",cue,roxy)}{button("jade",cue,jade)}</section>'
page += """</main><script>
const player=new Audio();
let current;
function clearTrack(){
  player.pause();
  if(current){current.classList.remove('active');current.firstChild.textContent='▶'}
  current=null;
}
player.onended=clearTrack;
document.addEventListener('click',event=>{
 const node=event.target.closest('button');
 if(!node)return;
 const same=current===node;
 clearTrack();
 if(same)return;
 current=node;
 node.classList.add('active');
 node.firstChild.textContent='■';
 player.src=node.dataset.track;
 player.play().catch(()=>{if(current===node)clearTrack()});
});
</script></html>"""
DEST.write_text(page, encoding="utf-8")
print(DEST.name, DEST.stat().st_size)
