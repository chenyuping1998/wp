<script lang="ts">
	import { pearlRules } from '../../game/pearlRules';
	import { Popup } from 'components-shared';
	import { zIndex } from 'constants-shared/zIndex';
	import { stateModal, stateMetaDerived, stateBet, stateUrlDerived } from 'state-shared';
	import { stateBonus } from 'components-ui-html/src/stateBonus.svelte';
	import BetMenuAmountToggle from 'components-ui-html/src/components/BetMenuAmountToggle.svelte';
	import { getContextEventEmitter } from 'utils-event-emitter';
	import type { EmitterEventModal } from 'components-ui-html/src/types';
	import { numberToCurrencyString } from 'utils-shared/amount';
	import { base } from '$app/paths';
	import config from '../../game/config';
	import { BUY_MODE_NAME, buySpins, ANTE_ORDER, ANTE_NAME, anteDescription, rtpText, type BuyKey } from '../../game/betModeMeta';
	const galaValues=(config as unknown as {galaValues:number[]}).galaValues;
	// Fishnet Fatale: five shows, cheapest first (betModeMeta order; v2 12-14 added SHOWSTOPPER, house-rules A10).
	// Player-facing lines stay short; every number on the card is read from config.
	const SCENE:Record<BuyKey,string>={matinee:'dragonArt/buy_matinee.jpg',bonus:'dragonArt/buy_lateshow.jpg',super_bonus:'dragonArt/buy_headliner.jpg',gala:'dragonArt/buy_gala.jpg',revue:'dragonArt/buy_revue.jpg'};
	const SHOW_TAG:Record<BuyKey,string>={matinee:'THE EARLY SHOW',bonus:'THE MAIN EVENT',super_bonus:'TOP OF THE BILL',gala:'ONE NIGHT ONLY',revue:'EVERY STAR ON STAGE'};
	// the coral (top-tier) tickets: every chip ×10 or more
	const TOP:Record<BuyKey,boolean>={matinee:false,bonus:false,super_bonus:false,gala:true,revue:true};
	const LINE:Record<BuyKey,string>={
		matinee:'The shortest show. Chips on a winning spin add to the TOTAL, which stays for the whole feature.',
		bonus:'Chips on a winning spin add to the TOTAL, which stays for the whole feature.',
		super_bonus:'Chips land about twice as often. The TOTAL stays for the whole feature.',
		gala:`Every chip is ×${Math.min(...galaValues)} or more. The TOTAL stays for the whole feature.`,
		revue:`Chips land about twice as often and every one is ×${Math.min(...galaValues)} or more. The TOTAL stays for the whole feature.`,
	};
	const {eventEmitter}=getContextEventEmitter<EmitterEventModal>();
	const social=$derived(stateUrlDerived.social());
	const modes=$derived(stateMetaDerived.betModeMetaList().filter(mode=>mode.type==='buy'));
	const art=(file:string)=>`${base}/assets/sprites/${file}`;
	// 1,000x, not 1000x: the price multiple reads with a thousands comma like every amount on the card
	const fmtX=(n:number)=>n.toLocaleString('en-US');
	const affordable=(cost:number)=>stateBet.betAmount>0&&Math.round(stateBet.balanceAmount*1e6)>=Math.round(stateBet.betAmount*cost*1e6);
	// self-check 12-13: the length guess (--k) still let a 16-character social price (50,000,000.00 GC) run 30 px off
	// the PLAY button on the four-across 1440x900 cards. Measure it: a price that does not fit beside PLAY goes under it
	// (the whole button width), and only if it still does not fit does it shrink (--fit). Re-measured on resize / new price.
	// A show name that is wider than its card (MIDNIGHT GALA at 320 px wide: the last A sat on the card's border, 12-13
	// self-check) shrinks just enough to fit; every name that already fits keeps the size the layout gives it.
	const fitTitle=(node:HTMLElement)=>{
		const card=node.parentElement as HTMLElement;let lastWidth=-1,frame=0;
		const fit=()=>{
			node.style.removeProperty('font-size');
			if(node.scrollWidth<=node.clientWidth+1)return;
			const size=parseFloat(getComputedStyle(node).fontSize);
			node.style.setProperty('font-size',`${Math.max(10,Math.floor(size*(node.clientWidth-2)/node.scrollWidth*10)/10)}px`,'important');
		};
		const later=()=>{cancelAnimationFrame(frame);frame=requestAnimationFrame(fit);};
		const observer=new ResizeObserver(()=>{if(card.clientWidth!==lastWidth){lastWidth=card.clientWidth;later();}});
		observer.observe(card);document.fonts?.ready.then(later);
		return{destroy:()=>{observer.disconnect();cancelAnimationFrame(frame);}};
	};
	const fitPrice=(node:HTMLElement,_price:string)=>{
		const button=node.parentElement as HTMLElement;let lastWidth=-1,frame=0;
		const fit=()=>{
			button.classList.remove('stack');node.style.setProperty('--fit','1');
			if(node.scrollWidth<=node.clientWidth+1)return;
			button.classList.add('stack');
			const room=node.clientWidth,need=node.scrollWidth;
			if(room>0&&need>room+1)node.style.setProperty('--fit',String(Math.max(0.5,(room-2)/need)));
		};
		const later=()=>{cancelAnimationFrame(frame);frame=requestAnimationFrame(fit);};
		// width only: the font change alters the button height, which must not re-trigger the observer
		const observer=new ResizeObserver(()=>{if(button.clientWidth!==lastWidth){lastWidth=button.clientWidth;later();}});
		observer.observe(button);
		return{update:later,destroy:()=>{observer.disconnect();cancelAnimationFrame(frame);}};
	};
	// FRONT ROW (math mode `ante`) and VIP BOOTH (`ante_vip`): 'activate' modes — one stays on until it is turned off;
	// turning one on (through the confirm card) replaces the other, since the bet has one active mode.
	const antes=$derived(ANTE_ORDER.map(key=>({key,meta:stateMetaDerived.betModeMetaList().find(mode=>mode.mode===key.toUpperCase()&&mode.type==='activate')})).filter(a=>a.meta));
	const isOn=(key:string)=>stateBet.activeBetModeKey.toUpperCase()===key.toUpperCase();
	const toggleAnte=(key:string)=>{
		eventEmitter.broadcast({type:'soundPressGeneral'});
		if(isOn(key)){stateBet.activeBetModeKey='BASE';stateModal.modal=null;return;}
		stateBonus.selectedBetModeKey=key.toUpperCase();
		eventEmitter.broadcast({type:'buyBonusConfirm'});
	};
	const choose=(mode:string,cost:number)=>{
		if(!affordable(cost))return;
		stateBonus.selectedBetModeKey=mode;
		eventEmitter.broadcast({type:'soundPressGeneral'});
		eventEmitter.broadcast({type:'buyBonusConfirm'});
	};
