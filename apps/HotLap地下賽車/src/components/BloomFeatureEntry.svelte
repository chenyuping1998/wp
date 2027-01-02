<script lang="ts">
	/**
	 * Into and out of the free spins (2026-12-22). A car crosses the whole canvas: headlamps first, then its tyre
	 * smoke (Roxy) or nitro jet (Jade) covers the cut, and it thins from the side the car came from. The way back runs
	 * right to left. She stands in front of it while the voice line plays. Timings: game/bloomFeatureEntry.ts.
	 */
	import { onMount } from 'svelte';
	import { Container, Graphics, SpineProvider, Sprite, type getContextSpine } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { getContext } from '../game/context';
	import { FEATURE_ENTRY, FEATURE_EXIT, entryEase, spellArc } from '../game/bloomFeatureEntry';
	import Cel from './Cel.svelte';
	import BoostFlash from './BoostFlash.svelte';
	import type { HostessId } from '../game/hostessPlay.svelte';
	import CastFace from './CastFace.svelte';
	import FangWinPose from './FangWinPose.svelte';

	const props: { hostess: HostessId; direction: 'enter' | 'exit'; oncover: () => void; oncomplete: () => void } = $props();
	const context = getContext();
	const size = $derived(context.stateLayoutDerived.canvasSizes());
	const returning = $derived(props.direction === 'exit');
	const plan = $derived((returning ? FEATURE_EXIT : FEATURE_ENTRY)[props.hostess]);
	const roxy = $derived(props.hostess === 'roxy');
	const unit = $derived(Math.min(size.width, size.height));
	const portrait = $derived(size.width / size.height < 1.16);
	const lamp = $derived(roxy ? 0xffc27a : 0x9fdcff);
	let elapsed = $state(0);
	let tip = $state.raw<{x:number;y:number} | null>(null);
	let launch = $state.raw<{x:number;y:number} | null>(null);
	const target = $derived({ x: size.width * (returning ? .62 : .38), y:size.height*.64 });
	const travel = $derived((elapsed-plan.release)/(plan.impact-plan.release));

	function trackTip(spine: ReturnType<typeof getContextSpine>) {
		const bone = spine.skeleton.findBone('propTip');
		if (!bone) return;
		tip = {x: staging.x+step+bone.worldX*staging.scale, y: staging.y+bone.worldY*staging.scale};
		if (!launch && elapsed >= plan.release) launch = tip;
	}
	let reduced = $state(false);
	const coverAt = $derived(reduced ? 410 : plan.cover);
	const revealAt = $derived(reduced ? 520 : plan.reveal);
	const endAt = $derived(reduced ? 930 : plan.end);
	const ease = (from: number, to: number) => entryEase((elapsed - from) / (to - from));
	const dir = $derived(returning ? -1 : 1);
	// the car: front bumper in canvas x
	const carT = $derived((elapsed - plan.release) / (plan.cover - plan.release + 120));
	const carX = $derived((returning ? size.width : 0) + dir * (carT * 1.5 - .25) * size.width);
	const shade = $derived(ease(0, 240) * (1 - ease(revealAt, endAt)));
	const actor = $derived(!reduced && elapsed < coverAt);
	// she steps in from her own side; fading a figure built of layers would show the parts behind her clothes
	const step = $derived((1 - ease(0, 260)) * size.width * (returning ? -.62 : .62));
	const staging = $derived.by(() => {
		const scale = Math.min(size.width / (portrait ? 744 : 1340), size.height / 800);
		return { x: size.width * (returning ? .33 : roxy ? .72 : .58), y: size.height * (portrait ? .16 : .08) + 1152 * scale, scale };
	});

	function sound(cue: 'featureDialogue' | 'featureExitDialogue' | 'vineGrow' | 'vineSpread' | 'potionFall' | 'potionSplash') {
		context.eventEmitter.broadcast({ type: 'soundBloom', cue, hostess: props.hostess });
	}
	onMount(() => {
		reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
		const started = performance.now();
		let clock = 0;
		const tick = (now:number) => {
			elapsed = Math.min(endAt, Math.max(elapsed, now - started));
			if(elapsed < endAt) clock = requestAnimationFrame(tick);
		};
		clock = requestAnimationFrame(tick);
		const line = setTimeout(() => sound(returning ? 'featureExitDialogue' : 'featureDialogue'), reduced ? 155 : plan.line);
		const release = reduced ? undefined : setTimeout(() => sound(roxy ? 'vineGrow' : 'potionFall'), plan.release);
		const impact = reduced ? undefined : setTimeout(() => sound(roxy ? 'vineSpread' : 'potionSplash'), plan.impact);
		context.stateGame.featureCloseup = !reduced;
		const cover = setTimeout(() => {
			elapsed = Math.max(elapsed, coverAt);
			context.stateGame.featureCloseup = false;
			props.oncover();
		}, coverAt);
		const end = setTimeout(props.oncomplete, endAt);
		return () => {
			context.stateGame.featureCloseup = false;
			cancelAnimationFrame(clock);
			for (const timer of [line, release, impact, cover, end]) clearTimeout(timer);
		};
	});

	// long banks of smoke, stretched along the car's path: each fills as the car passes it and clears in the same order.
	// Lit from the floor (lamps), dark overhead, so the cover reads as depth and not as an even pattern.
	const COLS = 5, ROWS = 6;
	const puffs = Array.from({ length: COLS * ROWS }, (_, i) => ({ c: i % COLS, r: Math.floor(i / COLS), s: Math.sin(i * 47.3) * .5 + .5 }));
	const mix = (a: number, b: number, t: number) => [16, 8, 0].reduce((v, k) => v | (Math.round(((a >> k) & 255) * (1 - t) + ((b >> k) & 255) * t) << k), 0);
	const bank = (r: number, s: number) => mix(roxy ? 0x2f2825 : 0x20323d, roxy ? 0xe6c9ae : 0xd2ecf8, Math.max(0, Math.min(1, 1 - Math.abs(ROWS - 1 - r - 1.2) / 3.6 + (s - .5) * .24)));
	const covered = $derived(ease(plan.cover - 130, plan.cover) * (1 - ease(plan.reveal, plan.reveal + 330)));
	function drawBack(g: PixiGraphics) {
		g.clear();
		g.rect(0, 0, size.width, size.height).fill({ color: 0x0b0c0e, alpha: Math.max(.001, shade * .5) });
	}
	function drawCover(g: PixiGraphics) {
		g.clear();
		const a = reduced ? ease(100, coverAt) * (1 - ease(revealAt, endAt)) : covered;
		if (a <= .001) return;
		// closes behind the banks: dark above, the glow of the lamps lying along the floor
		const N = 16;
		for (let i = 0; i < N; i++) g.rect(0, size.height * i / N, size.width, size.height / N + 1)
			.fill({ color: mix(roxy ? 0x1d1917 : 0x14212a, roxy ? 0x8a7463 : 0x6f9bb1, Math.max(0, 1 - Math.abs(i / N - .74) * 1.9)), alpha: a });
	}
	function drawCar(g: PixiGraphics) {
		g.clear();
		if (reduced || carT <= 0 || carT > 1.25) return;
		const y = size.height * .74, L = unit * .95;
		// headlamp cones ahead, two long light tails behind
		for (const dy of [-.05, .06]) {
			g.poly([carX, y + dy * unit, carX + dir * L, y + (dy - .16) * unit, carX + dir * L, y + (dy + .16) * unit]).fill({ color: lamp, alpha: .16 });
			for (let i = 0; i < 7; i++) g.moveTo(carX - dir * unit * (.15 + i * .22), y + dy * unit).lineTo(carX - dir * unit * (.39 + i * .22), y + dy * unit)
				.stroke({ color: roxy ? 0xff2a1f : 0x3aa6ff, width: unit * .022 * (1 - i / 8), alpha: .9 * (1 - i / 7), cap: 'round' });
		}
	}
