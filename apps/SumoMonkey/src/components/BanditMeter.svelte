<script lang="ts" module>
	export type EmitterEventBanditMeter = {
		type: 'banditLevelUp';
		level: number;
		mult: number;
		spinsAdded: number;
		levelsGained?: number;
		opening?: boolean;
	};
</script>

<script lang="ts">
	import InkNumber from './InkNumber.svelte';
	import { onDestroy } from 'svelte';
	import { MainContainer } from 'components-layout';
	import { Container, Graphics, Rectangle, Sprite, Text } from 'pixi-svelte';
	import { CanvasTextMetrics, TextStyle, type Graphics as PixiGraphics } from 'pixi.js';
	import { getContext } from '../game/context';
	import { GAME_FONT, GAME_FONT_WEIGHT, NUMBER_FONT } from '../game/fonts';
	import { gameText } from '../game/i18nText';
	import { removedLabelAtLevel, removedLabelsAtLevel } from '../game/chefMeter';
	import BoardScrim from './BoardScrim.svelte';
	import v9Layout from '../game/sumoV9Layout.json';

	const context = getContext();
	const PAPER = 0xefeadc, INK = 0x282828, PINK = 0xc47d60, ORANGE = 0xc47d60;
	const LEAD = 320, STEP = 1850, CUT = 680, HOLD = 1050, OUT = 350;
	let active = $state(false), elapsed = $state(0), level = $state(0), spins = $state(0);
	let steps = $state<number[]>([]);
	let opening = $state(false);
	let raf = 0;
	let finish: (() => void) | undefined;
	const clamp = (v: number) => Math.max(0, Math.min(1, v));
	const back = (p: number) => 1 + 2.7 * (p - 1) ** 3 + 1.7 * (p - 1) ** 2;
	const layout = $derived(context.stateLayoutDerived.mainLayout());
	const W = $derived(Math.min(layout.width * .92, 870));
	// THE PAINTED DOSUKOI! BOARD (review 2026-11-23, "Low quality assets"; Stone picked option A): the cut-in was a
	// code-drawn white quadrilateral over a full-canvas dim while the painted board (sumoV9/dosukoi.webp, title brushed
	// into the art) sat unused since 11-19. Everything the cut-in says now goes into the board's paper well; only the
	// reels are dimmed (BoardScrim), so the side rikishi stays lit and throws the punch himself (Mascot: banditLevelUp
	// -> punch) — the cut-in's own copy of him would stand next to him, two of the same figure.
	const DK = v9Layout.dosukoi;
	const BODY_CY = (DK.body[1] + DK.body[3]) / 2;
	const cardW = $derived(Math.min(layout.width * .96, W * 1.1));
	const KK = $derived(cardW / DK.size[0]);
	const cardH = $derived(DK.size[1] * KK);
	const wl = $derived({ x0: (DK.well[0] - DK.size[0] / 2) * KK, x1: (DK.well[2] - DK.size[0] / 2) * KK, y0: (DK.well[1] - BODY_CY) * KK, y1: (DK.well[3] - BODY_CY) * KK });
	const wellW = $derived(wl.x1 - wl.x0);
	const wellH = $derived(wl.y1 - wl.y0);
	const wcx = $derived((wl.x0 + wl.x1) / 2);
	const wcy = $derived((wl.y0 + wl.y1) / 2);
	// the card being cut, at the left of the well
	const card = $derived(wellH * .74);
	const cutX = $derived(wl.x0 + wellW * .13);
	const textLeft = $derived(cutX + card * .62);
	const index = $derived(Math.min(steps.length - 1, Math.max(0, Math.floor((elapsed - LEAD) / STEP))));
	const phase = $derived(Math.max(0, elapsed - LEAD - index * STEP));
	const split = $derived(clamp((phase - CUT) / 560));
	const plate = $derived(clamp((phase - CUT - 420) / 320));
	const resultAt = $derived(LEAD + steps.length * STEP);
	const duration = $derived(resultAt + HOLD + OUT);
	const alpha = $derived(Math.min(clamp(elapsed / 150), 1 - clamp((elapsed - duration + OUT) / OUT)));
	const cutLabel = $derived(removedLabelAtLevel(steps[index] ?? level));
	const shake = $derived(phase >= CUT && phase < CUT + 180 ? Math.sin((phase - CUT) * .16) * 11 * (1 - (phase - CUT) / 180) : 0);
	const result = $derived(elapsed >= resultAt);
	const replacementLabel = $derived(`${removedLabelsAtLevel(level)} →`);
	const replacementStyle = $derived(new TextStyle({fontFamily:NUMBER_FONT,fontSize:wellH*.26,fill:PINK}));
	const replacementTextWidth = $derived(CanvasTextMetrics.measureText(replacementLabel,replacementStyle).width);
	const replacementRowWidth = $derived(replacementTextWidth + wellH*.08 + wellH*.4);
	// 11-24: the well's words are translated now and some run longer than the English (KIERROSTA, ВРАЩЕНИЙ,
	// WIĘCEJ MEDALIONÓW Z NAGRODĄ): shrink a line to its room instead of letting it cross the badge or the well
	const fitWidth = (text: string, size: number, room: number) =>
		Math.min(1, room / Math.max(1, CanvasTextMetrics.measureText(text, new TextStyle({ fontFamily: GAME_FONT, fontSize: size })).width));
	const rowReward = $derived(gameText('rowsChange', { from: Math.max(4, level + 4 - steps.length), to: Math.min(7, level + 4) }));
	const resultHeadline = $derived(opening ? gameText('plateUpgrade') : `+${spins} ${gameText('extraSpins')}`);
	const resultStatus = $derived(resultHeadline + (opening ? '' : ' · ' + rowReward));

	const drawCut = (g: PixiGraphics) => {
		g.clear();
		const p = clamp((phase - CUT + 130) / 240);
		if (phase < CUT - 130 || phase > CUT + 260) return;
		const x1 = cutX - card*.95, y1 = wcy + card*.62, x2 = x1 + card*1.9*p, y2 = y1 - card*1.24*p;
		g.moveTo(x1,y1).lineTo(x2,y2).stroke({width:card*.17,color:INK});
		g.moveTo(x1,y1).lineTo(x2,y2).stroke({width:card*.115,color:PINK});
		g.moveTo(x1,y1).lineTo(x2,y2).stroke({width:card*.03,color:PAPER});
	};
	const drawDebris = (g: PixiGraphics) => {
		g.clear();
		if (split <= 0 || split >= 1) return;
		for (let i = 0; i < 26; i++) {
			const a=i*2.399, r=split*card*(.53+(i%5)*.1);
			const x=cutX+Math.cos(a)*r, y=wcy+Math.sin(a)*r + split*split*card*.9;
			const s=(3+i%4)*Math.min(1,(1-split)*3);
			g.poly([x-s,y-s,x+s,y-s*.4,x+s*.5,y+s,x-s*.7,y+s*.4]).fill(i%3===0?PINK:PAPER).stroke({color:INK,width:1.5});
		}
	};
	const stop = () => { cancelAnimationFrame(raf); active = false; const done = finish; finish = undefined; done?.(); };
	onDestroy(stop);
	context.eventEmitter.subscribeOnMount({
		banditLevelUp: (event) => new Promise<void>((resolve) => {
			stop();
			level=event.level; spins=event.spinsAdded; opening=event.opening ?? false;
			const gained=Math.min(event.level,Math.max(1,event.levelsGained ?? 1));
			steps=Array.from({length:gained},(_,i)=>event.level-gained+i+1);
			elapsed=0; active=true; finish=resolve;
			let previous=performance.now();
			const windups=new Set<number>(), chops=new Set<number>();
			const tick=(now:number) => {
				elapsed+=Math.min(80,Math.max(0,now-previous)); previous=now;
				for (let i=0;i<steps.length;i++) {
					const local=elapsed-LEAD-i*STEP;
					if(local>=CUT-250&&!windups.has(i)){windups.add(i);context.eventEmitter.broadcast({type:'soundRikishiSlice'});}
					if(local>=CUT&&!chops.has(i)){
						chops.add(i);context.eventEmitter.broadcast({type:'soundRikishiChop'});
						context.eventEmitter.broadcast({type:'boardFrameImpact',strength:1.5});
					}
				}
				if(elapsed>=duration){stop();return;}
				raf=requestAnimationFrame(tick);
			};
			raf=requestAnimationFrame(tick);
		}),
	});
