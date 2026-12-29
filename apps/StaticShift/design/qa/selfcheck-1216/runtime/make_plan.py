#!/usr/bin/env python3
"""12-16 Static Shift front v31 runtime self-check plans for pkg_audit.mjs (upload/StaticShift/frontend).
Adapted from new-games/fishnet-fatale/qa/1213-selfcheck/runtime/make_plan.py. Static's bar is clicked by the fractions
in design/ui_shots.json (1440x900, 1000x452, 390x844); other sizes use the Shift shortcuts (B buy, I rules, P pay
table, A autoplay, arrow up/down stake). Books: dist/staticshift-playtest/stub-data.js (the published books, math v3
only re-weighted the lookup tables).
  python3 make_plan.py  ->  plan_<group>.json, then  node pkg_audit.mjs --plan plan_<group>.json --out out_<group>"""
import json
from pathlib import Path

HERE = Path(__file__).parent

SCROLL = ("(()=>{const vis=e=>{const r=e.getBoundingClientRect();return r.width>0&&r.top<innerHeight&&r.bottom>0};"
          "const c=[...document.querySelectorAll('*')].filter(e=>vis(e)&&e.scrollHeight>e.clientHeight+4&&/(auto|scroll)/.test(getComputedStyle(e).overflowY));"
          "if(!c.length)return {none:true};const e=c.sort((a,b)=>b.clientHeight*b.clientWidth-a.clientHeight*a.clientWidth)[0];"
          "const b=e.scrollTop;e.scrollTop+=e.clientHeight*0.85;return {top:Math.round(e.scrollTop),max:e.scrollHeight-e.clientHeight,moved:Math.round(e.scrollTop-b)}})()")
PAGE_STILL = "({ok: scrollY===0 && document.scrollingElement.scrollHeight<=innerHeight+1, scrollY, sh: document.scrollingElement.scrollHeight, ih: innerHeight})"
REQS = "(()=>{const r=window.__stub.requests;const p=r.filter(x=>x.path==='/wallet/play');return {plays:p.filter(x=>!x.ipb).length,ipb:p.filter(x=>x.ipb).length,endRounds:r.filter(x=>x.path==='/wallet/end-round').length,amounts:p.map(x=>x.amount+(x.ipb?'!':'')+':'+x.mode).slice(-8),balance:window.__stub.stats().balance}})()"


def expect(js):
    """an eval that records ok:false when the condition fails (the harness lists those)"""
    return f"(()=>{{const r={REQS};return Object.assign(r,{{ok:!!({js})}})}})()"


# books (BASE unless named)
FS_BOOK = 24776      # FS trigger, 94.9x, 88 events
BIG_BOOK = 97154     # 61.3x without FS (big-win banner)
MAX_BOOK = 1875      # 10,000x wincap (FS)
ZERO_BOOK = 164      # 0x
COLLECT_BOOK = 671   # collect twice (value-carrying symbols)
BONUS_BOOK = 23745   # BONUS 0.7x, 40 events (short)
SUPER_BOOK = 34485   # SUPERBONUS 1.9x, 45 events (short)

BAR = {
    "1440x900": dict(buy=[0.083, 0.433], confirm=[0.3, 0.79], menu=[0.118, 0.904], rules=[0.144, 0.563],
                     paytable=[0.161, 0.622], settings=[0.16, 0.68], auto=[0.889, 0.867], bet=[0.66, 0.904]),
    "1000x452": dict(buy=[0.21, 0.416], confirm=[0.25, 0.73], menu=[0.186, 0.894], rules=[0.213, 0.515],
                     paytable=[0.225, 0.582], settings=[0.225, 0.646], auto=[0.815, 0.852], bet=[0.628, 0.894]),
    "390x844": dict(buy=[0.115, 0.859], confirm=[0.5, 0.718], menu=[0.077, 0.955], rules=[0.18, 0.697],
                    paytable=[0.23, 0.744], settings=[0.23, 0.791], auto=[0.8, 0.861], bet=[0.82, 0.957]),
}
CONTROLS_TAB = "(()=>{const b=[...document.querySelectorAll('button,[role=tab]')].find(e=>/^\\s*CONTROLS\\s*$/i.test(e.textContent||''));if(b)b.click();return {ok:!!b}})()"
ADVANCED = "(()=>{const b=[...document.querySelectorAll('button,[role=button],summary,label')].find(e=>/advanced/i.test(e.textContent||''));if(b)b.click();return {found:!!b}})()"


def audited(name, social=True, center=True, overflow=True, still=False):
    s = {"name": name, "scan": social, "center": center, "overflow": overflow, "text": True}
    if still:
        s["eval"] = PAGE_STILL
    return s


def scroll_scans(tag, n, social=True):
    return [{"eval": SCROLL, "wait": 450, "scan": social, "overflow": True, "name": f"{tag}_s{k}", "shot": k % 3 == 0}
            for k in range(1, n + 1)]


def bar_walk(size, social=True):
    c = BAR[size]
    return [
        {"click": c["buy"], "wait": 1800, **audited("buy", social, still=True)},
        *scroll_scans("buy", 4, social),
        {"click": c["confirm"], "wait": 1800, **audited("buyconfirm", social),
         "eval": expect("r.plays===0&&r.ipb===0")},
        {"key": "Escape", "wait": 1000}, {"key": "Escape", "wait": 1200}, {"key": "Escape", "wait": 300},
        {"click": c["bet"], "wait": 1500, **audited("betmenu", social, still=True)},
        {"key": "Escape", "wait": 1000},
        {"click": c["auto"], "wait": 1500, **audited("auto", social, still=True)},
        {"eval": ADVANCED, "wait": 900, **audited("auto_adv", social)},
        {"wait": 200, "name": "auto_noplay", "eval": expect("r.plays===0"), "shot": False},
        {"key": "Escape", "wait": 1000},
        {"click": c["menu"], "wait": 1500, **audited("menu", social)},
        {"click": c["rules"], "wait": 2000, **audited("rules", social, still=True)},
        *scroll_scans("rules", 18, social),
        {"eval": CONTROLS_TAB, "wait": 1200, **audited("rules_controls", social)},
        *scroll_scans("controls", 6, social),
        {"key": "Escape", "wait": 1200},
        {"click": c["menu"], "wait": 1500},
        {"click": c["paytable"], "wait": 2000, **audited("paytable", social, still=True)},
        *scroll_scans("paytable", 10, social),
        {"key": "Escape", "wait": 1200},
        {"click": c["menu"], "wait": 1500},
        {"click": c["settings"], "wait": 1800, **audited("settings", social, still=True)},
        {"key": "Escape", "wait": 1200, **audited("closed", social)},
    ]