</script>

<Container zIndex={1000}>
	<Graphics eventMode="static" draw={drawBack} />
	{#if !reduced}
		<Graphics draw={drawCar} />
		{#each [-.05, .06] as dy (dy)}
			{#if carT > 0 && carT < 1.2}
				<Sprite key="bloomGlow" anchor={.5} x={carX} y={size.height * .74 + dy * unit} width={unit * .34} height={unit * .26} tint={lamp} blendMode="add" />
			{/if}
		{/each}
		{#if actor}
			<Container x={staging.x + step} y={staging.y} scale={staging.scale}>
				<SpineProvider key={roxy ? 'roxyHostess' : 'jadeHostess'} autoUpdate={false}>
					<CastFace hostess={roxy ? 'roxy' : 'jade'} originX={roxy ? 520 : 500} scale={.75} externalClock />
					<FangWinPose animation="cast" time={Math.min(1.23, (elapsed / 1000) * .46 + (elapsed / plan.release) * .25)}
						onpose={trackTip} />
				</SpineProvider>
			</Container>
		{/if}
		<Graphics draw={drawCover} />
		{#each puffs as p, i (i)}
			{@const lane = returning ? COLS - 1 - p.c : p.c}
			{@const depth = p.r}
			{@const on = ease(plan.release + 60 + lane * 82 + p.s * 60, plan.release + 330 + lane * 82 + p.s * 60)}
			{@const off = ease(plan.reveal + lane * 110 + p.s * 90, plan.reveal + 470 + lane * 110 + p.s * 90)}
			{#if on * (1 - off) > .002}
				{@const grow = .7 + .5 * on + .5 * off}
				<Sprite key="bloomMagicSmoke" anchor={.5}
					x={size.width * (p.c + .5 + (p.s - .5) * .8) / COLS + dir * unit * ((elapsed / 1000) * (.05 + .1 * p.s) - .2 * (1 - on) - .16 * off)}
					y={size.height * (p.r + .5 + (p.s - .5) * .7) / ROWS - unit * .1 * off}
					width={Math.max(size.width / COLS * 2.5, unit * .8) * grow} height={size.height / ROWS * 2.1 * grow} rotation={(p.s - .5) * .34}
					tint={bank(depth, p.s)} alpha={on * (1 - off) * .8} />
			{/if}
		{/each}
	{:else}
		<Graphics draw={drawCover} />
	{/if}
	{#if !reduced && tip && elapsed > plan.chargeAt && elapsed < plan.cover}
		<BoostFlash x={tip.x} y={tip.y} radius={unit*.113} jade={!roxy}
			charge={ease(plan.chargeAt,plan.release)} release={(elapsed-plan.release)/430}/>
		{#if launch}
			{#each [0,1,2,3,4,5,6] as i}
				{@const t = travel-i*.053}
				{#if t > 0 && t < 1}
					{@const pt = spellArc(launch,target,t,unit*(roxy ? .12 : -.08),dir*unit*.025)}
					{#if i%2 === 0}
						<Cel key2={roxy ? 'hlIgnition' : 'hlCoolant'} x={pt.x} y={pt.y}
							frame={Math.floor(t*15)} rotation={pt.angle} anchor={{x:.94,y:.5}}
							width={unit*(.36-i*.028)} height={unit*(.163-i*.014)} alpha={.91-i*.13} blendMode="add" />
					{/if}
					<Sprite key="hlLightTrail" anchor={{x:1,y:.5}} x={pt.x} y={pt.y} rotation={pt.angle}
						width={unit*(.21-i*.018)} height={unit*(.082-i*.008)} tint={lamp} alpha={1-i*.14} blendMode="add" />
				{/if}
			{/each}
		{/if}
	{/if}
	{#if !reduced && elapsed >= plan.impact && elapsed < plan.reveal+310}
		{@const u = (elapsed-plan.impact)/(plan.reveal+310-plan.impact)}
		<Cel key2={roxy ? 'hlBurnout' : 'hlOverheat'} x={target.x} y={target.y}
			frame={u*17} anchor={{x:.5,y:roxy ? .81 : .5}} width={unit*(.56+.58*u)}
			alpha={1-u} blendMode="add"/>
		{#each [-1,1] as side}
			{@const distance = size.width*.82*(1-(1-u)**3)}
			<Sprite key="hlLightTrail" x={target.x+side*distance} y={target.y} rotation={side<0 ? Math.PI : 0}
				anchor={{x:1,y:.5}} width={distance} height={unit*(.19-.16*u)}
				tint={lamp} alpha={(1-u)**1.6} blendMode="add" />
		{/each}
		<Cel key2={roxy ? 'hlSparks' : 'hlSmoke'} frame={u*16} x={target.x} y={target.y}
			width={unit*(.48+u*.54)} tint={lamp} alpha={1-u} blendMode="add" />
	{/if}
</Container>
