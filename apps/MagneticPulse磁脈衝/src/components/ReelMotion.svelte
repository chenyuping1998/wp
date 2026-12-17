<script lang="ts">
	import { onMount, type Snippet } from 'svelte';
	import { BlurFilter, type Graphics as PixiGraphics } from 'pixi.js';
	import { Container, Graphics, getContextApp } from 'pixi-svelte';
	import { getContextBoard } from 'components-shared';
	import { stateGame } from '../game/stateGame.svelte';
	import { BOARD_SIZES, SYMBOL_SIZE } from '../game/constants';
	import { createColumnBlur } from '../game/reelMotion';
	import { clamp01 } from '../game/symbolMotion';

	// One directional filter per moving column (GoBananeon's reel blur, measured for a tumbling board): the faster
	// its symbols fall, the longer the vertical smear; it is gone the moment they settle. A winning symbol is not
	// moving, so it measures nothing and stays sharp.
	const props: { reelIndex: number; children: Snippet } = $props();
	const reel = $derived(stateGame.board[props.reelIndex]);
	const app = getContextApp();
	const board = getContextBoard();
	const filter = new BlurFilter({ strengthX: 0, strengthY: 0, quality: 2, kernelSize: 9 });
	const filters = [filter];
	const blur = createColumnBlur(SYMBOL_SIZE);
	let enabled = $state(false);
	type Guide={y:number;power:number;warm:boolean;contact:number;waiting:number};
	let guide = $state.raw<Guide>();
	onMount(() => {
		if(board.animate)return ()=>filter.destroy();
		const ticker = app.stateApp.pixiApplication?.ticker;
		const reduced = matchMedia('(prefers-reduced-motion: reduce)');
		let landAt=-Infinity;
		let hangAt=0;
		const update = () => {
			const now=performance.now();
			const {motion,spinType,symbols}=reel.reelState;
			const amount = blur.sample({
				now,
				symbols: symbols.map((s) => ({ key: s, y: s.symbolY.current })),
			});
			const warm=motion==='fallingOut';
			if(warm||motion==='hanging')landAt=-Infinity;
			if(motion==='fallingIn'&&landAt===-Infinity&&symbols.at(-2)?.symbolState==='land')landAt=now;
			const movingBlur=warm ? Math.min(SYMBOL_SIZE * 0.075, amount) : motion==='fallingIn' ? amount*(landAt===-Infinity?.55:.14) : 0;
			filter.strengthY=movingBlur;
			enabled=movingBlur>.1&&!reduced.matches;
			if(motion==='hanging'&&!hangAt)hangAt=now;
			if(motion!=='hanging')hangAt=0;
			if(reduced.matches){guide=undefined;return;}
			const contact=1-clamp01((now-landAt)/(spinType==='fast'?75:104));
			const waiting=hangAt?clamp01((now-hangAt)/65):0;
			let y=-Infinity;
			if(warm||(motion==='fallingIn'&&landAt===-Infinity))for(const symbol of symbols.slice(1,-1)){
				const py=symbol.symbolY.current;
				const target=(symbol.symbolIndexOfBoard+.5)*SYMBOL_SIZE;
				const moving=warm? symbol.symbolState==='spin' : py<target-12;
				if(moving&&py<BOARD_SIZES.height+20)y=Math.max(y,py);
			}
			const power=y>-24?clamp01(amount/9):0;
			guide=power>.035||contact>.025||waiting>.02?{y,power,warm,contact,waiting}:undefined;
		};
		ticker?.add(update);
		return () => {
			ticker?.remove(update);
			filter.destroy();
		};
	});

	function drawGuide(g:PixiGraphics,cell:Guide){
		const x=(props.reelIndex+.5)*SYMBOL_SIZE;
		const {y,power,warm,contact,waiting}=cell;
		if(waiting>.02){
			for(const side of [-1,1]){
				const edge=x+side*43;
				g.moveTo(edge-side*8,4).lineTo(edge,4).lineTo(edge,13+8*waiting)
					.stroke({color:0x69deff,width:1.8,alpha:waiting*.32,cap:'round',join:'round'});
			}
		}
		if(power>.035){
			const head=Math.min(BOARD_SIZES.height-4,y+27);
			const tail=Math.max(0,head-15-31*power);
			const color=warm?0xffac51:0x69deff;
			for(const side of [-1,1]){
				const edge=x+side*43;
				g.moveTo(edge,tail).lineTo(edge,head)
					.stroke({color,width:4,alpha:power*.12,cap:'round'});
				g.moveTo(edge,tail).lineTo(edge,head)
					.stroke({color,width:1.4,alpha:power*.52,cap:'round'});
			}
		}
		if(contact>.025){
			const base=BOARD_SIZES.height-7;
			const strength=contact**1.45;
			const spread=17+13*(1-contact);
			const last=props.reelIndex===stateGame.board.length-1;
			const color=last?0xffbb6e:0x65dfff;
			for(const side of [-1,1]){
				const edge=x+side*spread;
				g.moveTo(edge-side*11,base).lineTo(edge,base).lineTo(edge+side*5,base-3)
					.stroke({color,width:4,alpha:strength*.25,cap:'round',join:'round'});
				g.moveTo(edge-side*11,base).lineTo(edge,base).lineTo(edge+side*5,base-3)
					.stroke({color:last?0xffe0ae:0xc8f7ff,width:1.35,alpha:strength*.8,cap:'round',join:'round'});
			}
		}
	}
</script>

{#if guide}
	{@const frame=guide}
	<Graphics draw={g=>drawGuide(g,frame)}/>
{/if}
<Container label={`fall-column-${props.reelIndex}-${board.animate ? 'foreground' : reel.reelState.motion}`} filters={enabled ? filters : []}>
	{@render props.children()}
</Container>