def CONT(name):
    # 12-16 rerun: the FG intro card, the FG total and the big-win plate all wait for "PRESS ANYWHERE TO CONTINUE";
    # click that text only when it is on screen (an idle board is never clicked, so no extra bet)
    return {"clickText": "press anywhere|appuyez", "name": name, "wait": 400}


def play(book, n, every=2500, shot_every=3, tag="r", social=True):
    # no clicks on the board while a round plays: an idle click could place another bet
    out = [{"eval": f"(()=>{{window.__stub.force({book});return {{ok:true}}}})()", "wait": 300},
           {"key": "Space", "wait": 1500}]
    for k in range(n):
        out.append({"wait": every, "scan": social, "overflow": True, "center": k % 4 == 0,
                    "name": f"{tag}{k:02d}", "shot": k % shot_every == 0})
        if k % 2 == 1:
            out.append(CONT(f"{tag}_c{k:02d}"))
    return out


DISMISS = {"click": [0.5, 0.5], "wait": 4500}
SOCIAL_Q = "currency=XGC&social=true&lang=en&qa_ladder=long&bal=200000000&qa_def=1000000"

INJECT_PIXI = ("(()=>{const app=globalThis.__PIXI_APP__;if(!app)return {ok:false,why:'no __PIXI_APP__'};let T=null;"
               "const walk=o=>{if(!T&&typeof o.text==='string'&&o.constructor&&o.constructor.name!=='Object')T=o.constructor;for(const c of o.children||[])walk(c)};"
               "walk(app.stage);const t=new T({text:'a pay-anywhere slot',style:{fontSize:30,fill:0xffffff}});t.label='qa-inject';t.x=200;t.y=200;"
               "app.stage.addChild(t);window.__qaT=t;return {ok:true,cls:T.name}})()")
REMOVE_PIXI = "(()=>{window.__qaT.destroy();return {ok:true}})()"
INJECT_DOM = "(()=>{const d=document.createElement('div');d.id='qa-dom';d.textContent='Total bet 1.00';d.style.cssText='position:fixed;left:20px;top:20px;color:#fff;font-size:20px;z-index:99999';document.body.appendChild(d);return {ok:true}})()"
REMOVE_DOM = "(()=>{document.getElementById('qa-dom').remove();return {ok:true}})()"

social = {"pages": [
    {"name": "reverse", "size": "1440x900", "query": "currency=XGC&social=true&lang=en", "steps": [
        {**DISMISS, "name": "r0_clean", "scan": True},
        {"eval": INJECT_PIXI, "wait": 400, "name": "r1_pixi_injected", "scan": True},
        {"eval": REMOVE_PIXI, "wait": 400, "name": "r2_pixi_removed", "scan": True},
        {"eval": INJECT_DOM, "wait": 400, "name": "r3_dom_injected", "scan": True},
        {"eval": REMOVE_DOM, "wait": 400, "name": "r4_dom_removed", "scan": True},
    ]},
    *[{"name": f"social_{sz.replace('x', '')}", "size": sz, "query": SOCIAL_Q,
       "steps": [{"wait": 200, **audited("intro")}, {**DISMISS, **audited("base")}] + bar_walk(sz)}
      for sz in ("1440x900", "390x844", "1000x452")],
    # the operator says social casino, the URL carries no ?social
    {"name": "juris_social_1440", "size": "1440x900", "query": "currency=XSC&lang=en&jurisdictionSocial=true",
     "steps": [{"wait": 200, **audited("intro")}, {**DISMISS, **audited("base")}] + bar_walk("1440x900")[:3]},
    *[{"name": f"lowbal_{sz.replace('x', '')}", "size": sz, "query": "currency=XGC&social=true&lang=en&bal=0.5", "steps": [
        DISMISS,
        {"key": "Space", "wait": 2500, **audited("notice"), "eval": expect("r.plays===0&&r.ipb===0")},
        {"key": "B", "shift": True, "wait": 1800, **audited("buy_lowbal")},
    ]} for sz in ("1440x900", "390x844")],
    {"name": "social_rounds_1440", "size": "1440x900", "query": "currency=XGC&social=true&lang=en", "steps":
        [{**DISMISS, "name": "base", "scan": True}]
        + play(FS_BOOK, 48, tag="fs") + [{"wait": 6000}] + play(BIG_BOOK, 10, tag="big") + [{"wait": 4000}]
        + play(MAX_BOOK, 80, tag="max") + [{"wait": 4000}] + play(COLLECT_BOOK, 8, shot_every=1, tag="col")},
    {"name": "social_rounds_390", "size": "390x844", "query": "currency=XGC&social=true&lang=en", "steps":
        [{**DISMISS, "name": "base", "scan": True}] + play(FS_BOOK, 48, tag="fs") + [{"wait": 4000}] + play(BIG_BOOK, 10, tag="big")},
]}

REPLAY = "replay=true&game=static-shift&version=31&mode={mode}&event={event}&amount={amount}&currency={cur}&lang={lang}{social}"


