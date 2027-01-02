<script lang="ts">
	/**
	 * Into and out of the free spins (2026-12-22). In: two black stone doors close over the board, molten gold runs down
	 * the seam, and they swing open on the feature with daylight behind them. Out: a bank of golden cloud rises over
	 * everything and sinks away again. She stands in front while the voice line plays. Timings: game/bloomFeatureEntry.ts.
	 */
	import { onMount } from 'svelte';
	import { Container, Graphics, SpineProvider, Sprite } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { getContext } from '../game/context';
	import { FEATURE_ENTRY, FEATURE_EXIT, entryEase } from '../game/bloomFeatureEntry';
	import type { HostessId } from '../game/hostessPlay.svelte';
	import FangWinPose from './FangWinPose.svelte';
	import CastFace from './CastFace.svelte';
	import Cel from './Cel.svelte';

	const ORIGIN: Record<HostessId, number> = { sigrun: 520, freya: 500 };
	const props: { hostess: HostessId; direction: 'enter' | 'exit'; oncover: () => void; oncomplete: () => void } = $props();
	const context = getContext();
	const size = $derived(context.stateLayoutDerived.canvasSizes());
	const returning = $derived(props.direction === 'exit');
	const plan = $derived((returning ? FEATURE_EXIT : FEATURE_ENTRY)[props.hostess]);
	const sigrun = $derived(props.hostess === 'sigrun');
	const unit = $derived(Math.min(size.width, size.height));
	const portrait = $derived(size.width / size.height < 1.16);
	const light = $derived(sigrun ? 0xff9a4a : 0xffe0a0);

	let elapsed = $state(0);
	let reduced = $state(false);
	const coverAt = $derived(reduced ? 410 : plan.cover);
	const revealAt = $derived(reduced ? 520 : plan.reveal);
	const endAt = $derived(reduced ? 930 : plan.end);
	const ease = (from: number, to: number) => entryEase((elapsed - from) / (to - from));
	// the doors: 0 = off screen, 1 = shut
	const shut = $derived(returning || reduced ? 0 : ease(plan.release - 60, plan.cover - 150) ** 2 * (1 - ease(plan.reveal, plan.reveal + 620)));
	const seam = $derived(ease(plan.impact, plan.cover - 40) * (1 - ease(plan.reveal + 240, plan.reveal + 560)));
	const daylight = $derived(ease(plan.reveal - 30, plan.reveal + 260) * (1 - ease(plan.reveal + 420, plan.end - 60)));
	// the cloud: 0 = below the screen, 1 = over it
	const cloud = $derived(returning && !reduced ? ease(plan.release - 120, plan.cover) - ease(plan.reveal, plan.end - 40) : 0);
	const shade = $derived(ease(0, 240) * (1 - ease(revealAt, endAt)));
	const actor = $derived(reduced ? 0 : 1 - ease(plan.impact - 40, plan.cover));
	// she steps in from her own side; fading a figure built of layers would show the parts behind her clothes
	const step = $derived((1 - ease(0, 260)) * size.width * (returning ? -.62 : .62));
	// the cloud cels: eight frames rise to full cover, eight thin out
	const burst = $derived(!returning || reduced ? 16 : elapsed < plan.cover ? 8 * ease(plan.release - 120, plan.cover) : elapsed < plan.reveal ? 8 : 8 + 8 * (elapsed - plan.reveal) / (plan.end - 40 - plan.reveal));
	const staging = $derived.by(() => {
		const scale = Math.min(size.width / (portrait ? 744 : 1340), size.height / 800);
		return { x: size.width * (returning ? .3 : .72), y: size.height * (portrait ? .16 : .08) + 1152 * scale, scale };
	});

	function sound(cue: 'featureDialogue' | 'featureExitDialogue' | 'gateShut' | 'cloudSweep') {
		context.eventEmitter.broadcast({ type: 'soundBloom', cue, hostess: props.hostess });
	}
	onMount(() => {
		reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
		const started = performance.now();
		const clock = setInterval(() => { elapsed = Math.min(endAt, performance.now() - started); }, 16);
		const line = setTimeout(() => sound(returning ? 'featureExitDialogue' : 'featureDialogue'), reduced ? 155 : plan.line);
		// one take for the whole move: the doors meet .53 s into gate_shut, the cloud is at its fullest .61 s into transition
		const sweep = setTimeout(() => sound(returning ? 'cloudSweep' : 'gateShut'), reduced ? 0 : returning ? plan.cover - 600 : plan.impact - 390);
		const cover = setTimeout(props.oncover, coverAt);
		const end = setTimeout(props.oncomplete, endAt);
		return () => {
			clearInterval(clock);
			for (const timer of [line, sweep, cover, end]) clearTimeout(timer);
		};
	});

	function drawBack(g: PixiGraphics) {
		g.clear();
		g.rect(0, 0, size.width, size.height).fill({ color: 0x0b0807, alpha: Math.max(.001, shade * .5) });
	}
	function drawCover(g: PixiGraphics) {
		g.clear();
		const a = reduced ? ease(100, coverAt) * (1 - ease(revealAt, endAt))
			: returning ? ease(plan.cover - 170, plan.cover) * (1 - ease(plan.reveal, plan.reveal + 300)) : 0;
		if (a > .001) g.rect(0, 0, size.width, size.height).fill({ color: returning ? 0xe9c596 : 0x120d0c, alpha: a });
	}
	// the leaf's picture (design/build_valkiss_door.py) has its seam on the right edge; a narrow screen crops the outer side
	const leafWidth = $derived(Math.max(size.width / 2 + 4, size.height * 960 / 1080));
	// molten gold runs in from both ends of the seam and stops at the crest that spans the two leaves
	function drawSeam(g: PixiGraphics) {
		g.clear();
		if (seam < .01) return;
		const run = Math.min(1, seam * 1.15), x = size.width / 2, h = size.height;
		for (const [w, a, c] of [[.05, .22, 0xc8322b], [.022, .7, 0xf2b544], [.007, 1, 0xfff6dc]] as const) {
			const stroke = { color: c, width: unit * w, alpha: a * Math.min(1, seam * 3) };
			g.moveTo(x, 0).lineTo(x, h * .24 * run).stroke(stroke);
			g.moveTo(x, h).lineTo(x, h * (1 - .285 * run)).stroke(stroke);
		}
	}
	const BANKS = [{ x: .1, r: 0 }, { x: .5, r: 0 }, { x: .9, r: 0 }, { x: .28, r: 1 }, { x: .74, r: 1 }, { x: .06, r: 2 }, { x: .5, r: 2 }, { x: .96, r: 2 }];
