<script lang="ts">
	import { onMount } from 'svelte';
	import { BaseSprite, Container, Graphics, getContextApp } from 'pixi-svelte';
	import { Texture } from 'pixi.js';

	import { WOLF_FRAMES, type WolfClip } from '../game/actSheets';
	import { stageNow } from '../game/stageNow';

	/**
	 * The big bad wolf (sprites/brickHogs/cast/wolf), drawn frame by frame, feet at x, y, always facing left. Each new
	 * `seq` plays its clip once over `seconds`; a breath in is held until the breath out. At rest he stands still, and
	 * every few seconds goes through his idle drawings once.
	 */
	type Props = { x: number; y: number; height: number; pixelScale: number; act: WolfClip; seconds: number; seq: number; /** start again after this many seconds of rest */ repeat?: number };
	const props: Props = $props();
	const app = getContextApp();

	const STAND = 176;
	const IDLE = { every: 5.2, seconds: 1.1 };
	let time = $state(stageNow());
	let since = $state(0);
	let seen = -1;
	$effect(() => {
		if (props.seq === seen) return;
		seen = props.seq;
		since = stageNow();
	});
	onMount(() => {
		let raf = 0;
		const tick = () => {
			time = stageNow();
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});

	const key = $derived.by(() => {
		let t = Math.max(0, time - since) / 1000;
		if (props.repeat && props.act !== 'idle') t %= props.seconds + props.repeat;
		const n = WOLF_FRAMES[props.act];
		if (props.act !== 'idle' && (t < props.seconds || props.act === 'inhale')) return `bhWolf_${props.act}${Math.min(n - 1, Math.floor((t / props.seconds) * n))}`;
		const rest = (t - (props.act === 'idle' ? 0 : props.seconds)) % IDLE.every;
		const late = rest - (IDLE.every - IDLE.seconds);
		return `bhWolf_idle${late < 0 ? 0 : Math.min(WOLF_FRAMES.idle - 1, Math.floor((late / IDLE.seconds) * WOLF_FRAMES.idle))}`;
	});
	const texture = $derived.by(() => {
		const found = (app.stateApp.loadedAssets as Record<string, unknown> | undefined)?.[key];
		return found instanceof Texture ? found : Texture.EMPTY;
	});
	const dot = $derived.by(() => {
		const raw = (props.height / STAND) * props.pixelScale;
		return (raw >= 1 ? Math.floor(raw) : raw) / props.pixelScale;
	});
	const onPixel = (v: number) => Math.round(v * props.pixelScale) / props.pixelScale;
	const left = $derived(-Math.round((texture.defaultAnchor?.x ?? 0.5) * texture.frame.width));
	const top = $derived(-Math.round((texture.defaultAnchor?.y ?? 1) * texture.frame.height));
</script>

<Container label={`wolf:${props.act}`} x={onPixel(props.x)} y={onPixel(props.y)} scale={dot}>
	<Graphics
		draw={(g) => {
			g.clear();
			for (const [row, half] of [[-2, 28], [-1, 36], [0, 36], [1, 28]]) g.rect(-half, row, 2 * half, 1).fill({ color: 0x2b1a1e, alpha: 0.4 });
		}}
	/>
	<BaseSprite {texture} anchor={0} x={left} y={top} width={texture.frame.width} height={texture.frame.height} />
</Container>