def replay_page(name, size, mode, event, amount, cur, lang="en", social=False, n=30, again=True):
    q = REPLAY.format(mode=mode, event=event, amount=amount, cur=cur, lang=lang, social="&social=true" if social else "")
    steps = [CONT("intro"), {"wait": 3000, "name": "card_present", "eval": "({ok: !!document.querySelector('.replay-start')})"},
             {"wait": 300, **audited("card", social=social, still=True)},
             {"tap": ".replay-start", "wait": 2500, "eval": "({ok: !document.querySelector('.replay-start'), reqs: window.__stub && window.__stub.requests.map(r=>r.path)})", "name": "started"}]
    for k in range(n):
        steps.append({"wait": 2500, "scan": social, "overflow": k % 3 == 0, "name": f"p{k:02d}", "shot": k % 5 == 0})
        if k % 2 == 1:
            steps.append(CONT(f"p_c{k:02d}"))
    steps += [CONT("end_c1"), {"wait": 1500}, CONT("end_c2")]
    steps.append({"wait": 4000, **audited("end", social=social),
                  "eval": "(()=>{const r=window.__stub.requests;return {ok:!r.some(x=>/^\\/wallet\\//.test(x.path)),paths:r.map(x=>x.path)}})()"})
    if not again:
        return {"name": name, "size": size, "query": q, "steps": steps}
    spin = {"1440x900": [0.8125, 0.906], "400x225": [0.8125, 0.876]}[size]
    steps.append({"click": spin, "wait": 2500, "name": "again", "shot": True,
                  "eval": "(()=>{const r=window.__stub.requests;return {ok:!r.some(x=>/^\\/wallet\\//.test(x.path)),paths:r.map(x=>x.path)}})()"})
    steps.append({"wait": 2500, "name": "again2", "shot": True})
    return {"name": name, "size": size, "query": q, "steps": steps}


replay = {"pages": [
    replay_page("replay_social_super_1440", "1440x900", "superbonus", SUPER_BOOK, 1000000, "XGC", social=True, n=40),
    replay_page("replay_social_bonus_400", "400x225", "bonus", BONUS_BOOK, 1000000, "XSC", social=True, n=40),
    replay_page("replay_social_base_1440", "1440x900", "base", BIG_BOOK, 1000000, "XSC", social=True, n=12),
    *[replay_page(f"replay_eur_{m}_{sz.replace('x', '')}", sz, m, ev, 5000000, "EUR", n=n)
      for m, ev, n in (("base", BIG_BOOK, 12), ("bonus", BONUS_BOOK, 40), ("superbonus", SUPER_BOOK, 40))
      for sz in ("1440x900", "400x225")],
    replay_page("replay_fr_noamount_1440", "1440x900", "bonus", BONUS_BOOK, "", "EUR", lang="fr", n=6),
    *[{"name": f"replay_bad_{lang}_{sz.replace('x', '')}{'_social' if soc else ''}", "size": sz,
       "query": REPLAY.format(mode="bonus", event=1, amount=1000000, cur="XGC" if soc else "USD", lang=lang, social="&social=true" if soc else "")
                + "&rgs_url=example.com&sessionID=playtest&qa_nostub=1",
       "loadWait": 16000,
       "steps": [{"wait": 500, **audited("card", social=soc)},
                 {"click": [0.5, 0.5], "wait": 1500, **audited("after_click", social=soc)}]}
      for lang, sz, soc in (("en", "1440x900", False), ("de", "1440x900", False), ("en", "400x225", True))],
]}

ERR_PATCH = ("(()=>{const f=window.fetch;window.fetch=function(i,o){const u=typeof i==='string'?i:(i&&i.url)||'';"
             "if(/\\/wallet\\/play/.test(u))return Promise.resolve(new Response(JSON.stringify({error:'%s',message:'%s'}),{status:400,headers:{'content-type':'application/json'}}));"
             "return f.apply(this,arguments)};return {ok:true}})()")
FORCE = "(()=>{window.__stub.force(%d);return {ok:true}})()"
BET_SHOWN = ("(()=>{const app=globalThis.__PIXI_APP__;const t=[];const shown=o=>{for(let n=o;n;n=n.parent)if(!n.visible||n.alpha<=0.01)return false;return true};"
             "const w=o=>{if(typeof o.text==='string'&&shown(o)&&/\\d/.test(o.text))t.push(o.text.trim());for(const c of o.children||[])w(c)};w(app.stage);return {texts:[...new Set(t)].slice(0,40)}})()")
