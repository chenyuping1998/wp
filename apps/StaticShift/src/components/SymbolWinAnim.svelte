<script lang="ts">
	import { everyFrame } from '../game/frameLoop';
	import { Container, Sprite, Text } from 'pixi-svelte';
 import { SYMBOL_LAYERS } from '../game/symbolLayers';
 import { stateGame } from '../game/stateGame.svelte';
	import { onMount } from 'svelte';

	import { SYMBOL_SIZE } from '../game/constants';
	import { getSymbolInfo } from '../game/utils';
	import { winMoveOf, WIN_MOVE_MS } from '../game/winMoves';
	import { GAME_FONT } from '../game/fonts';
 import RadioSymbolArt from './RadioSymbolArt.svelte';
 import { idleClock } from '../game/idleClock.svelte';
 import { FRAME_ACTS, frameActPeakMs } from '../game/symbolFrameAct';

	type Props = {
		x?: number;
		y?: number;
		symbolInfo: ReturnType<typeof getSymbolInfo>;
		/** which GB100 move to play: H1, L3, W... */
		symbolName: string;
		letter?: string;
		oncomplete?: () => void;
	};

	const props: Props = $props();

	// A short anticipation, a decisive contact, then a held pose and follow-through.
 // Completion stays on a timer so background tabs cannot trap a round.
	const TICK_MS = 16;
 const drawn = $derived(!!FRAME_ACTS[props.symbolName]);

	const move = $derived(winMoveOf(props.symbolName));
	let t = $state(0);

	// The pose is sampled once per DISPLAY frame (everyFrame), so the motion is
	// frame-locked instead of stepping on a 16ms interval that drifts against the
	// screen (the stutter Stake's "Poor animations" tag describes). Completion is
	// a separate timeout, which still fires in a hidden tab where rAF stops.
	onMount(() => {
		const start = Date.now();
		let done = false;
		const finish = () => {
			if (done) return;
			done = true;
			t = WIN_MOVE_MS / 1000;
			props.oncomplete?.();
		};
		const stopFrames = everyFrame(() => {
			t = Math.min(WIN_MOVE_MS, Date.now() - start) / 1000;
			if (t * 1000 >= WIN_MOVE_MS) finish();
		});
		const timeout = setTimeout(finish, WIN_MOVE_MS + TICK_MS);
		return () => {
			stopFrames();
			clearTimeout(timeout);
		};
	});

	// Ease velocity at pose boundaries; no linear direction snaps.
	const sample = <K extends number[]>(keys: [number, ...K][], at: number, rest: K): K => {
		if (keys.length === 0) return rest;
		if (at <= keys[0][0]) return keys[0].slice(1) as K;
		for (let i = 1; i < keys.length; i++) {
			const [t1, ...v1] = keys[i];
			if (at <= t1) {
				const [t0, ...v0] = keys[i - 1];
				const u = t1 === t0 ? 1 : (at - t0) / (t1 - t0);
   const k = u*u*(3-2*u);
				return v0.map((v, j) => v + (v1[j] - v) * k) as K;
			}
		}
		return keys[keys.length - 1].slice(1) as K;
	};
	const rotation = $derived(drawn ? 0 : (sample(move.rotate, t, [0])[0] * Math.PI) / 540);
	// THE HIT (2026-12-06, from Tunnel Teller's 12-02 fix for "symbol win animations could be improved"): a drawn
	// card used to stand still while its drawing played, so a win read as "lit", not "won". The whole card now dips,
	// overshoots and settles a little proud, breathing while lit, with a flash of lamp light at the overshoot; fewer
	// lit cells pop bigger (k), so a board full of winners does not heap.
	const k = $derived.by(() => { const n = stateGame.winLitCells?.length ?? 1; return n <= 5 ? 1 : n <= 8 ? 0.8 : 0.65; });
	const hit = $derived.by(() => {
		const ms = t * 1000;
		const key = (a: number, b: number, v0: number, v1: number) => { const u = Math.min(1, Math.max(0, (ms - a) / (b - a))); const e = u * u * (3 - 2 * u); return v0 + (v1 - v0) * e; };
		let s = 1;
		if (ms < 70) s = key(0, 70, 1, 1 - 0.1 * k);
		else if (ms < 200) s = key(70, 200, 1 - 0.1 * k, 1 + 0.26 * k);
		else if (ms < 420) s = key(200, 420, 1 + 0.26 * k, 1 + 0.1 * k);
		else if (ms < 1220) s = 1 + 0.1 * k + 0.02 * k * Math.sin(((ms - 420) / 1000) * Math.PI * 2 * 1.4);
		else s = key(1220, 1400, 1 + 0.1 * k + 0.02 * k * Math.sin((800 / 1000) * Math.PI * 2 * 1.4), 1);
		const flash = ms < 0 ? 0 : ms < 160 ? 0.45 * (ms / 160) : Math.max(0, 0.45 * (1 - (ms - 160) / 260));
		return { s, flash };
	});
	// four painted glints (staticShiftUi1206/win_glint) popping round the card on their own beats (Tunnel 12-02)
	const GLINTS = [{ a: -2.25, d: 40 }, { a: -0.55, d: 120 }, { a: 0.75, d: 200 }, { a: 2.4, d: 90 }];
	const glints = $derived(GLINTS.map((g) => {
		const u = (t * 1000 - g.d) / 420;
		const on = u >= 0 && u <= 1;
		const r = SYMBOL_SIZE * (0.5 + 0.1 * u);
		return { x: Math.cos(g.a) * r, y: Math.sin(g.a) * r, s: on ? Math.sin(Math.PI * u) * k : 0, rot: u * 1.2, on };
	}));
	const scale = $derived.by(() => {
		const [x, y] = sample(move.scale, t, [1, 1]);
		return drawn ? {x:hit.s,y:hit.s} : { x:1+(x-1)*.35, y:1+(y-1)*.35 };
	});
	const offset = $derived.by(() => {
		const [x, y] = sample(move.translate, t, [0, 0]);
		return drawn ? {x:0,y:0} : { x:x*SYMBOL_SIZE*.35, y:y*SYMBOL_SIZE*.35 };
	});

	const w = $derived(SYMBOL_SIZE * props.symbolInfo.sizeRatios.width);
	const h = $derived(SYMBOL_SIZE * props.symbolInfo.sizeRatios.height);

 // The card's own painted frame, relit in the studio's ON-AIR amber, sits over the card while it wins (it used to
 // be a code-drawn hairline + corner brackets: review tag "border effects", house-rules D8). It comes up with the
 // win, flares at the drawing's contact beat and settles lit; the amber bloom behind it is the lamp's spill.
 const frameKey = $derived(SYMBOL_LAYERS[props.symbolName]?.over === 'ssSymFrameLo' ? 'ssWinFrameLo' : 'ssWinFrameHi');
 const framed = $derived(props.symbolName !== 'S');
 const lamp = $derived.by(() => {
  const peak=drawn?frameActPeakMs(props.symbolName,true)/1000:.24;
  const contact=t>=peak?Math.exp(-(t-peak)/.22):0;
  const fade=Math.min(1,t/.1,Math.max(0,(1.4-t)/.18));
  return { frame: fade*(.72+.28*contact), bloom: fade*(.16+.34*contact), grow: 1+.035*contact };
 });