</script>

{#if active}
	<BoardScrim alpha={.6*alpha}/>
	<MainContainer>
		<Container x={layout.width/2+shake} y={layout.height*.45} {alpha}>
			<Sprite key="v9Dosukoi" anchor={{x:.5,y:BODY_CY/DK.size[1]}} width={cardW} height={cardH}/>
			<Container x={cutX} y={wcy} scale={.55+.45*back(clamp(phase/450))} visible={!result}>
				{#each [-1,1] as side (side)}
					<Container x={side*split*card*.7} y={side*split*card*.36} rotation={side*split*.6} alpha={1-split}>
						<Graphics isMask draw={(g)=>{g.clear();const s=card*.6;g.poly(side===-1?[-s,-s,s,-s,-s,s]:[s,-s,s,s,-s,s]).fill(0xffffff);}}/>
						<Sprite key="gbSymbolPaper" anchor={.5} width={card} height={card}/>
						<Text text={cutLabel} anchor={.5} style={{fontFamily:GAME_FONT,fontSize:card*.49,fontWeight:GAME_FONT_WEIGHT,fill:INK}}/>
					</Container>
				{/each}
				{#if plate>0}
					<Container scale={back(plate)*.9}>
						<Sprite key="gbP" anchor={.5} width={card*1.08} height={card*1.08}/>
					</Container>
				{/if}
			</Container>
			<Graphics draw={drawDebris}/>
			<Graphics draw={drawCut}/>
			{#if !result && plate>0}
				<Text text={`${cutLabel} → ${gameText('plateUpgrade')}`} anchor={{x:0,y:.5}} x={textLeft} y={wcy-wellH*.06} scale={Math.min(1,(wl.x1-wellW*.05-textLeft)/Math.max(1,CanvasTextMetrics.measureText(`${cutLabel} → ${gameText('plateUpgrade')}`,new TextStyle({fontFamily:GAME_FONT,fontSize:wellH*.2})).width))} style={{fontFamily:GAME_FONT,fontSize:wellH*.2,fontWeight:GAME_FONT_WEIGHT,fill:PINK}}/>
			{/if}
			{#if result}
				<!-- the outcome in the well: rows gained (or, opening, the upgrade) above, what turned into Medallions below -->
				<Text text={opening ? resultHeadline : rowReward} anchor={.5} x={wcx-wellW*(opening?0:.1)} y={wl.y0+wellH*.27} scale={(1+.14*(1-clamp((elapsed-resultAt)/240)))*fitWidth(opening ? resultHeadline : rowReward, wellH*.2, wellW*(opening?.86:.6))} style={{fontFamily:GAME_FONT,fontSize:wellH*.2,fontWeight:GAME_FONT_WEIGHT,fill:INK}}/>
				<Text text={replacementLabel} anchor={{x:0,y:.5}} x={wcx-wellW*(opening?0:.1)-replacementRowWidth/2} y={wl.y0+wellH*.62} style={replacementStyle}/>
				<Sprite key="gbP" anchor={.5} x={wcx-wellW*(opening?0:.1)+replacementRowWidth/2-wellH*.2} y={wl.y0+wellH*.62} width={wellH*.4} height={wellH*.4}/>
			{/if}
			{#if result && !opening}
				<Container x={wl.x1-wellW*.13} y={wcy-wellH*.04} rotation={-.07}>
					<Graphics draw={(g)=>{g.clear();g.circle(0,0,wellH*.46).fill(PINK).stroke({width:4,color:INK});}}/>
					<InkNumber text={`+${spins}`} fontSize={wellH*.32} role="count" y={-wellH*.08}/>
					<Text text={gameText('spinsBadge')} anchor={.5} y={wellH*.2} scale={fitWidth(gameText('spinsBadge'), wellH*.14, wellH*.72)} style={{fontFamily:GAME_FONT,fontSize:wellH*.14,fill:INK}}/>
				</Container>
			{/if}
			<Text text={gameText(opening ? 'firstSpin' : 'nextSpins')} scale={fitWidth(gameText(opening ? 'firstSpin' : 'nextSpins'), wellH*.1, wellW*(result&&!opening?.6:.86))} anchor={.5} x={wcx-(result&&!opening?wellW*.1:0)} y={wl.y1-wellH*.12} style={{fontFamily:GAME_FONT,fontSize:wellH*.1,fontWeight:GAME_FONT_WEIGHT,fill:INK}}/>
		</Container>
		{#if phase>=CUT && phase<CUT+75}<Rectangle width={layout.width} height={layout.height} backgroundColor={PAPER} alpha={.8*(1-(phase-CUT)/75)}/>{/if}
	</MainContainer>
{/if}
<div class="slice-status" role="status" aria-live="polite">{active ? (result ? resultStatus : phase < CUT ? `${gameText('chefSlice')} ${cutLabel}` : `${cutLabel} → ${gameText('plateUpgrade')}`) : ''}</div>
<style>.slice-status {position:fixed;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap;}</style>
