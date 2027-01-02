<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, Sprite, Text } from 'pixi-svelte';
	import { MainContainer } from 'components-layout';

	import { getContext } from '../game/context';
	import { housingInkLeft, housingInkRight, housingInkTop, housingInkBottom } from '../game/stateGame.svelte';

	import { fight } from '../game/fight.svelte';
	import { DISPLAY_FONT, DISPLAY_FONT_WEIGHT } from '../game/fonts';

	/**
	 * KO! / PERFECT! / CHALLENGER! / ROUND n / FIGHT! over the board's middle, above the reels (Game.svelte mounts it after the board) (animation brief §4 ③ ⑤).
	 * 12-19: the 第 4 批 word marks (hud/words, whole art px at the board's pixel size); ROUND writes its number
	 * in the display font to the right of the word. Typeset text stays as the fallback until a mark loads.
	 * Slams in: drawn large and stepped down to size in three hard steps.
	 */
	const context = getContext();
	const props = $derived({
		x: (housingInkLeft() + housingInkRight()) / 2,
		y: (housingInkTop() + housingInkBottom()) / 2,
		size: (housingInkRight() - housingInkLeft()) * 0.16,
		mainScale: context.stateLayoutDerived.mainLayout().scale,
	});

	let now = $state(performance.now());
	onMount(() => {
		let id = 0;
		const loop = () => {
			now = performance.now();
			id = requestAnimationFrame(loop);
		};
		id = requestAnimationFrame(loop);
		return () => cancelAnimationFrame(id);
	});
	let startedAt = 0;
	let lastSeq = -1;
	$effect(() => {
		const seq = fight.word?.seq ?? -1;
		if (seq !== lastSeq) {
			lastSeq = seq;
			startedAt = performance.now();
		}
	});
	const step = $derived(Math.min(3, Math.floor((now - startedAt) / 50)));
	const scale = $derived([1.8, 1.4, 1.1, 1][step]);
	const ko = $derived(fight.word?.text === 'KO!' || fight.word?.text === 'PERFECT!');
	/** word mark per word: key, art px size, how many board art px per word px */
	const MARKS: Record<string, { key: string; w: number; h: number; k: number }> = {
		'KO!': { key: 'koWordKo', w: 96, h: 64, k: 1.6 },
		'PERFECT!': { key: 'koWordPerfect', w: 150, h: 40, k: 1.3 },
		'CHALLENGER!': { key: 'koWordChallenger', w: 170, h: 36, k: 1.2 },
		'FIGHT!': { key: 'koWordFight', w: 120, h: 44, k: 1.4 },
		ROUND: { key: 'koWordRound', w: 110, h: 32, k: 1.2 },
		VS: { key: 'koWordVs', w: 72, h: 56, k: 1.6 },
	};
	const roundNo = $derived(fight.word?.text.startsWith('ROUND ') ? fight.word.text.slice(6) : '');
	const mark = $derived(fight.word ? MARKS[roundNo ? 'ROUND' : fight.word.text] : undefined);
	const loaded = $derived((context.stateApp.loadedAssets ?? {}) as Record<string, unknown>);
	const hasMark = $derived(!!mark && !!loaded[mark.key]);
	/** one board art px in main units: the housing's ink is 350 art px wide */
	const artPx = $derived((housingInkRight() - housingInkLeft()) / 350);
	const numberStyle = $derived({
		fontFamily: DISPLAY_FONT,
		fontWeight: DISPLAY_FONT_WEIGHT,
		fontSize: Math.round(artPx * 30 * 1.2 * props.mainScale) / props.mainScale,
		fill: 0xffe068,
		stroke: { color: 0x14021b, width: Math.round(artPx * 3 * props.mainScale) / props.mainScale, join: 'round' as const },
	});
	const style = $derived({
		fontFamily: DISPLAY_FONT,
		fontWeight: DISPLAY_FONT_WEIGHT,
		fontSize: Math.round(props.size * (ko ? 1 : 0.62) * props.mainScale) / props.mainScale,
		fill: ko ? 0xeb4c1b : 0xffe068,
		stroke: { color: 0x14021b, width: Math.round(props.size * 0.08 * props.mainScale) / props.mainScale, join: 'round' as const },
		letterSpacing: 2,
	});
	// 12-21: the SUPER MOVE's multiplier (one-spin super modes): the KO ladder's own plate, slammed over the board
	// in three hard steps, then stepped down onto the frame's top edge until the next spin
	let powerAt = 0;
	let lastPower: typeof fight.power = null;
	$effect(() => {
		const p = fight.power;
		if (p !== lastPower) {
			lastPower = p;
			powerAt = performance.now();
		}
	});
	const powerStep = $derived(Math.min(3, Math.floor((now - powerAt) / 50)));
	const power = $derived.by(() => {
		const p = fight.power;
		if (!p) return null;
		const tier = p.mult >= 100 ? 'Rainbow' : p.mult >= 25 ? 'Gold' : p.mult >= 5 ? 'Silver' : 'Bronze';
		// board art px per plate px: 4 in the middle, 1.5 on the frame
		const k = p.docked ? [3.2, 2.4, 1.3, 1.5][powerStep] : [6.4, 5, 3.7, 4][powerStep];
		const snap = (v: number) => Math.round(v * props.mainScale) / props.mainScale;
		const top = housingInkTop();
		const u = snap(k * artPx);
		const text = `x${p.mult}`;
		return {
			key: `koMult${tier}`,
			text,
			u,
			x: snap(props.x),
			y: snap(p.docked ? top + (props.y - top) * [0.6, 0.3, 0, 0][powerStep] - artPx * 11 : props.y),
			style: {
				fontFamily: DISPLAY_FONT,
				fontWeight: DISPLAY_FONT_WEIGHT,
				// the plate's window is 26×16 art px (as FightHud)
				fontSize: snap(u * Math.min(11, 24 / (0.62 * text.length))),
				fill: p.mult >= 100 ? 0xfaeee7 : p.mult >= 25 ? 0xffb04a : p.mult >= 5 ? 0xfaeee7 : 0xffb04a,
				stroke: { color: 0x14021b, width: snap(u * 1.6), join: 'round' as const },
			},
		};
	});
	// the board shakes a pixel or two as KO! lands (step 0–1)
	const shake = $derived(ko && step < 2 ? (step === 0 ? 3 : -2) / props.mainScale : 0);
</script>

<MainContainer>
	{#if power}
		<Container x={power.x} y={power.y}>
			<Sprite key={power.key} x={-power.u * 22} y={-power.u * 17} width={power.u * 44} height={power.u * 36} roundPixels />
			<Text text={power.text} anchor={0.5} style={power.style} />
		</Container>
	{/if}
	{#if fight.word}
		<Container x={props.x + shake} y={props.y} scale={scale}>
			{#if hasMark && mark}
				{@const w = mark.w * mark.k * artPx}
				{@const numW = roundNo ? artPx * 30 * roundNo.length : 0}
				<Sprite key={mark.key} anchor={0.5} x={-numW / 2} width={w} height={mark.h * mark.k * artPx} roundPixels />
				{#if roundNo}
					<Text text={roundNo} anchor={{ x: 0, y: 0.5 }} x={w / 2 - numW / 2 + artPx * 6} style={numberStyle} />
				{/if}
			{:else}
				<Text text={fight.word.text} anchor={0.5} {style} />
			{/if}
		</Container>
	{/if}
</MainContainer>
