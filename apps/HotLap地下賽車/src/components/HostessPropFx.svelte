<script lang="ts">
	// What leaves her hand. Roxy: sparks grind off and trail down. Jade: the valve hisses, frost streams off sideways.
	import Cel from './Cel.svelte';
	import BoostFlash from './BoostFlash.svelte';
	import { onMount } from 'svelte';
	import { Container, Sprite, getContextApp, getContextSpine, Graphics } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { bloomBoard, CAST_RELEASE_MS, trackCastOrigin } from '../game/bloomBoard.svelte';
	import type { HostessId } from '../game/hostessPlay.svelte';

	const props: { hostess: HostessId; pulseAt: number; placement: { x: number; y: number; scale: number } } = $props();
	const app = getContextApp();
	const tip = getContextSpine().skeleton.findBone('propTip');
	let x = $state(0), y = $state(0), now = $state(0), reduced = $state(false);
	const clamp = (n: number) => Math.max(0, Math.min(1, n));

	onMount(() => {
		if (!tip) return;
		reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
		const ticker = app.stateApp.pixiApplication!.ticker;
		const track = trackCastOrigin(() => ({
			x: props.placement.x + tip.worldX * props.placement.scale,
			y: props.placement.y + tip.worldY * props.placement.scale,
		}));
		const advance = () => {
			if (document.hidden) return;
			x = tip.worldX;
			y = tip.worldY;
			now = performance.now();
		};
		ticker.add(advance);
		return () => { ticker.remove(advance); track(); };
	});

	const cast = $derived(bloomBoard.cast?.hostess === props.hostess ? bloomBoard.cast : null);
	const castAge = $derived(cast ? (now - cast.at) * cast.speed : -1);
	const burstAge = $derived(cast?.releaseAt != null ? Math.max(0, (now - cast.releaseAt) * cast.speed) : -1);
	const charge = $derived(castAge >= 0 && burstAge < 0 ? clamp(castAge / CAST_RELEASE_MS) : 0);
	const recoil = $derived(burstAge >= 0 ? (1 - clamp(burstAge / 480)) ** 1.4 : 0);
	const reactionAge = $derived(now - props.pulseAt);
	const reaction = $derived(clamp(reactionAge / 160) * (1 - clamp((reactionAge - 520) / 570)));
	// A second discharge belongs to the open palm, before the idle
	// bottle returns. Do not keep spraying after her arm comes down.
	const echo = $derived.by(() => {
		if (!cast?.volleyMs || bloomBoard.falls.length < 2) return 0;
		const last = bloomBoard.falls[bloomBoard.falls.length-1];
		if (last.at <= cast.at) return 0;
		return Math.sin(Math.PI * clamp((now-last.at)/(155*bloomBoard.skillScale)));
	});
	const energy = $derived(Math.max(charge, recoil, reaction, echo*.78));
	const jade = $derived(props.hostess === 'jade');
	// Compress the light around the grip. Let the narrow discharge run
	// along the launch direction before the board takes over the trail.
	const punch = $derived(burstAge < 0 ? 0 : (1-clamp(burstAge/204))**2);
	const jet = $derived(Math.max(punch, echo*.66));

	function drawSparks(g: PixiGraphics) {
		g.clear();
		if (energy < .02) return;
		for (let i = 0; i < 32; i++) {
			const life = (now / 420 + i * .382) % 1, seed = Math.sin(i * 91.7) * .5 + .5;
			const v = 64 + 196 * seed, a = 1.9 + seed * 1.1;
			const px = Math.cos(a) * v * life, py = Math.sin(a) * v * .5 * life + 150 * life * life;
			const qx = px - Math.cos(a) * v * .09, qy = py - Math.sin(a) * v * .05 - 24 * life;
			g.moveTo(qx, qy).lineTo(px, py).stroke({ color: life < .4 ? 0xfff0c4 : 0xff8a26, width: 3.4 * (1 - life) + .6, alpha: energy * (1 - life), cap: 'round' });
		}
	}
	// A brief reflection rolls off the metal tip between casts.
	const gleam = $derived(Math.sin(Math.PI * clamp(((now + (jade ? 1810 : 0)) % 5400) / 510)) ** 4);
</script>

{#if tip && !reduced && !cast && !energy && gleam > .01}
	<Container {x} {y} alpha={gleam*.84} rotation={jade ? -.25 : -.08} eventMode="none">
		<Sprite key="fxGlow" anchor={.5} width={86} height={64} tint={jade ? 0x67d9ff : 0xffaa4f} blendMode="add" />
		<Sprite key="hlLightTrail" anchor={.5} width={106} height={14} blendMode="add" />
		<Sprite key="hlLightTrail" anchor={.5} width={48} height={10} rotation={Math.PI/2} blendMode="add" />
	</Container>
{/if}
{#if tip && !reduced && energy > .01}
	<Container {x} {y}>
		<Sprite key="fxGlow" anchor={.5} x={jade ? -40 : 18} y={62} width={255} height={240}
			tint={jade ? 0x48cfff : 0xff722b} alpha={.38*energy*energy} blendMode="add"/>
		{@const frame = Math.floor(now * .024) % 16}
		<Cel key2={jade ? 'hlCoolant' : 'hlIgnition'} {frame} x={0} y={0} anchor={{x:.04,y:.5}}
			width={(jade ? 198 : 160) * energy} height={jade ? 108 : 86}
			rotation={jade ? 3.28 : 2.44} alpha={energy*(jade ? .81 : .85)} blendMode="add" />
		{#if jade}
			{#each [0, .5] as offset}
				{@const t = (now / 650 + offset) % 1}
				<Cel key2="hlSmoke" frame={t*16} x={-12-88*t} y={-76*t} width={65+105*t} height={54+83*t}
					tint={0x98dbff} alpha={energy*.56*Math.sin(Math.PI*t)} blendMode="add" />
			{/each}
		{:else}
			<Graphics draw={drawSparks} />
		{/if}
		{#if cast}
			<BoostFlash x={0} y={0} {jade} radius={76-11*charge**4+9*punch} {charge} release={burstAge/480} />
			{#if jet>.015}
				<Container rotation={jade ? 3.34 : 2.30} alpha={jet} eventMode="none">
					<Sprite key="hlLightTrail" x={92} anchor={.5} width={470} height={70}
						tint={jade ? 0x47dfff : 0xff9328} blendMode="add"/>
					{#each [-1,1] as side}
						<Sprite key="hlLightTrail" x={115} y={side*25} anchor={.5} width={360} height={14}
							rotation={side*.15} tint={jade ? 0xbbffff : 0xffe49a} blendMode="add"/>
					{/each}
				</Container>
			{/if}
		{:else if reaction>.01}
			<Cel key2={jade ? 'hlNitro' : 'hlSparks'} frame={reactionAge/45} x={-18} y={0}
				width={210} alpha={reaction*.73} blendMode="add" />
		{/if}
	</Container>
{/if}