errors = {"pages": [
    *[{"name": f"err274_{sz.replace('x', '')}", "size": sz, "query": "rgs_url=example.com&sessionID=playtest&currency=USD&lang=en&qa_nostub=1",
       "loadWait": 16000, "steps": [{"wait": 300, **audited("error", social=False)},
                                     {"key": "Space", "wait": 1500, "name": "after_space", "text": True},
                                     {"click": [0.5, 0.5], "wait": 1500, "name": "after_click", "text": True}]}
      for sz in ("1440x900", "390x844")],
    *[{"name": f"play_{code}_{sz.replace('x', '')}", "size": sz, "query": "currency=USD&lang=en", "steps": [
        DISMISS,
        {"eval": ERR_PATCH % (code, msg), "wait": 200},
        {"key": "Space", "wait": 3500, **audited("error", social=False)}]}
      for code, msg in (("ERR_VAL", "Invalid request"), ("ERR_GEN", "General server error")) for sz in ("1440x900", "390x844")],
    # [221] a 0x round sends no end-round, a winning one sends exactly one
    {"name": "endround_1440", "size": "1440x900", "query": "currency=USD&lang=en", "steps": [
        DISMISS,
        {"eval": FORCE % ZERO_BOOK, "wait": 200}, {"key": "Space", "wait": 9000, "name": "zero1", "eval": expect("r.plays===1&&r.endRounds===0")},
        {"eval": FORCE % ZERO_BOOK, "wait": 200}, {"key": "Space", "wait": 9000, "name": "zero2", "eval": expect("r.plays===2&&r.endRounds===0")},
        {"eval": FORCE % BIG_BOOK, "wait": 200}, {"key": "Space", "wait": 30000, "name": "win", "eval": expect("r.plays===3&&r.endRounds===1")},
    ]},
    # [222] space held with 2.5 to play at 1.00: must stop with a notice, never send a refused play
    *[{"name": f"hold222_{sz.replace('x', '')}", "size": sz, "query": "currency=USD&lang=en&bal=2.5", "steps": [
        DISMISS,
        {"hold": 24000, "wait": 6000, **audited("after_hold", social=False), "eval": expect("r.ipb===0")},
        {"key": "Space", "wait": 2500, **audited("after_press", social=False), "eval": expect("r.ipb===0")},
        {"key": "A", "shift": True, "wait": 1500, **audited("auto_lowbal", social=False)},
        {"key": "Escape", "wait": 800},
        {"key": "B", "shift": True, "wait": 1800, **audited("buy_lowbal", social=False)},
    ]} for sz in ("1440x900", "390x844")],
    # [187] an active round in authenticate: resumes it and keeps its stake (5.00, the default is 1.00)
    *[{"name": f"resume187_{mode}_{sz.replace('x', '')}", "size": sz,
       "query": f"currency=USD&lang=en&qa_resume={mode}&qa_book={book}&qa_ramt=5", "loadWait": 16000, "steps": [
        {"wait": 300, "name": "loaded", "text": True},
        {"click": [0.5, 0.5], "wait": wait, "name": "resumed", "eval": BET_SHOWN},
        {"wait": 3000, "name": "after", "eval": BET_SHOWN},
        {"key": "Space", "wait": 4000, "name": "next_bet", "eval": expect("r.amounts.length>0&&r.amounts[r.amounts.length-1].startsWith('5000000:')")},
    ]} for mode, book, wait, sz in (("BASE", BIG_BOOK, 30000, "1440x900"), ("BONUS", BONUS_BOOK, 110000, "1440x900"), ("BASE", BIG_BOOK, 30000, "390x844"))],
    # [242] a short ladder 1.00-2.00 with default 1.50: opens on 1.50, steps only within, stops at both ends
    *[{"name": f"ladder242_{sz.replace('x', '')}", "size": sz, "query": "currency=USD&lang=en&shortLadder=1", "steps": [
        {**DISMISS, "name": "base", "eval": BET_SHOWN},
        *[{"key": "ArrowUp", "shift": True, "wait": 700} for _ in range(5)],
        {"wait": 600, "name": "top", "eval": BET_SHOWN},
        {"key": "Space", "wait": 6000, "name": "bet_top", "eval": expect("r.amounts.slice(-1)[0].startsWith('2000000:')")},
        *[{"key": "ArrowDown", "shift": True, "wait": 700} for _ in range(6)],
        {"wait": 600, "name": "bottom", "eval": BET_SHOWN},
        {"key": "Space", "wait": 6000, "name": "bet_bottom", "eval": expect("r.amounts.slice(-1)[0].startsWith('1000000:')")},
        {"click": BAR[sz]["bet"], "wait": 1500, **audited("betmenu", social=False)},
    ]} for sz in ("1440x900", "390x844")],
    # [228] space bets once, page does not scroll; [104] autoplay press alone sends nothing
    {"name": "space228_1440", "size": "1440x900", "query": "currency=USD&lang=en", "steps": [
        DISMISS,
        {"eval": FORCE % ZERO_BOOK, "wait": 200},
        {"key": "Space", "wait": 7000, "name": "space", "eval": expect("r.plays===1&&scrollY===0")},
        {"click": BAR["1440x900"]["auto"], "wait": 1500, "name": "auto_open", "eval": expect("r.plays===1")},
        {"key": "Escape", "wait": 800},
        {"key": "B", "shift": True, "wait": 1800, "name": "buy_open", "eval": expect("r.plays===1")},
    ]},
]}

LONG = "currency={cur}&lang=en&qa_ladder=long&bal=200000000&qa_def=1000000"
PIXI_BOUNDS = ("(()=>{const app=globalThis.__PIXI_APP__;if(!app)return {ok:false,why:'no app'};const S=app.screen;const out=[];"
               "const vis=o=>{for(let n=o;n;n=n.parent)if(!n.visible||n.alpha<=0.01)return false;return true};"
               "const walk=o=>{if(!o.visible)return;if((o.eventMode==='static'||o.eventMode==='dynamic')&&vis(o)){const b=o.getBounds();"
               "if(b.width>2&&b.height>2&&(b.x<-1||b.y<-1||b.x+b.width>S.width+1||b.y+b.height>S.height+1))out.push({label:o.label||o.constructor.name,b:[b.x,b.y,b.x+b.width,b.y+b.height].map(Math.round)})}"
               "for(const c of o.children||[])walk(c)};walk(app.stage);return {ok:out.length===0,screen:[S.width,S.height],out:out.slice(0,10)}})()")
sizes = {"pages": [
    *[{"name": f"long_{cur}_{sz.replace('x', '')}", "size": sz, "query": LONG.format(cur=cur), "steps": [
        {"wait": 200, **audited("intro", social=False, still=True)},
        {**DISMISS, **audited("base", social=False, still=True)},
        {"eval": PIXI_BOUNDS, "wait": 100, "name": "base_bounds", "shot": False},
        {"key": "B", "shift": True, "wait": 1800, **audited("buy", social=False, still=True)},
        {"key": "Escape", "wait": 1200},
        {"key": "A", "shift": True, "wait": 1500, **audited("auto", social=False, still=True)},
        {"key": "Escape", "wait": 1000},
        *play(BIG_BOOK, 9, tag="win", social=False),
        {"wait": 3000, **audited("afterwin", social=False)},
    ]} for cur, sz in (("MXN", "1024x576"), ("MXN", "400x225"), ("MXN", "800x450"), ("MXN", "425x812"),
                       ("CAD", "1024x576"), ("JPY", "400x225"), ("EUR", "425x812"), ("USD", "1440x900"))],
    *[{"name": f"rules_{lang}_{sz.replace('x', '')}", "size": sz, "query": f"currency=USD&lang={lang}", "steps": [
        {**DISMISS, "name": "base", "text": True},
        {"key": "I", "shift": True, "wait": 1800, **audited("rules", social=False, still=True)},
        *scroll_scans("rules", 24, social=False),
        {"key": "Escape", "wait": 1200},
        {"key": "P", "shift": True, "wait": 1800, **audited("paytable", social=False, still=True)},
        *scroll_scans("paytable", 10, social=False),
    ]} for lang, sz in (("en", "1440x900"), ("zz", "1024x576"), ("de", "400x225"), ("ar", "400x225"), ("ja", "425x812"), ("ru", "320x568"))],
]}