</script>

<Container zIndex={1000}>
	<Graphics eventMode="static" draw={drawBack} />
	{#if daylight > .002}
		<Sprite key="vkFan" anchor={{ x: .5, y: 1 }} x={size.width / 2} y={size.height * 1.05} width={size.width * 1.3} height={size.height * 1.35} tint={light} alpha={daylight * .75} blendMode="add" />
	{/if}
	{#if shut > .001}
		<Sprite key="vkDoor" anchor={{ x: 1, y: 0 }} x={size.width / 2 * shut} width={leafWidth} height={size.height} />
		<Container x={size.width - size.width / 2 * shut} scale={{ x: -1, y: 1 }}><Sprite key="vkDoor" anchor={{ x: 1, y: 0 }} width={leafWidth} height={size.height} /></Container>
		{#if shut > .97}
			<Graphics draw={drawSeam} />
			<Sprite key="bloomGlow" anchor={.5} x={size.width / 2} y={size.height * .5} width={unit * .5} height={size.height * 1.3} tint={light} alpha={seam * .3} blendMode="add" />
		{/if}
	{/if}
	{#if cloud > .001}
		{#each BANKS as b, i (i)}
			<Sprite key="vkCloud" anchor={.5} x={size.width * (b.x + (elapsed / 1000) * .025 * (i % 2 ? 1 : -1))} y={size.height * (1.35 + b.r * .33 - cloud * 1.2)}
				width={size.width * .95} height={size.height * .72} tint={i % 2 ? 0xffe6c0 : 0xf2b878} alpha={.95} />
		{/each}
		{@const w = Math.max(size.width / 2.1, size.height * .8)}
		{#each [-1, 1, 0] as n (n)}
			<Cel key2="vkBurst" frame={burst - (n ? .7 : 0)} x={size.width / 2 + n * w * .72} y={size.height * 1.04} width={w * 1.25} height={size.height * 1.25} anchor={{ x: .5, y: 1 }} flip={n > 0} />
		{/each}
	{/if}
	<Graphics draw={drawCover} />
	{#if actor > .001}
		<Container x={staging.x + step} y={staging.y} scale={staging.scale} alpha={actor}>
			<SpineProvider key={sigrun ? 'sigrunHostess' : 'freyaHostess'} autoUpdate={false}>
				<CastFace hostess={props.hostess} originX={ORIGIN[props.hostess]} scale={.75} speed={1} />
				<FangWinPose animation="cast" time={Math.min(1.23, (elapsed / 1000) * .46 + (elapsed / plan.release) * .25)} />
			</SpineProvider>
		</Container>
	{/if}
</Container>
