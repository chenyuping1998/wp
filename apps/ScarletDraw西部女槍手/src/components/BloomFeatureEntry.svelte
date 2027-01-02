<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, Graphics, SpineProvider, Sprite, getContextSpine } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { getContext } from '../game/context';
	import { FEATURE_ENTRY, FEATURE_EXIT, entryEase, spellArc } from '../game/bloomFeatureEntry';
	import type { HostessId } from '../game/hostessPlay.svelte';
	import type { CastPoint } from '../game/bloomBoard.svelte';
	import FangWinPose from './FangWinPose.svelte';

	const props: { hostess: HostessId; direction: 'enter' | 'exit'; oncover: () => void; oncomplete: () => void } = $props();
	const context = getContext();
	const size = $derived(context.stateLayoutDerived.canvasSizes());
	const returning = $derived(props.direction === 'exit');
	const plan = $derived((returning ? FEATURE_EXIT : FEATURE_ENTRY)[props.hostess]);
	const scarlett = $derived(props.hostess === 'scarlett');
	const portrait = $derived(size.width / size.height < 1.16);
	const unit = $derived(Math.min(size.width, size.height));
	const diagonal = $derived(Math.hypot(size.width, size.height));
	const accent = $derived(scarlett ? 0xc7a0ed : 0x9af8be);
	const warm = $derived(scarlett ? 0xffdcf0 : 0xf6ffe0);
	const backdrop = $derived(scarlett ? 0x271835 : 0x122b29);
	const board = $derived.by(() => {
		const l = context.stateLayoutDerived.mainLayout();
		const b = context.stateGameDerived.boardLayout();
		return {
			x: l.x + (b.x - l.width / 2 - b.width * b.scale * .08) * l.scale,
			y: l.y + (b.y - l.height / 2 + b.height * b.scale * .09) * l.scale,
			w: b.width * b.scale * l.scale,
			h: b.height * b.scale * l.scale,
		};
	});
	const staging = $derived.by(() => {
		const scale = Math.min(size.width / (portrait ? 595 : 1070), size.height / 575);
		return {
			x: size.width * (scarlett ? .71 : .75),
			y: size.height * (portrait ? .14 : .05) + 921.6 * scale,
			scale,
		};
	});
	const trailSteps = Array.from({ length: 12 }, (_, i) => 11 - i);
	const veilSteps = Array.from({ length: 9 }, (_, i) => i);
	const dustSteps = Array.from({ length: 14 }, (_, i) => i);

	let elapsed = $state(0);
	let reduced = $state(false);
	let tip = $state<CastPoint>();
	let launch = $state<CastPoint>();
	const coverAt = $derived(reduced ? 410 : plan.cover);
	const revealAt = $derived(reduced ? 520 : plan.reveal);
	const endAt = $derived(reduced ? 930 : plan.end);
	const ease = (from: number, to: number, time = elapsed) => entryEase((time - from) / (to - from));
	const fadeOut = $derived(1 - ease(revealAt, endAt));
	const castIn = $derived(ease(0, 245));
	const actorAlpha = $derived(reduced ? 0 : castIn * (1 - ease(plan.impact - 70, plan.cover + 370)));
	const wash = $derived(ease(reduced ? 100 : plan.impact - 170, coverAt) * fadeOut);
	const spread = $derived(ease(plan.release + 30, plan.cover + 460));
	const charge = $derived(ease(plan.bloom, plan.release) * (1 - ease(plan.release, plan.release + 300)));
	const arrival = $derived(ease(plan.impact - 55, plan.impact + 90) * (1 - ease(plan.impact + 100, plan.cover + 460)));
	const answerAt = $derived(returning ? plan.release - 130 : plan.impact - 34);
	const boardAnswer = $derived(ease(answerAt, answerAt + 170) * (1 - ease(plan.cover, plan.reveal + 620)));
	const origin = $derived((returning ? tip : launch ?? tip) ??
		{ x: staging.x - 162 * staging.scale, y: staging.y - 760 * staging.scale });
	const time = $derived(elapsed / 1000);

	function sound(cue: 'featureDialogue' | 'featureExitDialogue' | 'shot' | 'posterCatch' | 'secondShot') {
		context.eventEmitter.broadcast({ type: 'soundBloom', cue, hostess: props.hostess });
	}

	onMount(() => {
		reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
		const started = performance.now();
		const clock = setInterval(() => { elapsed = Math.min(endAt, performance.now() - started); }, 16);
		const line = setTimeout(() => sound(returning ? 'featureExitDialogue' : 'featureDialogue'), reduced ? 155 : plan.line);
		const release = reduced ? undefined : setTimeout(() => sound(scarlett ? 'shot' : 'secondShot'), plan.release);
		const impact = reduced ? undefined : setTimeout(() => sound('posterCatch'), plan.impact);
		const cover = setTimeout(props.oncover, coverAt);
		const end = setTimeout(props.oncomplete, endAt);
		return () => {
			clearInterval(clock);
			for (const timer of [line, release, impact, cover, end]) clearTimeout(timer);
		};
	});

	function sample(spine: ReturnType<typeof getContextSpine>) {
		const hand = spine.skeleton.findBone('propTip');
		if (hand) {
			const point = { x: staging.x + hand.worldX * staging.scale, y: staging.y + hand.worldY * staging.scale };
			tip = point;
			if (!returning && !launch && elapsed >= plan.release) launch = point;
		}
		const flower = spine.skeleton.findSlot('flower');
		const liquid = spine.skeleton.findSlot('vial_liquid');
		if (flower) flower.color.set(1 - .23 * charge, 1 - .39 * charge, 1 - .05 * charge, 1);
		if (liquid) liquid.color.a = charge * .95;
	}

	function flight(t: number) {
		const a = returning ? board : origin;
		const b = returning ? origin : board;
		return spellArc(a, b, t, unit * (scarlett ? .23 : .11), unit * (scarlett ? .033 : -.018));
	}

	function drawShade(g: PixiGraphics) {
		g.rect(0, 0, size.width, size.height)
			.fill({ color: backdrop, alpha: reduced ? Math.max(.001, wash * .8) : Math.max(.001, castIn * fadeOut * .30 + wash * .21) });
	}
