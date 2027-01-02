<script lang="ts">
	import { Container, Graphics, SpineProvider, SpineTrack, Sprite } from 'pixi-svelte';
	import { onDestroy, onMount } from 'svelte';
	import CastFace from './CastFace.svelte';
	import HostessPropFx from './HostessPropFx.svelte';
	import { bloomBoard } from '../game/bloomBoard.svelte';
	import { driverMix, throwDuration, type ThrowPlan } from '../game/driverMotion';
	import { canOpenHostessPick, openHostessPick } from '../game/hostessPlay.svelte';
	import { getContext } from '../game/context';

	const props: { entryLight?: number } = $props();
	const context = getContext();

	// Pixels of the approved figures (design/build_hotlap_cast.py). `size` is figure pixels -> main layout at its widest:
	// the pair of props decides the width, so Jade with wrench and bottle stands a little smaller than Roxy.
	const RIG = {
		roxy: { key: 'roxyHostess', origin: { x: 520, y: 1536 }, centre: 498, size: 1, hand: { x: 243, y: 168 }, hit: [430, 230, 600, 230, 640, 300, 600, 480, 650, 640, 640, 760, 360, 760, 350, 640, 400, 520, 410, 400] },
		jade: { key: 'jadeHostess', origin: { x: 500, y: 1536 }, centre: 502, size: .92, hand: { x: 842, y: 790 }, hit: [420, 250, 640, 250, 665, 400, 610, 500, 600, 580, 660, 680, 640, 820, 340, 820, 340, 640, 430, 540, 400, 400] },
	} as const;
	const EXPORT_SCALE = 0.75; // skeleton units per figure pixel (SCALE in the builder)
	const SKELETON_HEIGHT = 1536 * EXPORT_SCALE;
	const canChoose = $derived(canOpenHostessPick(context.stateXstateDerived.isIdle()));
	const choose = () => {
		if (openHostessPick(context.stateXstateDerived.isIdle())) {
			context.eventEmitter.broadcast({ type: 'soundPressGeneral' });
		}
	};
	const DURATION = { idle2: 8000, win: 2200, bigIn: 700, bigOut: 800 } as const;
	type Act = keyof typeof DURATION | 'cast' | 'bigwin';

	const rig = $derived(RIG[context.stateGame.hostess]);
	const torsoHit = $derived(rig.hit.map((point, i) =>
		(point - (i % 2 === 0 ? rig.origin.x : rig.origin.y)) * EXPORT_SCALE));

	// Right of the board, boots behind the bet bar. The room above her head is for the raised helmet / wrench.
	const placement = $derived.by(() => {
		const l = context.stateLayoutDerived.mainLayout(), b = context.stateGameDerived.boardLayout();
		const edge = b.x + (b.width * b.scale * 1.28) / 2, gap = l.width - edge;
		if (gap < 230) return null;
		const px = Math.min(l.height * .00072, gap * .00153) * rig.size;
		return { x: edge + gap * .475 + (rig.origin.x - rig.centre) * px, y: l.height * .135 + rig.origin.y * px, scale: px / EXPORT_SCALE };
	});

	let animationName = $state('idle'), loop = $state(true);
	let after: ReturnType<typeof setTimeout> | undefined;
	let celebrating = false;
	// The board can clear its effects before she has finished lowering her hand.
	let plan = $state<ThrowPlan>();
	let pulseAt = $state(-Infinity);

	function idle() {
		clearTimeout(after);
		animationName = 'idle';
		loop = true;
		// now and then a small piece of business of her own (stick between the fingers / wrench on the shoulder)
		// it runs on the same 8 s stand, so it starts on the loop's seam and hands back on it
		after = setTimeout(() => play('idle2'), Math.random() < 0.6 ? 16000 : 24000);
	}
	function play(name: Act, force = false) {
		if (!force && (celebrating || (animationName !== 'idle' && animationName !== 'idle2'))) return false;
		clearTimeout(after);
		animationName = name;
		loop = name === 'bigwin';
		if (name === 'bigwin') return true;
		after = setTimeout(name === 'bigIn' ? () => play('bigwin', true) : idle, name === 'cast' ? throwDuration(plan!) : DURATION[name]);
		return true;
	}
	onMount(idle);

	$effect(() => {
		const cast = bloomBoard.cast;
		if (!cast) return;
		plan = cast;
		play('cast', true);
	});

	// where the hand (ignition stick / bottle valve) is, for effects that fly from her
	$effect(() => {
		const p = placement;
		context.stateGame.mascotThrowOrigin = p
			? {
				x: p.x + (rig.hand.x - rig.origin.x) * EXPORT_SCALE * p.scale,
				y: p.y + (rig.hand.y - rig.origin.y) * EXPORT_SCALE * p.scale,
			}
			: null;
	});

	context.eventEmitter.subscribeOnMount({
		// free games triggered
		mascotChestBeat: () => {
			pulseAt = performance.now();
			play('win', true);
		},
		winLinesShow: ({ wins, audible }) => {
			// the idle replay of the last win lines re-broadcasts without `audible`: ignore it
			if (!audible) return;
			const total = wins.reduce((sum, line) => sum + line.win, 0); // hundredths of the bet
			// her own little answer (a flick of the stick / a swing of the bottle) only when she actually turns to it
			if ((total >= 100 || Math.random() < 0.4) && play('win')) {
				pulseAt = performance.now();
				context.eventEmitter.broadcast({ type: 'soundBloom', cue: 'hostessWin', delay: 0.15 });
			}
		},
		soundLoop: ({ name }) => {
			if (name !== 'sfx_bigwin_coinloop') return;
			celebrating = true;
			play('bigIn', true);
		},
		soundStop: ({ name }) => {
			if (name !== 'sfx_bigwin_coinloop') return;
			if (!celebrating) return;
			celebrating = false;
			play('bigOut', true);
		},
	});

	onDestroy(() => {
		clearTimeout(after);
		context.stateGame.mascotThrowOrigin = null;
	});
</script>

{#if placement}
	<Container x={placement.x} y={placement.y} scale={placement.scale} alpha={context.stateGame.featureCloseup ? 0 : 1}>
		{#key rig.key}
			<SpineProvider key={rig.key} autoUpdate={false}>
				<SpineTrack trackIndex={0} {animationName} {loop} mixDuration={driverMix[animationName]} />
				<CastFace hostess={context.stateGame.hostess} originX={rig.origin.x} scale={EXPORT_SCALE} {plan} />
				<HostessPropFx {placement} {pulseAt} hostess={context.stateGame.hostess} />
			</SpineProvider>
		{/key}
		{#if props.entryLight}
			<Sprite key="bloomGlow" anchor={.5} x={-60} y={-SKELETON_HEIGHT * .68}
				width={580} height={SKELETON_HEIGHT * .88} rotation={.24}
				tint={0xffc890} blendMode="add" alpha={props.entryLight * .33} eventMode="none" />
		{/if}
		{#if canChoose}
			<Graphics eventMode="static" cursor="pointer" onpointertap={choose} draw={(g) => {
				g.clear();
				g.poly(torsoHit).fill({ color: 0x000000, alpha: .001 });
			}} />
		{/if}
	</Container>
{/if}