# 12-16 the static half's "needs a runtime" list (STATIC_REPORT.md): the buy confirm + Shift+up path, buy cards greying
# at 149.99, Space with a panel open, the keyboard inside a replay, odd replay amounts, the error card under Shift+I,
# and an audio probe (an analyser spliced in front of every AudioDestinationNode before the page's own scripts run)
AUDIO_PROBE = r"""(()=>{const P=AudioNode.prototype,orig=P.connect;const an=new WeakMap();window.__an=[];
P.connect=function(dst,...r){if(typeof AudioDestinationNode!=='undefined'&&dst instanceof AudioDestinationNode){const ctx=dst.context;let a=an.get(ctx);
if(!a){a=ctx.createAnalyser();a.fftSize=2048;orig.call(a,dst);an.set(ctx,a);window.__an.push(a);}return orig.call(this,a,...r);}return orig.call(this,dst,...r);};
window.__rms=(ms)=>new Promise(res=>{let peak=0,sum=0,n=0;const t0=performance.now();const buf=new Float32Array(2048);
const tick=()=>{for(const a of window.__an){a.getFloatTimeDomainData(buf);let s=0;for(const v of buf)s+=v*v;const r=Math.sqrt(s/buf.length);peak=Math.max(peak,r);sum+=r;n++;}
if(performance.now()-t0<ms)setTimeout(tick,40);else res({ctxs:window.__an.length,states:window.__an.map(a=>a.context.state),peak:+peak.toFixed(5),mean:n?+(sum/n).toFixed(5):0});};tick();});})();"""


def rms(name, cond=None, ms=2500):
    js = (f"(async()=>{{const r=await window.__rms({ms});r.ok=!!({cond});return r}})()" if cond
          else f"(async()=>window.__rms({ms}))()")
    return {"wait": 300, "name": name, "eval": js, "shot": False}


CARDS = "(()=>[...document.querySelectorAll('.card')].map(c=>({tag:(c.querySelector('.tag')||{}).textContent,buy:(c.querySelector('.buy')||{}).textContent,disabled:!!(c.querySelector('.buy')||{}).disabled})))()"
PICK_FS = "(()=>{const c=[...document.querySelectorAll('.card')].find(c=>!/super/i.test(c.textContent));if(!c)return {ok:false,why:'no card'};const b=c.querySelector('.buy');b.click();return {ok:!b.disabled,text:b.textContent.trim()}})()"
PICK_SUPER = "(()=>{const c=[...document.querySelectorAll('.card')].find(c=>/super/i.test(c.textContent));if(!c)return {ok:false,why:'no card'};const b=c.querySelector('.buy');b.click();return {ok:!b.disabled,text:b.textContent.trim()}})()"
CARDS_EXPECT = "(()=>{const c=[...document.querySelectorAll('.card')].map(c=>({sup:/super/i.test(c.textContent),dis:!!c.querySelector('.buy').disabled}));const fs=c.find(x=>!x.sup),su=c.find(x=>x.sup);return {cards:c,ok:%s}})()"
STEP_MENU = "(()=>{const b=document.querySelector('.modal [data-test=%s-button], [data-test=%s-button]');if(!b)return {ok:false,why:'no %s'};b.click();return {ok:true,disabled:b.disabled}})()"


def buy_confirm_page(name, bal, pick, keys, expect_js):
    return {"name": name, "size": "1440x900", "query": f"currency=USD&lang=en&bal={bal}", "steps": [
        DISMISS,
        {"click": BAR["1440x900"]["buy"], "wait": 1800, "name": "buy", "eval": CARDS},
        {"eval": pick, "wait": 1800, "name": "confirm", "text": True},
        *[{"key": k, "shift": True, "wait": 900} for k in keys],
        {"wait": 300, "name": "confirm_after_keys", "text": True, "eval": BET_SHOWN},
        {"tap": "[data-test=confirm-button]", "wait": 4000, "name": "pressed", "text": True, "eval": expect(expect_js)},
        {"wait": 6000, "name": "later", "text": True, "eval": REQS},
    ]}


