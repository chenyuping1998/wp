<script lang="ts">
	import { Container, Graphics, SpineProvider, SpineTrack, Sprite } from 'pixi-svelte';
	import { onDestroy, onMount } from 'svelte';
	import CastFace from './CastFace.svelte';
	import HostessPropFx from './HostessPropFx.svelte';
	import { bloomBoard } from '../game/bloomBoard.svelte';
	import { canOpenHostessPick, openHostessPick } from '../game/hostessPlay.svelte';
	import { getContext } from '../game/context';

	const props: { entryLight?: number } = $props();
	const context = getContext();

	// Pixels of the approved figures (design/build_valkiss_cast.py). `size` is figure pixels -> main layout at its widest:
	// the pair of props decides the width, so Freya with her shield stands a little smaller than Sigrun.
	const RIG = {
		sigrun: { key: 'sigrunHostess', origin: { x: 520, y: 1536 }, centre: 500, size: 1, hand: { x: 70, y: 345 }, hit: [490, 80, 640, 80, 700, 300, 660, 520, 720, 620, 720, 800, 400, 800, 410, 620, 460, 500, 400, 420, 460, 270] },
		freya: { key: 'freyaHostess', origin: { x: 500, y: 1536 }, centre: 560, size: .87, hand: { x: -120, y: 285 }, hit: [420, 40, 560, 40, 580, 240, 650, 300, 640, 400, 600, 520, 650, 640, 640, 830, 300, 830, 310, 620, 420, 480, 400, 300] },
	} as const;
	const EXPORT_SCALE = 0.75; // skeleton units per figure pixel (SCALE in the builder)
	const SKELETON_HEIGHT = 1536 * EXPORT_SCALE;
	const canChoose = $derived(canOpenHostessPick(context.stateXstateDerived.isIdle()));
	const choose = () => {
		if (openHostessPick(context.stateXstateDerived.isIdle())) {
			context.eventEmitter.broadcast({ type: 'soundPressGeneral' });
		}
	};
	const DURATION = { idle2: 8000, win: 2200, cast: 1250, bigIn: 700, bigOut: 800 } as const;
	// seconds of blend into each move (design/check_cast_motion.mjs plays them with the same numbers)
	const MIX: Record<string, number> = { idle: 0.3, idle2: 0.3, win: 0.22, cast: 0.14, bigIn: 0.2, bigwin: 0.2, bigOut: 0.2 };
	type Act = keyof typeof DURATION | 'bigwin';

	const rig = $derived(RIG[context.stateGame.hostess]);
	const torsoHit = $derived(rig.hit.map((point, i) =>
		(point - (i % 2 === 0 ? rig.origin.x : rig.origin.y)) * EXPORT_SCALE));

	// Right of the board, boots behind the bet bar. The room above her head is for the raised spear / shield.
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
	let castSpeed = $state(1);
	let pulseAt = $state(-Infinity);

	function idle() {
		clearTimeout(after);
		animationName = 'idle';
		loop = true;
		// now and then a small piece of business of her own (knocks the spear on the stone / turns the shield over)
		// it runs on the same 8 s stand, so it starts on the loop's seam and hands back on it
		after = setTimeout(() => play('idle2'), Math.random() < 0.6 ? 16000 : 24000);
	}
	function play(name: Act, force = false) {
		if (!force && (celebrating || (animationName !== 'idle' && animationName !== 'idle2'))) return false;
		clearTimeout(after);
		animationName = name;
		loop = name === 'bigwin';
		if (name === 'bigwin') return true;
		after = setTimeout(name === 'bigIn' ? () => play('bigwin', true) : idle, DURATION[name] / (name === 'cast' ? castSpeed : 1));
		return true;
	}
	onMount(idle);

	$effect(() => {
		const cast = bloomBoard.cast;
		if (!cast) return;
		castSpeed = cast.speed;
		play('cast', true);
	});

	// where the throwing hand is, for effects that fly from her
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
			// her own little answer (the spear up and down / a shove of the shield) only when she actually turns to it
			if ((total >= 100 || Math.random() < 0.4) && play('win')) {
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
	<Container x={placement.x} y={placement.y} scale={placement.scale}>
		{#key rig.key}
			<SpineProvider key={rig.key}>
				<SpineTrack trackIndex={0} {animationName} {loop} timeScale={animationName === 'cast' ? castSpeed : 1} mixDuration={MIX[animationName]} />
				<CastFace hostess={context.stateGame.hostess} originX={rig.origin.x} scale={EXPORT_SCALE} speed={animationName === 'cast' ? castSpeed : 1} />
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