</script>

{#if stateModal.modal?.name==='buyBonus'}
	<Popup zIndex={zIndex.modal} onclose={()=>stateModal.modal=null}>
		<div class="hm-feature">
			<header class="marquee">
				<div class="heading"><span class="eyebrow">FISHNET FATALE</span><h2>{social?'FEATURES':'BUY BONUS'}</h2><p>PICK YOUR SHOW</p></div>
				<!-- the amount never wraps (self-check 11-23 [219]); a long one shrinks so the -/+ stay inside on phones -->
				<div class="amount" style:--ka={Math.min(1,11/numberToCurrencyString(stateBet.betAmount).length)}><span>{social?'PLAY AMOUNT':'BET AMOUNT'}</span><BetMenuAmountToggle/></div>
			</header>
			<div class="tickets">
				{#each modes as mode (mode.mode)}
					{@const key=mode.mode.toLowerCase() as BuyKey}
					{@const cfg=config.betModes[key]}
					{@const values=TOP[key]?galaValues:pearlRules.values}
					{@const min=Math.min(...values)}
					{@const max=Math.max(...values)}
					{@const canBuy=affordable(mode.costMultiplier)}
					<!-- self-check 11-23 [219]: a long social price (200,000,000.00 GC) ran off the button at 400x225 and on
					     phones; the price shrinks with its length (12 characters keep the full size) -->
					{@const price=numberToCurrencyString(stateBet.betAmount*mode.costMultiplier)}
					<section class="ticket tier-{key}" class:super={TOP[key]}>
						<!-- each show has its own painted card (art batch 1 D / D2 buy-*: build_fishnet_art.py cards); the gala ticket wears coral (.super) -->
						<div class="scene" style:background-image={`url('${art(SCENE[key])}')`}>
							<div class="hero-pearl">{#if key==='super_bonus'||key==='revue'}<img class="twin" src={art(TOP[key]?'dragonArt/pearl_t3.webp':'dragonArt/pearl_t1.webp')} alt=""/>{/if}<img src={art(TOP[key]?'dragonArt/pearl_t3.webp':'dragonArt/pearl_t1.webp')} alt=""/><strong>×{min}</strong></div>
							<span class="show-tag">{SHOW_TAG[key]}</span>
							<div class="spin-stub"><strong>{buySpins(key)}</strong><span>FREE SPINS</span></div>
						</div>
						<div class="ticket-body">
							<h3 use:fitTitle>{BUY_MODE_NAME[key]}</h3>
							<div class="watch-range">CHIP VALUES <strong>×{min} – ×{max}</strong></div>
							<p>{LINE[key]}</p>
							<div class="ticket-divider"><span></span><b>{fmtX(mode.costMultiplier)}× {social?'AMOUNT':'BET'}</b><span></span></div>
							<button class="enter" disabled={!canBuy} onclick={()=>choose(mode.mode,mode.costMultiplier)}><span>{social?'PLAY':'BUY'}</span><strong style:--k={Math.min(1,12/price.length)} use:fitPrice={price}>{price}</strong></button>
							<div class="card-foot"><span>{rtpText(cfg.rtp)} RTP</span><span>{canBuy?'CONFIRM ON NEXT SCREEN':'INSUFFICIENT BALANCE'}</span></div>
						</div>
					</section>
				{/each}
			</div>
			{#if antes.length}
				<div class="extras">
					{#each antes as a (a.key)}
						{@const on=isOn(a.key)}
						<section class="extra" class:on>
							<div class="extra-text"><h3>{ANTE_NAME[a.key]}</h3><p>{anteDescription(a.key)}</p></div>
							<div class="extra-cost"><b>{a.meta?.costMultiplier}× {social?'AMOUNT':'BET'}</b><span>{rtpText(config.betModes[a.key].rtp)} RTP</span></div>
							<button class="extra-toggle" onclick={()=>toggleAnte(a.key)}>{on?'TURN OFF':'TURN ON'}</button>
						</section>
					{/each}
				</div>
			{/if}
			<footer>MAX WIN <strong>{config.betModes.base.max_win.toLocaleString('en-US')}×</strong><span>CHIPS MULTIPLY SYMBOL WINS</span></footer>
		</div>
	</Popup>
{/if}

<style>
	/* v2 (12-14): the two base-spin switches side by side, under the five tickets */
	.extras{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:0 26px 14px}
	.extra{display:grid;grid-template-columns:1fr auto auto;gap:16px;align-items:center;margin:0;padding:12px 16px;border:2px solid #8a98b0;border-radius:11px;background:#24305e;box-shadow:0 4px 0 #0b1020}
	.extra.on{border-color:#1fb5b0;background:#1d4a5c}
	.extra h3{margin:0;font:18px var(--gb-display-font);color:#e6cf9a}.extra p{margin:3px 0 0;font-size:12px}
	.extra-cost{display:flex;flex-direction:column;align-items:flex-end;font-size:11px}.extra-cost b{font:15px var(--gb-display-font)}
	.extra-toggle{min-width:118px;padding:10px 14px;border:2px solid #0e1530;border-radius:9px;background:#1fb5b0;color:#1b2546;font:14px var(--gb-display-font);cursor:pointer}
	.extra.on .extra-toggle{background:#e8654a}
	@media (max-width:640px){.extras{grid-template-columns:1fr}.extra{grid-template-columns:1fr;text-align:center}.extra-cost{align-items:center}}
	.hm-feature{--ink:#f8f6f2;--gold:#c9d1d8;width:min(1080px,calc(100vw - 44px));max-height:calc(100dvh - 62px);overflow:auto;box-sizing:border-box;border:3px solid var(--gold);border-radius:18px;background:#1b2546;color:var(--ink);box-shadow:0 8px 0 #0b1020;font-family:var(--gb-body-font);position:relative;z-index:100}
	.marquee{position:relative;display:flex;align-items:center;justify-content:space-between;gap:20px;padding:20px 30px 16px;background:#0e1530;border-bottom:4px solid var(--gold);color:#f8f6f2}
	.heading .eyebrow{font:11px var(--gb-display-font);letter-spacing:.18em}.heading h2{margin:3px 0;color:#e6cf9a!important;font-size:30px!important;line-height:1}.heading p{margin:5px 0 0;font-size:10px;letter-spacing:.18em}
	.amount{display:flex;flex-direction:column;gap:5px;align-items:center;font-size:10px;letter-spacing:.1em;padding:9px 14px;border:1px solid #8a98b0;border-radius:9px;background:#0b1020}
	.amount :global(.amount){font:calc(20px * var(--ka,1)) var(--gb-display-font);letter-spacing:0;white-space:nowrap}.amount :global(.toggle-wrap){gap:10px}
	.tickets{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:14px;padding:18px 20px 14px}.ticket{min-width:0;border:2px solid #8a98b0;border-radius:11px;background:#24305e;overflow:hidden;box-shadow:0 4px 0 #0b1020}.ticket.super{border-color:#f2785c;box-shadow:0 4px 0 #6e2a1e}
	.scene{height:185px;background-size:cover;background-position:center 24%;position:relative;overflow:hidden;border-bottom:3px solid #c9d1d8;background-color:#2a3768}
	.scene:before{content:'';position:absolute;inset:0;background:#1c2d4b;opacity:.12}.super .scene:before{opacity:.2}
	.scene.card-super{background-position:center 20%}.spotlight{position:absolute;left:2%;top:-5%;width:70%;height:130%;background:#eafffb;opacity:.22;clip-path:polygon(42% 0,58% 0,100% 100%,0 100%)}
	.assistant{position:absolute;height:178px;width:auto;right:5%;bottom:2px;filter:drop-shadow(3px 3px 0 #16302d55)}
	.hero-pearl{position:absolute;left:10%;top:22px;width:133px;height:133px;animation:pearl-bob 4s ease-in-out infinite}.hero-pearl img{width:100%;height:100%;object-fit:contain}.hero-pearl img.twin{position:absolute;left:52%;top:-14%;width:74%;height:74%}.hero-pearl strong{position:absolute;left:0;right:0;top:58.6%;transform:translateY(-50%);text-align:center;font:30px/1 var(--gb-display-font);color:#1b2546;-webkit-text-stroke:5px #f8f6f2;paint-order:stroke fill}
	.super .hero-pearl{animation-delay:-1.3s}.show-tag{position:absolute;top:10px;left:10px;font:9px var(--gb-display-font);letter-spacing:.1em;color:#f8f6f2;background:#0e1530;padding:5px 9px;border-radius:4px}.super .show-tag{background:#c8553c}
	.spin-stub{position:absolute;left:9px;bottom:9px;display:flex;align-items:center;gap:6px;background:#e6cf9a;color:#1b2546;border:2px solid #8a6a2e;border-radius:6px;padding:3px 9px;box-shadow:2px 2px 0 #16302d55}.spin-stub strong{font:28px var(--gb-display-font)}.spin-stub span{font:9px var(--gb-display-font);max-width:38px;line-height:1.4}
	.ticket-body{padding:15px 19px 10px}.ticket h3{color:#e6cf9a!important;font-size:22px!important;line-height:1.15;margin:0 0 8px;text-align:center}.super h3{color:#f58a6e!important}
	.watch-range{display:flex;align-items:center;justify-content:space-between;gap:8px;padding:8px 10px;background:#1b2546;border-radius:5px;font-size:10px;font-weight:bold}.watch-range strong{font:17px var(--gb-display-font);white-space:nowrap}
	.formula{display:flex;align-items:center;justify-content:center;gap:8px;margin:13px 0 9px}.formula span,.formula b{display:grid;place-items:center;min-width:42px;height:31px;background:#2a3768;border:1px solid #8a98b0;border-radius:6px;font:18px var(--gb-display-font)}.formula b{background:#1fb5b0;color:#1b2546;border-color:#0e1530}.super .formula b{background:#e8654a;border-color:#7a2f22}.formula i{font-size:13px;font-style:normal;color:#b8c4dc}
	.ticket p{font-size:12px;line-height:1.5;text-align:center;margin:0 0 12px;min-height:36px}.ticket-divider{display:flex;align-items:center;gap:8px;margin:10px -19px 12px;padding:8px 19px;border-top:1px dashed #4a5a8a;border-bottom:1px dashed #4a5a8a;font-size:11px}.ticket-divider span{flex:1;border-top:1px solid #3a4a7a}.ticket-divider b{white-space:nowrap}
	.enter{width:100%;border:2px solid #0e1530;border-radius:8px;background:#1fb5b0;color:#1b2546;padding:9px 12px;cursor:pointer;box-shadow:0 3px 0 #0b1020;display:flex;align-items:center;justify-content:space-between;gap:10px;transition:background .15s,transform .15s;font-family:var(--gb-display-font)}.enter span{font-size:12px}.enter strong{font-size:calc(21px * var(--k,1) * var(--fit,1));white-space:nowrap;font-weight:400;min-width:0}.super .enter{background:#e8654a;border-color:#7a2f22;box-shadow:0 3px 0 #7a2f22}.enter:hover:enabled{background:#3fd0ca}.super .enter:hover:enabled{background:#f58a6e}.enter:active:enabled{transform:translateY(2px);box-shadow:none}.enter:global(.stack){flex-direction:column;gap:2px}.enter:global(.stack) strong{align-self:stretch;text-align:center}.enter:disabled{background:#4a5068;color:#9aa0b4;border-color:#3a3f55;box-shadow:0 3px 0 #3a3f55;cursor:default}
	.card-foot{display:flex;justify-content:space-between;gap:8px;margin-top:9px;font-size:8px;font-weight:bold;letter-spacing:.03em;color:#b8c4dc}.hm-feature footer{padding:0 26px 15px;display:flex;gap:7px;align-items:center;font-size:10px}.hm-feature footer strong{font:15px var(--gb-display-font)}.hm-feature footer span{margin-left:auto;font-size:8px;letter-spacing:.06em}
	/* the tickets: equal height, the BUY rows line up even when a name wraps */
	.ticket{display:flex;flex-direction:column}.ticket-body{flex:1;display:flex;flex-direction:column}.ticket-body p{flex:1}.ticket h3{font-size:clamp(16px,2.1vw,20px)!important;white-space:nowrap}
	@keyframes pearl-bob{0%,100%{transform:translateY(-3px)}50%{transform:translateY(3px)}}
	@media(max-width:600px){.hm-feature{width:calc(100vw - 30px);max-height:calc(100dvh - 55px)}.marquee{padding:23px 14px 13px;gap:10px}.heading h2{font-size:24px!important}.heading .eyebrow{font-size:9px}.heading p{font-size:8px}.amount{padding:6px;letter-spacing:0}.amount :global(.amount){font-size:calc(16px * var(--ka,1))}.amount :global(.toggle-wrap){gap:4px}.tickets{grid-template-columns:1fr;padding:15px;gap:17px}.scene{height:160px}.assistant{height:155px;right:8%}.hero-pearl{left:12%;top:16px;width:116px;height:116px}.ticket-body{padding:13px 17px 11px}.ticket h3{font-size:21px!important}.ticket-divider{margin-left:-17px;margin-right:-17px;padding-left:17px;padding-right:17px}.hm-feature footer{padding:0 15px 14px;flex-wrap:wrap}.hm-feature footer span{width:100%;margin:0}.card-foot{font-size:9px}}
	@media(max-height:500px) and (min-width:601px){.marquee{padding-top:17px;padding-bottom:9px}.heading h2{font-size:22px!important}.tickets{padding:12px;gap:12px}.scene{height:90px}.assistant{height:88px;bottom:0}.hero-pearl{height:83px;width:83px;top:3px}.hero-pearl strong{font-size:23px}.spin-stub strong{font-size:20px}.ticket-body{padding:9px 12px}.ticket h3{font-size:17px!important}.formula{margin:7px 0}.ticket p{font-size:11px;margin-bottom:6px}.ticket-divider{margin:6px -12px;padding:5px 12px}.enter{padding:6px 9px}.enter strong{font-size:calc(17px * var(--k,1) * var(--fit,1))}.card-foot{font-size:7px}.hm-feature footer{padding-bottom:9px}}
	@media(prefers-reduced-motion:reduce){.hero-pearl{animation:none}}
	@media(max-height:420px){.hm-feature{max-height:calc(100dvh - 40px)}.marquee{padding:9px 12px;gap:8px}.heading .eyebrow,.heading p{display:none}.heading h2{font-size:18px!important}.amount{padding:3px 5px;gap:1px;font-size:8px}.amount :global(.amount){font-size:calc(14px * var(--ka,1))}.tickets{grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;padding:8px}.scene,.formula,.ticket p,.watch-range,.ticket-divider,.card-foot{display:none}.ticket-body{padding:8px}.ticket h3{font-size:13px!important;margin-bottom:6px}.enter{flex-direction:column;gap:3px;padding:5px}.enter span{font-size:9px}.enter strong{font-size:calc(15px * var(--k,1) * var(--fit,1))}.hm-feature footer{padding:0 10px 7px;font-size:9px}.hm-feature footer strong{font-size:11px}.hm-feature footer span{display:none}}
	/* Fishnet Fatale: five tickets (Delft had two; v2 12-14 added the fifth). D9: every BUY above the panel's visible
	   bottom at 1000x452, 1440x900 and on phones; landscape keeps one row of five, phones go two by two with the top
	   show (SHOWSTOPPER) across the full width. These come last so they win. */
	@media(max-height:620px) and (min-width:601px){
		.marquee{padding:8px 16px 6px}.heading .eyebrow,.heading p{display:none}.heading h2{font-size:20px!important}
		.amount{padding:3px 8px;gap:2px;font-size:9px}.amount :global(.amount){font-size:calc(15px * var(--ka,1))}
		.tickets{grid-template-columns:repeat(5,minmax(0,1fr));gap:10px;padding:8px 12px}
		.scene{height:64px}.hero-pearl{width:58px;height:58px;top:3px;left:6%}.hero-pearl strong{font-size:16px}.show-tag{display:none}
		.spin-stub{left:auto;right:6px;bottom:6px;padding:1px 6px}.spin-stub strong{font-size:15px}
		.ticket-body{padding:6px 9px}.ticket h3{font-size:15px!important;margin-bottom:4px}.watch-range{padding:3px 6px;font-size:9px}
		.watch-range strong{font-size:12px}.ticket p{display:none}.ticket-divider{margin:4px -9px;padding:2px 9px}
		.enter{padding:4px 8px}.enter strong{font-size:calc(14px * var(--k,1) * var(--fit,1))}.card-foot{margin-top:3px;font-size:7px}
		.extras{margin:0 12px 6px;gap:8px}.extra{padding:5px 12px;gap:10px}.extra p{display:none}.extra h3{font-size:14px}.extra-toggle{padding:5px 10px;min-width:96px;font-size:12px}
		.hm-feature footer{padding:0 12px 6px;font-size:9px}.hm-feature footer span{display:none}
	}
	@media(max-height:420px) and (min-width:601px){.scene{height:46px}.hero-pearl{width:42px;height:42px}.card-foot{display:none}.watch-range{display:none}}
	@media(max-width:600px){
		.tickets{grid-template-columns:repeat(2,minmax(0,1fr));gap:9px;padding:10px}.tickets .ticket:last-child:nth-child(odd){grid-column:1/-1}
		.scene{height:62px}.assistant{display:none}.hero-pearl{width:52px;height:52px;top:5px;left:6%}.hero-pearl strong{font-size:16px}.show-tag{display:none}
		.spin-stub{left:auto;right:5px;bottom:5px;padding:1px 6px}.spin-stub strong{font-size:15px}
		.ticket-body{padding:7px 9px}.ticket h3{font-size:15px!important;margin-bottom:5px}.watch-range{padding:3px 6px;font-size:8px}.watch-range strong{font-size:11px}
		.ticket p{display:none}.ticket-divider{margin:5px -9px;padding:3px 9px}.enter{padding:5px 7px}.enter span{font-size:10px}.enter strong{font-size:calc(14px * var(--k,1) * var(--fit,1))}
		.card-foot{font-size:7px}
		.marquee{padding:14px 12px 10px}.heading h2{font-size:21px!important;white-space:nowrap}.heading p{display:none}
		/* v2 (12-14): five BUYs and both switches above the panel's visible bottom at 390x844 (D9). The fifth show
		   lies across the full width with its picture on the left, and the two switches sit side by side. */
		.tickets .ticket:last-child:nth-child(odd){flex-direction:row}
		.tickets .ticket:last-child:nth-child(odd) .scene{flex:none;width:40%;height:auto;border-bottom:0;border-right:3px solid #c9d1d8}
		.tickets .ticket:last-child:nth-child(odd) .hero-pearl{top:10px}
		.extras{grid-template-columns:1fr 1fr;gap:8px;margin:0 10px 10px}.extra{grid-template-columns:1fr;text-align:center;gap:4px;padding:6px 8px}.extra p{display:none}
		.extra h3{font-size:14px}.extra-cost{flex-direction:row;justify-content:center;align-items:baseline;gap:6px;font-size:9px}.extra-cost b{font-size:12px}.extra-toggle{min-width:0;padding:6px 9px;font-size:11px}
	}
</style>