extra = {"pages": [
    # [222] the reported path: bal 120 at 1.00, FREE SPINS (100x) card, Shift+up in the confirm, CONFIRM
    buy_confirm_page("b222_up_fs", 120, PICK_FS, ["ArrowUp"], "r.ipb===0&&!r.amounts.some(a=>/^2000000:/.test(a))"),
    buy_confirm_page("b222_up_super", 150, PICK_SUPER, ["ArrowUp"], "r.ipb===0&&!r.amounts.some(a=>/^2000000:/.test(a))"),
    # control: Shift+down in the confirm, the buy goes out at the lower stake (shows what CONFIRM bets after a key)
    buy_confirm_page("b222_down_fs", 120, PICK_FS, ["ArrowDown"], "r.ipb===0"),
    # cards grey at 149.99 (SUPER 150x out of reach, FREE SPINS fine), + to 2.00 greys both, - back restores
    {"name": "b222_cards_14999", "size": "1440x900", "query": "currency=USD&lang=en&bal=149.99", "steps": [
        DISMISS,
        {"click": BAR["1440x900"]["buy"], "wait": 1800, "name": "at100", "eval": CARDS_EXPECT % "fs&&su&&!fs.dis&&su.dis"},
        {"eval": STEP_MENU % ("up", "up", "up"), "wait": 1200, "name": "up_click", "shot": False},
        {"wait": 300, "name": "at200", "eval": CARDS_EXPECT % "fs&&su&&fs.dis&&su.dis"},
        {"eval": STEP_MENU % ("down", "down", "down"), "wait": 1200, "name": "down_click", "shot": False},
        {"wait": 300, "name": "back100", "eval": CARDS_EXPECT % "fs&&su&&!fs.dis&&su.dis"},
    ]},
    # zero balance: Space, Shift+A panel START, Shift+B cards all grey; no play leaves
    {"name": "b222_zero", "size": "1440x900", "query": "currency=USD&lang=en&bal=0", "steps": [
        DISMISS,
        {"key": "Space", "wait": 2500, **audited("space", social=False), "eval": expect("r.plays===0&&r.ipb===0")},
        {"key": "A", "shift": True, "wait": 1500, "name": "auto", "text": True},
        {"tapText": "^start", "wait": 2500, **audited("auto_start", social=False), "eval": expect("r.plays===0&&r.ipb===0")},
        {"key": "Escape", "wait": 800},
        {"key": "B", "shift": True, "wait": 1800, "name": "buy", "eval": CARDS_EXPECT % "c.length>0&&c.every(x=>x.dis)"},
    ]},
    # [228] Space with a panel open bets nothing and scrolls nothing
    {"name": "s228_panels", "size": "1440x900", "query": "currency=USD&lang=en", "steps": [
        DISMISS,
        {"click": BAR["1440x900"]["bet"], "wait": 1500, "name": "betmenu"},
        {"key": "Space", "wait": 2500, "name": "betmenu_space", "eval": expect("r.plays===0&&scrollY===0")},
        {"key": "Escape", "wait": 1000},
        {"key": "B", "shift": True, "wait": 1800, "name": "buy"},
        {"key": "Space", "wait": 2500, "name": "buy_space", "eval": expect("r.plays===0&&scrollY===0")},
        {"key": "Escape", "wait": 1000},
        {"key": "I", "shift": True, "wait": 1800, "name": "rules"},
        {"key": "Space", "wait": 2500, "name": "rules_space", "eval": expect("r.plays===0&&scrollY===0")},
        {"key": "Escape", "wait": 1000},
        {"key": "A", "shift": True, "wait": 1500, "name": "auto"},
        {"key": "Space", "wait": 2500, "name": "auto_space", "eval": expect("r.plays===0&&scrollY===0")},
    ]},
    # [274] the error card stays under Shift+I / Escape / clicks and no RGS answers
    {"name": "e274_keys", "size": "1440x900", "query": "rgs_url=example.com&sessionID=x&currency=USD&lang=en&qa_nostub=1",
     "loadWait": 16000, "steps": [
        {"wait": 300, "name": "error", "text": True},
        {"key": "I", "shift": True, "wait": 1800, "name": "shiftI", "text": True},
        {"key": "Escape", "wait": 1200, "name": "escape", "text": True},
        {"key": "Space", "wait": 1500, "name": "space", "text": True},
        {"click": [0.5, 0.5], "wait": 1500, "name": "click", "text": True},
    ]},
    # [171]/[188] the keyboard inside a replay after it ends: no /wallet/ request, social words still clean
    {**replay_page("r171_keys_social_1440", "1440x900", "bonus", BONUS_BOOK, 1000000, "XSC", social=True, n=36, again=False),
     "extra_tail": True},
    # [172] odd amounts on the replay card
    *[replay_page(f"r172_amount_{tag}", "1440x900", "bonus", BONUS_BOOK, amt, cur, lang=lang, n=2)
      for tag, amt, cur, lang in (("neg", "-1", "USD", "en"), ("abc", "abc", "USD", "en"), ("fr5", "5000000", "EUR", "fr"))],
    # [107] master volume 0 silences everything (base, spin, big win, FG); and A1: base music after FG ends
    {"name": "a107_mute", "size": "1440x900", "query": "currency=USD&lang=en", "init": AUDIO_PROBE, "steps": [
        DISMISS,
        rms("on_idle", "r.ctxs>0&&r.peak>0.0005"),
        {"key": "S", "shift": True, "wait": 1500},
        rms("muted_idle", "r.peak<0.0005"),
        {"eval": FORCE % BIG_BOOK, "wait": 200}, {"key": "Space", "wait": 500},
        rms("muted_spin", "r.peak<0.0005", 4000),
        rms("muted_bigwin", "r.peak<0.0005", 8000),
        {"wait": 8000},
        {"eval": FORCE % FS_BOOK, "wait": 200}, {"key": "Space", "wait": 500},
        *[x for k in range(24) for x in (rms(f"muted_fs{k:02d}", "r.peak<0.0005", 4000), CONT(f"mfs_c{k:02d}"))],
        {"wait": 300, "name": "muted_end", "shot": True},
    ]},
    {"name": "a1_music_after_fg", "size": "1440x900", "query": "currency=USD&lang=en", "init": AUDIO_PROBE, "steps": [
        DISMISS,
        rms("before_fg", "r.ctxs>0&&r.peak>0.0005", 4000),
        {"eval": FORCE % FS_BOOK, "wait": 200}, {"key": "Space", "wait": 500},
        *[x for k in range(30) for x in (rms(f"fs{k:02d}", None, 4000), CONT(f"fs_c{k:02d}"))],
        CONT("end_c1"), {"wait": 2000}, CONT("end_c2"), {"wait": 3000},
        {"wait": 300, "name": "after_fg_shot", "shot": True},
        rms("after_fg_1", "r.peak>0.0005", 4000),
        {"wait": 6000},
        rms("after_fg_2", "r.peak>0.0005", 4000),
        {"wait": 300, "name": "after_fg_shot2", "shot": True},
        # one more base round with a win: the base bed should be audible under it
        {"eval": FORCE % BIG_BOOK, "wait": 200}, {"key": "Space", "wait": 500},
        rms("base_spin_after_fg", "r.peak>0.0005", 4000),
        CONT("bw_c"), {"wait": 6000}, CONT("bw_c2"), {"wait": 3000},
        rms("after_fg_3", "r.peak>0.0005", 4000),
    ]},
]}
# the replay keyboard page: after the round ends press the shortcuts and hold Space, then count requests
for pg in extra["pages"]:
    if pg.pop("extra_tail", False):
        pg["steps"] += [
            {"key": "B", "shift": True, "wait": 1500, "name": "kB", "scan": True, "text": True},
            {"key": "Escape", "wait": 800},
            {"key": "F", "shift": True, "wait": 1500, "name": "kF", "scan": True},
            {"key": "Escape", "wait": 800},
            {"key": "A", "shift": True, "wait": 1500, "name": "kA", "scan": True, "text": True},
            {"tapText": "^start", "wait": 1500, "name": "kA_start"},
            {"key": "Escape", "wait": 800},
            {"key": "ArrowUp", "shift": True, "wait": 800},
            {"hold": 3000, "wait": 3000, "name": "kSpace", "scan": True,
             "eval": "(()=>{const r=window.__stub.requests;return {ok:!r.some(x=>/^\\/wallet\\//.test(x.path)),paths:r.map(x=>x.path)}})()"},
        ]

