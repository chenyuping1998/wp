<script lang="ts" module>
	import { stateGame } from '../game/stateGame.svelte';
	// 12-20: the Wild's win rig follows the chosen hostess
	export const fangWinKey = (name: string) => (name === 'W' && stateGame.hostess === 'jade' ? 'fangWinWJade' : `fangWin${name}`);
	type FangSymbolRig = { findAnimation: (name: string) => { duration: number } | null };
	export const hasFangSpineIdle = (assets: Record<string, unknown> | undefined, name: string) =>
		/^(H[1-4]|W|S)$/.test(name) && // 12-20: every high symbol has its own idle in the bloomWins rigs
		!!(assets?.[fangWinKey(name)] as FangSymbolRig | undefined)?.findAnimation('idle')?.duration;
</script>

<script lang="ts">
	import { finish, burnish } from '../game/reelFinish';
	import { onMount } from 'svelte';
	import { stateBet } from 'state-shared';
	import { Container, getContextApp, SpineProvider, Sprite } from 'pixi-svelte';
	import BloomSymbolAccents from './BloomSymbolAccents.svelte';
	import FangWinPose from './FangWinPose.svelte';
	import { SYMBOL_SIZE } from '../game/constants';
	import { actingTrack, FANG_WIN_MS } from '../game/fangActing';
	import { winTimeScale } from '../game/timeScale';
	import { accents, seatTime } from '../game/skillTiming';
	import type { getSymbolInfo } from '../game/utils';

	const props: {
		symbolName: string;
		symbolInfo: ReturnType<typeof getSymbolInfo>;
		landing?: boolean;
		perform?: boolean;
		row?: number;
		idle?: boolean;
		previewProgress?: number;
		oncomplete?: () => void;
	} = $props();

	const app = getContextApp();
	const key = $derived(fangWinKey(props.symbolName));
	const data = $derived(app.stateApp.loadedAssets?.[key] as FangSymbolRig | undefined);
	// On an empty result play the actual mechanical action, without the win light,
	// scoring overlay, sound or payout callback. Scatter retains its traffic-light timing.
	const animation = $derived(props.idle ? 'idle' : props.landing && !props.perform ? 'land' : 'win');
	const clipDuration = $derived(data?.findAnimation(animation)?.duration ?? 0);
	const width = $derived(SYMBOL_SIZE * props.symbolInfo.sizeRatios.width);
	const height = $derived(SYMBOL_SIZE * props.symbolInfo.sizeRatios.height);
	let age = $state(0);
	let reduced = $state(false);
	const duration = $derived(clipDuration ? clipDuration * 1000 : props.landing ? 750 : FANG_WIN_MS);
	const phase = $derived.by(() => {
		const p = Math.max(0, Math.min(1, props.previewProgress ?? age / duration));
		if (!props.perform || reduced) return p;
		// Weight changes how quickly the part lifts and coasts. Keep both
		// endpoints fixed so every reel can hand back its rest pose on time.
		const bias = props.symbolName.startsWith('L') ? .038 : -.029;
		return p + bias * Math.sin(2*Math.PI*p) * Math.sin(Math.PI*p);
	});
	// 12-12 (user: a winning symbol must not look like it turns into another picture): the reel art IS the rig's rest
	// pose now (design/bake_static_from_rigs.py), and every clip starts and ends on that pose, so the rig takes over
	// whole on its first frame and hands back whole on its last — no cross-fade. The old fade (in over 8.5%, out over
	// 13%) laid the resting card under a rig that was already moving, which is what read as a picture swap.
	const weight = 1;
	const restAlpha = 0;
	const tones: Record<string, { color: number; rise: number; settle: number }> = {
		H1: { color: 0xff6a4a, rise: .16, settle: .75 },
		H2: { color: 0xffa04a, rise: .24, settle: .76 },
		H3: { color: 0xffd08a, rise: .15, settle: .70 },
		H4: { color: 0xd8e0e6, rise: .12, settle: .72 },
		W: { color: 0xff9a3d, rise: .19, settle: .72 },
		S: { color: 0xff4a36, rise: .15, settle: .72 },
	};
	const tone = $derived(tones[props.symbolName]);
	const direction = $derived(props.symbolName === 'H1' || props.symbolName === 'H4' ||
		props.symbolName === 'L2' || props.symbolName === 'L4' ? -1 : 1);
	const showAct = $derived(!reduced && !props.idle && (props.perform || !props.landing));
	const apex = $derived(props.symbolName.startsWith('L') ? (accents[props.symbolName]?.[0] ?? .36)/1.7 : .28);
	const seat = $derived((seatTime[props.symbolName] ?? 1.19)/1.7);
	const bounce = $derived(showAct ? actingTrack(phase,
		[[0,0],[.08,-.35],[apex,1],[seat-.14,.72],[seat,-.25],[seat+.083,.23],[1,0]]) : 0);
	const jump = $derived(showAct ? actingTrack(phase,
		[[0,0],[.08,-.16],[apex+.02,1],[seat-.13,.67],[seat,-.07],[seat+.086,.24],[1,0]]) : 0);
	const contact = $derived(showAct ? Math.max(0,1-Math.abs(phase-seat)/.068)**2 : 0);
	const roll = $derived(showAct ? actingTrack(phase,
		[[0,0],[.11,-.24],[.35,.85],[.59,-.61],[.81,.28],[1,0]]) : 0);
	const tier = $derived(tone ? 1 : .78);
	const lift = $derived(props.row===1 ? 5 : 13);
	const pulse = $derived.by(() => {
		if (!tone || reduced || props.landing || props.idle) return null;
		const returning = phase >= tone.settle;
		const elapsed = (phase - (returning ? tone.settle : tone.rise)) * duration;
		const u = elapsed / Math.min(520, duration * .25);
		return u > 0 && u < 1 ? Math.sin(Math.PI * u) * (returning ? .25 : .52) : 0;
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
		preference.addEventListener('change', updatePreference);
		const speed = props.perform ? (stateBet.isTurbo ? 2 : 1.32)
			: props.landing ? (stateBet.isTurbo ? 1.35 : 1) : props.idle ? 1 : winTimeScale();
		const row = Math.max(0, (props.row ?? 1) - 1);
		const stagger = props.perform ? (4-row) * (stateBet.isTurbo ? 18 : 34) : 0;
		const start = performance.now();
		const ticker = app.stateApp.pixiApplication!.ticker;
		const advance = () => { age = Math.min(duration, Math.max(0, performance.now() - start - stagger) * speed); };
		let done: ReturnType<typeof setTimeout> | undefined;
		if (props.previewProgress === undefined) {
			ticker.add(advance);
			done = setTimeout(() => {
				ticker.remove(advance);
				age = duration;
				props.oncomplete?.();
			}, stagger + duration / speed);
		}
		return () => {
			ticker.remove(advance);
			clearTimeout(done);
			preference.removeEventListener('change', updatePreference);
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
	<Sprite key="fxGlow" anchor={.5} width={width * 1.42} height={height * .65}
		y={height * .22} tint={tone.color} alpha={pulse} blendMode="add" />
{/if}
{#if contact > 0}
	<Sprite key="hlLightTrail" anchor={.5} y={height*.336} width={width*(1.04-contact*.26)}
		height={height*.105} tint={tone?.color ?? finish(props.symbolName)}
		alpha={contact*.87} blendMode="add" />
{/if}
<Container y={-jump*lift*tier} scale={{x:1+bounce*.18*tier+contact*.07,y:1+bounce*.24*tier-contact*.041}}
	rotation={roll*direction*.096*tier}>
{#if clipDuration}
	<Sprite key={props.symbolInfo.assetKey} {width} {height} anchor={0.5} tint={finish(props.symbolName)} alpha={reduced ? 1 : restAlpha} />
	{#if !reduced}
		<SpineProvider {key} {width} {height} alpha={weight} autoUpdate={false}>
			{#key animation}
				<FangWinPose {animation} time={phase * clipDuration} mix={1}
					onpose={spine => burnish(spine.skeleton.slots, props.symbolName, phase, !!props.landing)} />
			{/key}
		</SpineProvider>
	{/if}
{:else}
	<Sprite key={props.symbolInfo.assetKey} {width} {height} anchor={0.5} tint={finish(props.symbolName)} />
{/if}
	{#if showAct && (!props.landing || props.symbolName.startsWith('H'))}
		<BloomSymbolAccents name={props.symbolName} {phase} size={Math.min(width, height)} landing={!!props.landing} />
	{/if}
</Container>
