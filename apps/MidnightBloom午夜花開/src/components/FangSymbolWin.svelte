<script lang="ts" module>
	import { stateGame } from '../game/stateGame.svelte';
	// 12-20: the Wild's win rig follows the chosen hostess
	export const fangWinKey = (name: string) => (name === 'W' && stateGame.hostess === 'isolde' ? 'fangWinWIsolde' : `fangWin${name}`);
	type FangSymbolRig = { findAnimation: (name: string) => { duration: number } | null };
	export const hasFangSpineIdle = (assets: Record<string, unknown> | undefined, name: string) =>
		/^(H[1-4]|W|S)$/.test(name) && // 12-20: every high symbol has its own idle in the bloomWins rigs
		!!(assets?.[fangWinKey(name)] as FangSymbolRig | undefined)?.findAnimation('idle')?.duration;
</script>

<script lang="ts">
	import { onMount } from 'svelte';
	import { stateBet } from 'state-shared';
	import { BaseSprite, getContextApp, SpineProvider, Sprite } from 'pixi-svelte';
	import type { Texture } from 'pixi.js';
	import { cutFrames, FLIPBOOKS } from '../game/flipbook';
	import BloomSymbolAccents from './BloomSymbolAccents.svelte';
	import FangPrizeActor from './FangPrizeActor.svelte';
	import FangWinPose from './FangWinPose.svelte';
	import { SYMBOL_SIZE } from '../game/constants';
	import { FANG_WIN_MS } from '../game/fangActing';
	import { winTimeScale } from '../game/timeScale';
	import type { getSymbolInfo } from '../game/utils';

	const props: {
		symbolName: string;
		symbolInfo: ReturnType<typeof getSymbolInfo>;
		landing?: boolean;
		idle?: boolean;
		previewProgress?: number;
		oncomplete?: () => void;
	} = $props();

	const app = getContextApp();
	const key = $derived(fangWinKey(props.symbolName));
	const data = $derived(app.stateApp.loadedAssets?.[key] as FangSymbolRig | undefined);
	const animation = $derived(props.idle ? 'idle' : props.landing ? 'land' : 'win');
	const clipDuration = $derived(data?.findAnimation(animation)?.duration ?? 0);
	const width = $derived(SYMBOL_SIZE * props.symbolInfo.sizeRatios.width);
	const height = $derived(SYMBOL_SIZE * props.symbolInfo.sizeRatios.height);
	let age = $state(0);
	let reduced = $state(false);
	let light = $state.raw<Texture[]>([]);
	const duration = $derived(clipDuration ? clipDuration * 1000 : props.landing ? 750 : FANG_WIN_MS);
	const phase = $derived(Math.max(0, Math.min(1, props.previewProgress ?? age / duration)));
	// 12-12 (user: a winning symbol must not look like it turns into another picture): the reel art IS the rig's rest
	// pose now (design/bake_static_from_rigs.py), and every clip starts and ends on that pose, so the rig takes over
	// whole on its first frame and hands back whole on its last — no cross-fade. The old fade (in over 8.5%, out over
	// 13%) laid the resting card under a rig that was already moving, which is what read as a picture swap.
	const weight = 1;
	const restAlpha = 0;
	const tones: Record<string, { color: number; rise: number; settle: number }> = {
		H1: { color: 0xe6b8ff, rise: .16, settle: .75 },
		H2: { color: 0xff7ab8, rise: .24, settle: .76 },
		H3: { color: 0x9dff5a, rise: .15, settle: .70 },
		H4: { color: 0xff5470, rise: .12, settle: .72 },
		W: { color: 0xffc8f0, rise: .19, settle: .72 },
		S: { color: 0xa8f0ff, rise: .15, settle: .72 },
	};
	const tone = $derived(tones[props.symbolName]);
	const pulse = $derived.by(() => {
		if (!tone || reduced || props.landing || props.idle) return null;
		const returning = phase >= tone.settle;
		const elapsed = (phase - (returning ? tone.settle : tone.rise)) * duration;
		const frame = Math.floor(elapsed * FLIPBOOKS.winBloom.fps / 1000);
		return light[frame] ? { texture: light[frame], alpha: returning ? .23 : .40 } : null;
	});

	// 2026-12-19 (user: when a Scatter lands, give it a faint light with the hit so it stands out): a soft warm
	// back-light swells with the impact and fades over the landing. Behind the symbol, additive, no ring or sparkle.
	const scatterGlow = $derived.by(() => {
		if (!props.landing || props.symbolName !== 'S') return 0;
		const t = age / duration;
		const rise = Math.min(1, t / .1);
		const fall = t < .25 ? 1 : Math.max(0, 1 - (t - .25) / .75);
		return rise * fall * fall;
	});

	onMount(() => {
		const preference = matchMedia('(prefers-reduced-motion: reduce)');
		const updatePreference = () => { reduced = preference.matches; };
		updatePreference();
		if (tone && !props.landing && !props.idle) {
			light = cutFrames(app.stateApp.loadedAssets?.winFxBloom as Texture | undefined, FLIPBOOKS.winBloom);
		}
		preference.addEventListener('change', updatePreference);
		const speed = props.landing ? (stateBet.isTurbo ? 1.35 : 1) : props.idle ? 1 : winTimeScale();
		const start = performance.now();
		const ticker = app.stateApp.pixiApplication!.ticker;
		const advance = () => { age = Math.min(duration, (performance.now() - start) * speed); };
		let done: ReturnType<typeof setTimeout> | undefined;
		if (props.previewProgress === undefined) {
			ticker.add(advance);
			done = setTimeout(() => {
				ticker.remove(advance);
				age = duration;
				props.oncomplete?.();
			}, duration / speed);
		}
		return () => {
			ticker.remove(advance);
			clearTimeout(done);
			preference.removeEventListener('change', updatePreference);
			for (const frame of light) frame.destroy(false);
		};
	});
</script>

{#if scatterGlow > .01}
	<Sprite key="fxGlow" anchor={.5} width={width * 1.55} height={height * 1.4} tint={0xffc46b}
		alpha={.5 * scatterGlow} blendMode="add" />
	<Sprite key="fxGlow" anchor={.5} width={width * .95} height={height * .85} tint={0xfff0c8}
		alpha={.28 * scatterGlow} blendMode="add" />
{/if}
{#if pulse}
	<BaseSprite texture={pulse.texture} anchor={.5} width={width * 1.45} height={height * .83}
		y={height * .22} tint={tone.color} alpha={pulse.alpha} blendMode="add" />
{/if}
{#if clipDuration}
	<Sprite key={props.symbolInfo.assetKey} {width} {height} anchor={0.5} alpha={reduced ? 1 : restAlpha} />
	{#if !reduced}
		<SpineProvider {key} {width} {height} alpha={weight} autoUpdate={false}>
			{#key animation}
				<FangWinPose {animation} time={phase * clipDuration} mix={1} />
			{/key}
		</SpineProvider>
	{/if}
{:else}
	<FangPrizeActor symbolName={props.symbolName} symbolInfo={props.symbolInfo} progress={phase} {reduced} />
{/if}

{#if !props.idle && !props.landing && !reduced}
	<BloomSymbolAccents name={props.symbolName} {phase} size={Math.min(width, height)} />
{/if}
