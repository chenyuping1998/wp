<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, getContextApp, getContextSpine, Graphics, Sprite } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { bloomBoard, CAST_RELEASE_MS, trackCastOrigin } from '../game/bloomBoard.svelte';
	import type { HostessId } from '../game/hostessPlay.svelte';

	const props: { hostess: HostessId; pulseAt: number; placement: { x: number; y: number; scale: number } } = $props();
	const app = getContextApp();
	const skeleton = getContextSpine().skeleton;
	const tip = skeleton.findBone('propTip');
	const flower = skeleton.findSlot('flower');
	const liquid = skeleton.findSlot('vial_liquid');
	let x = $state(0), y = $state(0), seconds = $state(0), now = $state(0), reduced = $state(false);
	const clamp = (n: number) => Math.max(0, Math.min(1, n));

	onMount(() => {
		if (!tip) return;
		const preference = matchMedia('(prefers-reduced-motion: reduce)');
		const updatePreference = () => { reduced = preference.matches; };
		updatePreference();
		preference.addEventListener('change', updatePreference);
		const ticker = app.stateApp.pixiApplication!.ticker;
		const track = trackCastOrigin(() => ({
			x: props.placement.x + tip.worldX * props.placement.scale,
			y: props.placement.y + tip.worldY * props.placement.scale,
		}));
		const advance = () => {
			if (document.hidden) return;
			x = tip.worldX;
			y = tip.worldY;
			seconds += ticker.deltaMS / 1000;
			now = performance.now();
			const glow = energy;
			if (flower) flower.color.set(1 - .25 * glow, 1 - .61 * glow, 1 - .06 * glow, 1);
			if (liquid) liquid.color.a = glow * .96;
		};
		ticker.add(advance);
		return () => {
			ticker.remove(advance);
			track();
			preference.removeEventListener('change', updatePreference);
		};
	});

	const cast = $derived(bloomBoard.cast?.hostess === props.hostess ? bloomBoard.cast : null);
	const castAge = $derived(cast ? (now - cast.at) * cast.speed : -1);
	const charge = $derived(clamp(castAge / CAST_RELEASE_MS));
	const burstAge = $derived(cast?.releaseAt != null ? Math.max(0, (now - cast.releaseAt) * cast.speed) : -1);
	const bursting = $derived(burstAge >= 0 && burstAge < 510);
	const burstProgress = $derived(clamp(burstAge / 510));
	const recoil = $derived(bursting ? (1 - burstProgress) ** 2 : 0);
	const reactionAge = $derived(now - props.pulseAt);
	const reaction = $derived(clamp(reactionAge / 160) * (1 - clamp((reactionAge - 520) / 570)));
	const charging = $derived(castAge >= 0 && burstAge < 0);
	const energy = $derived(Math.max(charging ? charge : recoil, reaction));
	const isolde = $derived(props.hostess === 'isolde');
	const tint = $derived(isolde ? 0x97ffe0 : 0xffa6da);
	const motes = Array.from({ length: 12 }, (_, i) => i);
	const smoke = $derived.by(() => Array.from({ length: 13 }, (_, i) => {
		const extra = i >= 7;
		const t = (seconds * (extra ? 1.03 : .64) + i / (extra ? 6 : 7)) % 1;
		const rise = t * (93 + energy * 100 + recoil * 40);
		return {
			x: (-14 - recoil * 70) * t + Math.sin(t * 9 + i * 1.1) * (17 + energy * 32) * t,
			y: -rise,
			w: 13 + (59 + energy * 63) * t,
			h: 12 + (31 + energy * 38) * t,
			r: -.53 + Math.sin(t * 5 + i) * .5,
			a: Math.sin(Math.PI * t) ** 1.3 * (extra ? energy * .83 : .48 + energy * .36),
			tint: extra ? 0x86edec : 0xbdf4a3,
		};
	}));

	// The library's vine/petal heads and water jet guide the motion. The effects use the greenhouse's own textures.
	function drawPetals(g: PixiGraphics) {
		for (const i of motes) {
			const age = (burstAge - i * 9) / 396;
			if (age <= 0 || age >= 1) continue;
			const distance = (36 + (i % 5) * 17) * (1 - (1 - age) ** 2);
			const angle = -1.7 + i * .57;
			const cx = Math.cos(angle) * distance - 39 * age;
			const cy = Math.sin(angle) * distance * .72 - 29 * age + 15 * age ** 2;
			const spin = angle + age * 3.4;
			const dx = Math.cos(spin) * (7 + i % 4 * 2.2);
			const dy = Math.sin(spin) * (7 + i % 4 * 2.2);
			const curl = .34 + .29 * Math.sin(age * 15 + i);
			g.moveTo(cx - dx, cy - dy)
				.quadraticCurveTo(cx + dy * curl, cy - dx * curl, cx + dx, cy + dy)
				.quadraticCurveTo(cx - dy * .9, cy + dx * .9, cx - dx, cy - dy)
				.closePath().fill({ color: [0xf4a3cb, 0xd36aa4, 0xffdabd][i % 3], alpha: (1 - age) * .94 });
		}
	}
