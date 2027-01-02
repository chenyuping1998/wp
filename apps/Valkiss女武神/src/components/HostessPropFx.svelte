<script lang="ts">
	// What leaves her hand. Sigrun: the spear head heats and embers climb off it. Freya: light runs round the rim of her shield, or lies in the hand she throws open.
	import { onMount } from 'svelte';
	import { Container, getContextApp, getContextSpine, Graphics, Sprite } from 'pixi-svelte';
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
	const recoil = $derived(burstAge >= 0 ? (1 - clamp(burstAge / 480)) ** 2 : 0);
	const reactionAge = $derived(now - props.pulseAt);
	const reaction = $derived(clamp(reactionAge / 160) * (1 - clamp((reactionAge - 520) / 570)));
	const energy = $derived(Math.max(charge, recoil, reaction));
	const freya = $derived(props.hostess === 'freya');

	function drawEmbers(g: PixiGraphics) {
		g.clear();
		if (energy < .02) return;
		g.poly([0, -30, 9, 4, 0, 16, -9, 4]).fill({ color: 0xfff0c8, alpha: energy * .75 });
		for (let i = 0; i < 14; i++) {
			const t = (now / 760 + i * .382) % 1, seed = Math.sin(i * 91.7) * .5 + .5;
			const px = (seed - .5) * 46 + Math.sin(t * 6 + i) * 11, py = -8 - (70 + 90 * seed) * t;
			g.moveTo(px, py + 9 * (1 - t)).lineTo(px + Math.cos(t * 6 + i) * 3, py).stroke({ color: t < .35 ? 0xfff0c8 : 0xf0802c, width: 3 * (1 - t) + .6, alpha: energy * (1 - t), cap: 'round' });
		}
	}
	function drawRim(g: PixiGraphics) {
		g.clear();
		if (energy < .02) return;
		// the shield as it hangs: an upright oval, leaning a little (design/build_valkiss_cast.py, freya)
		const head = -Math.PI / 2 + (now / 620) * Math.PI * 2, at = (a: number) => { const u = Math.cos(a) * 104, v = Math.sin(a) * 172; return [u * .978 - v * .21, u * .21 + v * .978] as const; };
		for (let i = 0; i < 16; i++) {
			const a = head - i * .1, [x0, y0] = at(a), [x1, y1] = at(a - .11);
			g.moveTo(x0, y0).lineTo(x1, y1).stroke({ color: i < 3 ? 0xfff6e2 : 0xffd884, width: 6 - i * .3, alpha: energy * .8 * (1 - i / 16), cap: 'round' });
		}
	}
</script>

{#if tip && !reduced && energy > .01}
	<Container {x} {y}>
		<Sprite key="bloomGlow" anchor={.5} width={40 + energy * 130} height={40 + energy * 130} tint={freya ? 0xffe0a0 : 0xff7a2c} alpha={energy * .6} blendMode="add" />
		{#if !freya || castAge < 0 || castAge > 1250}<Graphics draw={freya ? drawRim : drawEmbers} />{/if}
	</Container>
{/if}
