<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, Graphics, Sprite } from 'pixi-svelte';
	import { getContext } from '../game/context';
	import { featureScaled } from '../game/timeScale';
	import { TRANSITION_MS } from '../game/transitionFlag';
	import { UI_COLORS } from '../game/palette';

	/**
	 * The dungeon's gate (design/build_stage.py) between the base game and the free games: two leaves run in from the sides
	 * and shut with a blow that shakes the screen and brings dust off the vault; behind them the scene is changed; then they
	 * draw apart. 12-26: it was a grid of black squares filling up.
	 */
	const props: { onblack?: () => void; onclear?: () => void; oncomplete: () => void } = $props();
	const context = getContext();
	const enter = featureScaled(TRANSITION_MS.in);
	const hold = featureScaled(TRANSITION_MS.hold);
	const exit = featureScaled(TRANSITION_MS.out);
	const clear = enter + hold;
	const end = clear + exit;
	const LEAF = { w: 272, h: 300 };
	/** grit off the vault and out of the seam: [x from the middle, y, speed across, speed down], in dots and dots a second */
	const GRIT = Array.from({ length: 46 }, (_, i) => {
		const seam = i % 2 === 0;
		return { x: seam ? 0 : ((i * 97) % 480) - 240, y: seam ? ((i * 53) % 280) - 140 : -150, vx: seam ? (((i * 31) % 100) / 100 - 0.5) * 260 : 0, vy: seam ? -40 + ((i * 17) % 60) : 60 + ((i * 23) % 90), size: 1 + (i % 3), tint: [0xe7d8bc, 0xd4c4a9, 0xa0918a, 0x747486][i % 4] };
	});
	let now = $state(0);

	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const dot = $derived(Math.max(canvas.width / 512, canvas.height / 288));
	/** how far apart the leaves are, 0 shut, 1 out of sight */
	const apart = $derived(now < enter ? 1 - (now / enter) ** 2.2 : now < clear ? 0 : Math.min(1, (now - clear) / exit) ** 1.8);
	const since = $derived((now - enter) / 1000);
	const jolt = $derived(since < 0 || since > 0.34 ? 0 : (1 - since / 0.34) * 5);
	const reach = $derived(Math.ceil(canvas.width / 2 / dot) + 70);
	const shift = $derived(Math.round(apart * reach) * dot);
	const shake = $derived({ x: Math.round(Math.sin(since * 92) * jolt * 0.5) * dot, y: Math.round(Math.cos(since * 70) * jolt) * dot });

	onMount(() => {
		let black = false;
		let clearSent = false;
		let raf = 0;
		const start = performance.now();
		const sound = (name: 'gate_shut' | 'door_slide', volume: number, at: number) => context.eventEmitter.broadcast({ type: 'soundCue', name, volume, at });
		// (the cue's first 10 ms are its attack)
		sound('gate_shut', 0.9, start + enter - 10);
		sound('door_slide', 0.55, start + clear);
		const tick = (time: number) => {
			now = time - start;
			if (!black && now >= enter) {
				black = true;
				props.onblack?.();
			}
			if (!clearSent && now >= clear) {
				clearSent = true;
				props.onclear?.();
			}
			if (now >= end) props.oncomplete();
			else raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});
</script>

<Container zIndex={100} x={canvas.width / 2 + shake.x} y={canvas.height / 2 + shake.y}>
	<!-- the dark between the leaves as they close, so the scene is gone before they meet -->
	<Graphics
		alpha={now < enter ? Math.floor((1 - apart) * 5) / 5 : now < clear ? 1 : Math.floor((1 - apart) ** 3 * 5) / 5}
		draw={(g) => {
			g.clear();
			g.rect(-canvas.width, -canvas.height, canvas.width * 2, canvas.height * 2).fill(UI_COLORS.inkDeep);
		}}
	/>
	{#each [-1, 1] as side (side)}
		<Container x={side * shift}>
			<!-- the wall beyond a screen wider than the gate -->
			<Graphics
				draw={(g) => {
					g.clear();
					g.rect(side < 0 ? -canvas.width - LEAF.w * dot : LEAF.w * dot, -canvas.height, canvas.width, canvas.height * 2).fill(UI_COLORS.inkDeep);
				}}
			/>
			<Sprite key={side < 0 ? 'lkGateL' : 'lkGateR'} anchor={{ x: side < 0 ? 1 : 0, y: 0.5 }} scale={dot} />
		</Container>
	{/each}
	<Graphics
		draw={(g) => {
			g.clear();
			if (since < 0 || since > 0.9) return;
			for (const grit of GRIT) {
				const x = Math.round(grit.x + grit.vx * since * (1 - since * 0.5));
				const y = Math.round(grit.y + grit.vy * since + 260 * since * since);
				const size = Math.max(1, grit.size - Math.floor(since * 2.4));
				g.rect(x * dot, y * dot, size * dot, size * dot).fill(grit.tint);
			}
		}}
	/>
</Container>