</script>

{#if tip && !reduced}
	<Container {x} {y}>
		{#if isolde}
			{#each smoke as puff, i (i)}
				<Sprite key="bloomMist" anchor={.5} x={puff.x} y={puff.y} width={puff.w} height={puff.h}
					rotation={puff.r} tint={puff.tint} alpha={puff.a} />
			{/each}
		{/if}
		{#if energy > .01}
			<Sprite key="bloomGlow" anchor={.5} width={52 + energy * 126} height={52 + energy * 126}
				{tint} alpha={energy * .64} />
			<Sprite key="bloomGlow" anchor={.5} width={26 + energy * 54 + recoil * 72} height={26 + energy * 54 + recoil * 72}
				tint={0xfffaf1} blendMode="add" alpha={Math.min(1, energy * .68 + recoil * .55)} />
		{/if}
		{#if charging}
			{#each motes as i (i)}
				{@const angle = i * Math.PI / 6 + castAge * .014}
				{@const radius = 94 - 76 * charge}
				{@const size = 11 + i % 3 * 6}
				<Sprite key={isolde ? 'bloomBubble1' : 'bloomGlow'} anchor={.5}
					x={Math.cos(angle) * radius} y={Math.sin(angle) * radius * .68}
					width={size} height={size} {tint} alpha={charge * .94} />
			{/each}
		{/if}
		{#if bursting}
			{#if isolde}
				<Sprite key="bloomSplash" anchor={{ x: .5, y: .82 }} x={-8} y={-6} rotation={-.64}
					width={72 + 129 * burstProgress} height={52 + 103 * burstProgress} alpha={recoil * .9} />
				{#each motes as i (i)}
					{@const t = clamp((burstAge - i * 12) / 366)}
					{@const size = (7 + i % 4 * 5) * (1 + t * .55)}
					<Sprite key="bloomBubble1" anchor={.5} x={-(44 + i % 5 * 18) * t + Math.sin(i * 2 + t * 7) * t * 28}
						y={-(66 + i % 6 * 13) * t + 22 * t ** 2} width={size} height={size}
						tint={i % 2 ? 0xc7ff9a : 0xa9fff2} alpha={Math.sin(Math.PI * t) ** .6} />
				{/each}
			{:else}
				{#each [-1.04, -.43, .58] as angle (angle)}
					{@const length = 39 + 119 * Math.sin(Math.PI * burstProgress / 2)}
					<Sprite key="bloomVineTop" anchor={{ x: .5, y: .96 }} rotation={angle - burstProgress * .45}
						width={length * .44} height={length}
						alpha={Math.min(1, 8 * burstProgress) * (1 - burstProgress) ** .75} />
				{/each}
				<Graphics draw={drawPetals} />
			{/if}
		{/if}
	</Container>
{/if}