</script>

<Container zIndex={1000}>
	<Graphics eventMode="static" draw={drawShade} />
	{#if !reduced}
		<Sprite key="bloomGlow" anchor={.5} x={staging.x - unit * .14} y={size.height * .42}
			width={unit * 1.12} height={unit * 1.36} tint={accent} alpha={.25 * actorAlpha} blendMode="add" />
		<Container x={staging.x} y={staging.y} scale={staging.scale} alpha={actorAlpha}>
			<SpineProvider key={scarlett ? 'scarlettHostess' : 'delilahHostess'} autoUpdate={false}>
				<FangWinPose animation="cast" time={Math.min(1.23, time * .46 + elapsed / plan.release * .25)} onpose={sample} />
			</SpineProvider>
		</Container>
		{#if tip && charge > .001}
			<Sprite key={scarlett ? 'bloomMagicVortex' : 'bloomMagicSmoke'} anchor={.5} x={tip.x} y={tip.y}
				width={unit * (.09 + .26 * charge)} height={unit * (.08 + .22 * charge)}
				rotation={time * -1.9} tint={accent} alpha={charge * .78} blendMode="add" />
			<Sprite key="bloomGlow" anchor={.5} x={tip.x} y={tip.y} width={unit * .19}
				height={unit * .19} tint={warm} alpha={charge * .79} blendMode="add" />
		{/if}

		{#if boardAnswer > .001}
			{@const flow = ease(answerAt, plan.reveal + 500)}
			{@const reach = returning ? 1 - .69 * flow : .27 + .89 * flow}
			<Sprite key={scarlett ? 'bloomMagicVortex' : 'bloomMagicSmoke'} anchor={.5}
				x={board.x} y={board.y - board.h * flow * .14} width={board.w * reach * 1.5}
				height={board.h * reach * (scarlett ? .8 : 1.15)}
				rotation={(returning ? -1 : 1) * time * (scarlett ? -.65 : .25)}
				tint={accent} alpha={boardAnswer * .57} blendMode={scarlett ? 'add' : 'normal'} />
			<Sprite key="bloomGlow" anchor={.5} x={board.x - board.w * .22} y={board.y - board.h * .16}
				width={board.w * .64} height={board.h * .72}
				tint={accent} alpha={boardAnswer * (.14 + arrival * .25)} blendMode="add" />
			<Sprite key="bloomGlow" anchor={.5} x={board.x + board.w * .3} y={board.y + board.h * .06}
				width={board.w * .66} height={board.h * .64}
				tint={warm} alpha={boardAnswer * (.13 + arrival * .18)} blendMode="add" />
		{/if}

		<!-- The core follows the path tangent. Wider outer wisps curl away from it as they lose momentum. -->
		{#each trailSteps as i (i)}
			{@const age = elapsed - plan.release - i * 26}
			{@const span = plan.impact - plan.release}
			{@const phase = entryEase(age / span)}
			{@const spent = ease(span, span + 385, age)}
			{@const alpha = ease(0, 62, age) * (1 - spent) * fadeOut}
			{#if alpha > .001}
				{@const p = flight(phase)}
				{@const curl = Math.sin(i * 1.8 - time * 7.1) * unit * (.04 + .085 * spent) * Math.sin(Math.PI * phase)}
				{@const x = p.x - Math.sin(p.angle) * curl + Math.cos(p.angle) * spent * unit * .09}
				{@const y = p.y + Math.cos(p.angle) * curl - spent * unit * (scarlett ? .045 : .14)}
				{@const length = unit * (.15 + i * .021 + phase * .09 + spent * .13)}
				<Sprite key={scarlett ? 'bloomMagicVortex' : 'bloomMagicSmoke'} anchor={.5}
					{x} {y} width={length * (scarlett ? 1.48 : 1.12)} height={length * (scarlett ? .54 : .65)}
					rotation={p.angle + .36 * Math.sin(i + time * 3.7)} tint={i % 3 ? accent : warm}
					blendMode={scarlett ? 'add' : 'normal'} alpha={alpha * (scarlett ? .56 : .62)} />
				{#if i < 7}
					<Sprite key="bloomGlow" anchor={.5} {x} {y} width={unit * (.22 - i * .014)}
						height={unit * (.075 - i * .006)} rotation={p.angle}
						tint={i < 2 ? warm : accent} blendMode="add" alpha={alpha * (.85 - i * .085)} />
				{/if}
			{/if}
		{/each}
		{#if arrival > .001}
			{@const target = returning ? origin : board}
			<Sprite key="bloomGlow" anchor={.5} x={target.x} y={target.y}
				width={unit * (returning ? .38 : .68)} height={unit * (returning ? .33 : .51)}
				tint={warm} blendMode="add" alpha={arrival * .72} />
			{#each dustSteps as i (i)}
				{@const age = elapsed - plan.impact - i * 11}
				{@const t = ease(0, 530, age)}
				{@const dim = ease(0, 72, age) * (1 - ease(130, 530, age))}
				{#if dim > .001}
					{@const angle = i * 2.39996 + time * (scarlett ? -.51 : .22)}
					{@const reach = unit * (returning ? .21 : .47) * (.58 + i % 4 * .17) * t}
					<Sprite key="bloomGlow" anchor={.5} x={target.x + Math.cos(angle) * reach}
						y={target.y + Math.sin(angle) * reach * .65 - t * unit * .095}
						width={unit * (.012 + i % 3 * .005)} height={unit * (.009 + i % 3 * .004)}
						rotation={angle} tint={i % 3 ? accent : warm} blendMode="add" alpha={dim * .8 * fadeOut} />
				{/if}
			{/each}
		{/if}

		<!-- Textured foreground carries both backgrounds through the same continuously moving veil. -->
		{#if wash > .001}
			{@const centreX = board.x + (returning ? 1 : -1) * spread * unit * .17}
			<Sprite key={scarlett ? 'bloomMagicVortex' : 'bloomMagicSmoke'} anchor={.5} x={centreX} y={board.y}
				width={diagonal * (.23 + spread * 1.08)} height={diagonal * (.19 + spread * .79)}
				rotation={time * (scarlett ? -.57 : .27)} tint={accent}
				blendMode={scarlett ? 'add' : 'normal'} alpha={wash * (scarlett ? .66 : .61)} />
			{#each veilSteps as i (i)}
				{@const outward = ease(plan.impact - 100 + i * 19, plan.cover + 530 + i * 26)}
				{@const ring = i * 2.39996 + time * (scarlett ? -.29 : .12)}
				{@const x = centreX + Math.cos(ring) * size.width * .61 * outward}
				{@const y = board.y + Math.sin(ring) * size.height * .45 * outward - outward * unit * .15}
				{@const radius = unit * (.30 + outward * (.66 + i % 3 * .13))}
				<Sprite key={scarlett && i % 2 ? 'bloomMagicVortex' : 'bloomMagicSmoke'} anchor={.5}
					{x} {y} width={radius} height={radius * (scarlett ? .78 : .67)}
					rotation={ring * .71} tint={i % 3 ? accent : warm}
					alpha={outward * wash * (scarlett ? .33 : .43)} />
			{/each}
			<Sprite key="bloomGlow" anchor={.5} x={centreX} y={board.y}
				width={diagonal * (.29 + spread * .55)} height={diagonal * (.23 + spread * .45)}
				tint={accent} alpha={wash * .43} blendMode="add" />
		{/if}
	{/if}
</Container>