</script>

<!--
	Win state for sprite symbols. Rendered at local 0,0 inside whatever container
	Symbol.svelte places.
-->
{#if framed}
 <!-- lamp spill BEHIND the card: only its edge shows past the opaque card -->
 <Sprite key="fxGlow" x={props.x??0} y={props.y??0} anchor={0.5} tint={0xe7aa53} blendMode="add" width={w*1.3*lamp.grow} height={h*1.3*lamp.grow} alpha={lamp.bloom} />
{/if}
<Container x={(props.x ?? 0) + offset.x} y={(props.y ?? 0) + offset.y} {scale} {rotation}>
 <RadioSymbolArt assetKey={props.symbolInfo.assetKey} name={props.symbolName}
  width={w} height={h} ms={t*1000} reelMs={idleClock.t} win={true} />
	{#if props.letter}
		<Text anchor={0.5} text={props.letter} style={{ fontFamily: GAME_FONT, fontWeight: '400', fontSize: props.letter.length > 1 ? 51 : 62, fill: 0x15191f }} />
	{/if}
 {#if framed}
  <!-- the card's own frame, relit, rides with the card's move -->
  <Sprite key={frameKey} anchor={0.5} width={w*lamp.grow} height={h*lamp.grow} alpha={lamp.frame} />
 {/if}
 {#if drawn && hit.flash > 0.01}
  <!-- the flash at the overshoot: the card added onto itself (Tunnel Teller's hit), so the drawing and its plate
       light up in their own shapes. A round glow sprite here read as a pale disc pasted over the card (12-06 QA). -->
  <Container blendMode="add" alpha={hit.flash}>
   <RadioSymbolArt assetKey={props.symbolInfo.assetKey} name={props.symbolName}
    width={w} height={h} ms={t*1000} reelMs={idleClock.t} win={true} />
  </Container>
 {/if}
</Container>
{#each glints as g, i (i)}
 {#if g.on}
  <Sprite key="ssWinGlint" anchor={0.5} x={(props.x??0)+g.x} y={(props.y??0)+g.y} rotation={g.rot} width={SYMBOL_SIZE*0.36*g.s} height={SYMBOL_SIZE*0.36*g.s} />
 {/if}
{/each}