BUYVIS = ("(()=>{const m=document.querySelector('.menu');const b=[...document.querySelectorAll('.buy')].map(e=>{const r=e.getBoundingClientRect();"
          "return [Math.round(r.top),Math.round(r.bottom)]});return {scrollH:m&&m.scrollHeight,clientH:m&&m.clientHeight,scrollTop:m&&Math.round(m.scrollTop),"
          "buys:b,ih:innerHeight,ok:b.length>0&&b.every(([t,bt])=>t>=0&&bt<=innerHeight)}})()")
# [193]/[195] the buy menu where its BUY buttons start below the fold: can they be scrolled to?
buy_scroll = [{"name": f"buy_scroll_{sz.replace('x', '')}", "size": sz, "query": "currency=MXN&lang=en&qa_ladder=long&bal=200000000&qa_def=1000000", "steps": [
    CONT("intro"), {"wait": 3500},
    {"key": "B", "shift": True, "wait": 2000, "name": "open", "shot": True, "eval": BUYVIS},
    *[{"wheel": [0.5, 0.6, 300], "wait": 700, "name": f"w{k}", "shot": True, "eval": BUYVIS} for k in range(1, 7)],
]} for sz in ("1024x576", "400x225", "320x568")]

rerun = {"pages": buy_scroll + [pg for pg in replay["pages"] if not pg["name"].startswith("replay_bad")]
         + [pg for pg in social["pages"] if pg["name"].startswith("social_rounds")]
         + [pg for pg in extra["pages"] if pg["name"].startswith(("r171", "r172", "a107", "a1_"))]}

# 12-17: long_JPY_400225 stayed on the intro card (the centre click came before it was ready); same page, CONT instead
import copy
_jpy = copy.deepcopy(next(pg for pg in sizes["pages"] if pg["name"] == "long_JPY_400225"))
_jpy["steps"] = [CONT("intro_c"), {"wait": 3500}] + [{k: v for k, v in st.items() if k != "click"} if st.get("name") == "base" else st
                                                   for st in _jpy["steps"] if st != DISMISS]
rerun3 = {"pages": [_jpy]}

# 12-17: the bet bar is canvas, so no DOM check covers it; reshoot both long-amount 400x225 pages at AUDIT_DPR=3 to read the first glyph
_mxn = copy.deepcopy(next(pg for pg in sizes["pages"] if pg["name"] == "long_MXN_400225"))
_mxn["steps"] = [CONT("intro_c"), {"wait": 3500}] + [{k: v for k, v in st.items() if k != "click"} if st.get("name") == "base" else st
                                                   for st in _mxn["steps"] if st != DISMISS]
rerun4 = {"pages": [copy.deepcopy(_jpy), _mxn]}

rerun2 = {"pages": [pg for pg in replay["pages"] + extra["pages"] if pg["name"] in ("replay_fr_noamount_1440", "r172_amount_fr5", "r171_keys_social_1440")]}

# 12-17 after the [222]/[171] fix (Stone 「先修兩項快捷鍵」): the same pages, now expecting the keys to be inert,
# plus the price line on the confirm and the idle-board shortcuts still working (regression)
PRICE = "(()=>{const e=document.querySelector('[data-test=confirm-price]');return {price:e&&e.textContent.trim(),ok:!!e&&e.textContent.trim()==='%s'}})()"
PANELS = ("(()=>{const vis=e=>!!e&&!!(e.offsetParent||e.getClientRects().length);const buy=vis(document.querySelector('.menu'));"
          "const auto=[...document.querySelectorAll('button')].some(b=>/start auto/i.test(b.textContent)&&vis(b));"
          "return {buy,auto,ok:%s}})()")
fix = []
for name, bal, pick, key, price, want in (
        ("b222_up_fs", 120, PICK_FS, "ArrowUp", "$100.00", "/^1000000:bonus$/i"),
        ("b222_up_super", 150, PICK_SUPER, "ArrowUp", "$150.00", "/^1000000:superbonus$/i"),
        ("b222_down_fs", 120, PICK_FS, "ArrowDown", "$100.00", "/^1000000:bonus$/i")):
    pg = buy_confirm_page(f"fix_{name}", bal, pick, [key],
                          f"r.ipb===0&&r.amounts.length===1&&{want}.test(r.amounts[0])")
    pg["steps"].insert(3, {"wait": 200, "name": "price_before_key", "shot": False, "eval": PRICE % price})
    pg["steps"].insert(5, {"wait": 200, "name": "price_after_key", "shot": False, "eval": PRICE % price})
    fix.append(pg)
_r171 = copy.deepcopy(next(pg for pg in rerun2["pages"] if pg["name"] == "r171_keys_social_1440"))
_r171["name"] = "fix_r171_keys_social_1440"
for st in _r171["steps"]:
    if st.get("name") in ("kB", "kF", "kA"):
        st["eval"] = PANELS % "!buy&&!auto"
