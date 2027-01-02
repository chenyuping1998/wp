<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, getContextApp, getContextSpine, Graphics, Sprite } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { bloomBoard, CAST_RELEASE_MS, trackCastOrigin } from '../game/bloomBoard.svelte';
	import { INK, inkBlot } from '../game/inkStroke';
	import type { HostessId } from '../game/hostessPlay.svelte';

	const props: { hostess: HostessId; pulseAt: number; placement: { x: number; y: number; scale: number } } = $props();
	const app = getContextApp();
	const skeleton = getContextSpine().skeleton;
	const tip = skeleton.findBone('propTip');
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
	const color = $derived(props.hostess === 'ruby' ? 0xe0764f : 0x2fb7a6);

	// Placeholder until her own machine is cut as a part: beads of ink gather at the tip, then flick off in an arc.
	function drawInk(g: PixiGraphics) {
		if (charging) {
			for (let i = 0; i < 6; i++) {
				const a = i * 1.047 + castAge * 0.006;
				const d = 62 * (1 - charge) + 12;
				inkBlot(g, Math.cos(a) * d, Math.sin(a) * d * 0.7, 4 + 5 * charge, i, color, charge * 0.9);
			}
			inkBlot(g, 0, 0, 6 + 16 * charge, seconds * 0.4, INK, 0.9 * charge);
		}
		if (bursting) {
			for (let i = 0; i < 9; i++) {
				const a = -2.7 + i * 0.3;
				const d = (70 + (i % 4) * 26) * (1 - (1 - burstProgress) ** 2);
				inkBlot(g, Math.cos(a) * d, Math.sin(a) * d * 0.8 + 46 * burstProgress ** 2, (11 - (i % 3) * 2.4) * (1 - burstProgress * 0.6), i, i % 3 ? color : INK, 1 - burstProgress);
			}
		}
	}
</script>

{#if tip && !reduced}
	<Container {x} {y}>
		{#if energy > .01}
			<Sprite key="bloomGlow" anchor={.5} width={52 + energy * 96} height={52 + energy * 96} tint={color} alpha={energy * .45} />
		{/if}
		<Graphics draw={drawInk} />
	</Container>
{/if}