fix.append(_r171)
fix.append({"name": "fix_keys_idle_1440", "size": "1440x900", "query": "currency=USD&lang=en", "steps": [
    DISMISS,
    {"wait": 200, "name": "bet0", "shot": False, "eval": BET_SHOWN},
    {"key": "ArrowUp", "shift": True, "wait": 900, "name": "up", "eval": BET_SHOWN},
    {"key": "ArrowDown", "shift": True, "wait": 900, "name": "down", "eval": BET_SHOWN},
    {"key": "B", "shift": True, "wait": 1800, "name": "b_open", "eval": PANELS % "buy"},
    {"key": "ArrowUp", "shift": True, "wait": 900, "name": "up_in_menu", "eval": BET_SHOWN},
    {"key": "B", "shift": True, "wait": 1500, "name": "b_close", "eval": PANELS % "!buy"},
    {"key": "A", "shift": True, "wait": 1500, "name": "a_open", "eval": PANELS % "auto"},
    {"key": "Escape", "wait": 900},
    {"key": "I", "shift": True, "wait": 1800, "name": "rules_open", "text": True},
    {"key": "I", "shift": True, "wait": 1500, "name": "rules_close"},
    {"key": "Space", "wait": 4000, "name": "space_plays", "eval": expect("r.plays===1&&r.ipb===0")},
]})
fix1217 = {"pages": fix}
CONFIRM_VIS = ("(()=>{const b=document.querySelector('[data-test=confirm-button]');const p=document.querySelector('[data-test=confirm-price]');"
               "if(!b)return {ok:false,why:'no confirm'};const r=b.getBoundingClientRect(),q=p&&p.getBoundingClientRect();"
               "return {btn:[Math.round(r.top),Math.round(r.bottom)],price:q&&[Math.round(q.top),Math.round(q.bottom)],ih:innerHeight,"
               "ok:r.top>=0&&r.bottom<=innerHeight&&!!q&&q.top>=0&&q.bottom<=innerHeight}})()")
fix_small = {"pages": [{"name": f"fix_confirm_{sz.replace('x', '')}", "size": sz,
                        "query": "currency=MXN&lang=en&qa_ladder=long&bal=200000000&qa_def=1000000", "steps": [
    CONT("intro"), {"wait": 3500},
    {"key": "B", "shift": True, "wait": 2000, "name": "open", "shot": False},
    {"eval": PICK_SUPER, "wait": 1800, "name": "pick", "shot": False},
    {"wait": 300, "name": "confirm", "eval": CONFIRM_VIS, "overflow": True, "center": True},
]} for sz in ("400x225", "1024x576", "320x568")]}

# 12-17 advisor: the full-price guard must not block the base spins that follow a buy (the mode stays BONUS until a
# bet path resets it), plus the v31 pages that pass through the changed files, plus a social scan of the new price line
AFTER = ("(()=>{const r=%s;r.notice=/insufficient/i.test(document.body.innerText);r.ok=!!(%%s)&&!r.notice;return r})()" % REQS)
_zero = copy.deepcopy(next(pg for pg in extra["pages"] if pg["name"] == "b222_zero"))
_zero["name"] = "fix_b222_zero"
_zi = next(i for i, st in enumerate(_zero["steps"]) if st.get("name") == "space")
_zero["steps"].insert(_zi + 1, {"key": "Escape", "wait": 800})  # v32: the notice now holds the bet keys until closed
fix_reg = {"pages": [
    {"name": "fix_buy_then_base", "size": "1440x900", "query": "currency=USD&lang=en&bal=120", "steps": [
        DISMISS,
        {"eval": FORCE % BONUS_BOOK, "wait": 200, "shot": False},
        {"click": BAR["1440x900"]["buy"], "wait": 1800, "name": "buy", "shot": False},
        {"eval": PICK_FS, "wait": 1800, "name": "pick", "shot": False},
        {"tap": "[data-test=confirm-button]", "wait": 3000, "name": "bought", "eval": REQS},
        *[x for k in range(14) for x in ({"wait": 2500}, CONT(f"fs_c{k:02d}"))],
        {"wait": 3000, "name": "after_buy", "eval": AFTER % "r.plays===1"},
        {"eval": FORCE % ZERO_BOOK, "wait": 200, "shot": False},
        {"key": "Space", "wait": 5000, "name": "tap_after_buy", "eval": AFTER % "r.plays===2&&/:BASE$/.test(r.amounts[1])"},
        {"hold": 3000, "wait": 6000, "name": "hold_after_buy", "eval": AFTER % "r.plays>=3&&r.amounts.slice(1).every(a=>/:BASE$/.test(a))"},
    ]},
    {"name": "fix_confirm_social_1440", "size": "1440x900", "query": SOCIAL_Q, "steps": [
        CONT("intro"), {"wait": 3500},
        {"key": "B", "shift": True, "wait": 2000, "name": "open", **audited("menu")},
        {"eval": PICK_FS, "wait": 1800, "name": "pick", "shot": False},
        {"wait": 300, **audited("confirm"), "eval": CONFIRM_VIS},
    ]},
    *[copy.deepcopy(pg) for pg in errors["pages"] if pg["name"] in ("hold222_1440900", "hold222_390844", "space228_1440")],
    *[copy.deepcopy(pg) for pg in extra["pages"] if pg["name"] in ("b222_cards_14999", "s228_panels")],
    _zero,
]}

for name, plan in (("fix_reg", fix_reg), ("fix_small", fix_small), ("fix1217", fix1217), ("rerun4", rerun4), ("rerun3", rerun3), ("rerun2", rerun2), ("rerun", rerun), ("social", social), ("replay", replay), ("errors", errors), ("sizes", sizes), ("extra", extra)):
    (HERE / f"plan_{name}.json").write_text(json.dumps(plan, indent=1))
    print(name, len(plan["pages"]), "pages")
