<script lang="ts">
	import { onMount } from 'svelte';
	import { Container, Sprite } from 'pixi-svelte';

	import SymbolArt from './SymbolArt.svelte';
	import SymbolCard from './SymbolCard.svelte';
	import { SYMBOL_SIZE, SYMBOL_WIDTH, SYMBOL_HEIGHT } from '../game/constants';
	import { featureTimeScale } from '../game/timeScale';
	import { musicClock } from '../game/musicClock';
	import { stateGame } from '../game/stateGame.svelte';
	import { getSymbolInfo } from '../game/utils';
	import { ramp, FOOT } from '../game/symbolPose';
	import { getSymbolWinMotion, winSwell, HOLD_MS, UP, DOWN } from '../game/symbolWinMotion';

	/**
	 * A paying cell: its win act (symbolFrameAct.ts `win`) and motion (symbolWinMotion.ts) on one clock, which runs at
	 * the music's tempo from the moment the crescent strikes, twice as fast in turbo.
	 *
	 * What is the same for every symbol: the punch of the hit (winSwell, and a white frame or two), and its card lit up in
	 * its own colour, flaring with the beat. 12-25: that was a soft gold glow, a round-cornered frame with two starry
	 * beads running about it and rising motes, none of it pixel art; WinLines cuts the line in and knocks the loot out.
	 */
	type Props = {
		x?: number;
		y?: number;
		symbolInfo: ReturnType<typeof getSymbolInfo>;
		symbolName: string;
		cell?: { reel: number; row: number };
		/** called once: the act is over, or this cell has gone on to something else */
		onwon?: () => void;
	};
	const props: Props = $props();
	// one instance is one win of one symbol
	// svelte-ignore state_referenced_locally
	const { symbolName: name, cell, onwon } = props;

	const motion = getSymbolWinMotion(name);
	const isGem = /^L[1-4]$/.test(name);
	const foot = isGem ? FOOT.gem : /^H/.test(name) ? FOOT.high : FOOT.feature;

	/** ms on the win's clock */
	let t = $state(0);
	const pose = $derived(motion.frame(t));
	const swell = $derived(winSwell(t));

	/** the pool of light on the card, by symbol: the object's own colour */
	const LIGHT: Record<string, number> = {
		L1: 0xd34242, L2: 0x637796, L3: 0x7da17f, L4: 0xa469a4,
		H4: 0xd34242, S: 0xed713e, VS: 0xa3b7c9,
	};
	const BEAT = UP * 2;
	const light = $derived((0.4 + 0.55 * Math.exp(-((t % BEAT) / 130))) * (1 - ramp(t, DOWN, HOLD_MS)));

	// ── what it throws up from the card: chips of stone, a rune, coins, splinters (fx/win-underlay) ────────────────
	/** `at`: ms on the win's clock (`rise`: a first, smaller one as the gem goes up) */
	const PAID_EFFECTS: Record<string, { key: string; at: number; rise?: number; tint?: number }> = {
		H1: { key: 'stone', at: DOWN },
		H3: { key: 'rune', at: UP },
		H5: { key: 'coin', at: BEAT },
		L1: { key: 'gem', at: DOWN, rise: UP * 0.4, tint: 0xffa18f },
		L2: { key: 'gem', at: DOWN, rise: UP * 0.4, tint: 0xaddaff },
		L3: { key: 'gem', at: DOWN, rise: UP * 0.4, tint: 0xc0efa7 },
		L4: { key: 'gem', at: DOWN, rise: UP * 0.4, tint: 0xe9bbff },
	};
	// decided for the whole win: the line can release its cells while the drawing is still coming down
	const effect = stateGame.paidLineFxCells.some(({ reel, row }) => reel === cell?.reel && row === cell?.row) ? PAID_EFFECTS[name] : undefined;
	const underlay = $derived.by(() => {
		if (!effect) return;
		const rise = Math.floor((t - (effect.rise ?? Infinity)) / 44);
		if (rise >= 0 && rise < 5) return { key: `lkPaidgemRise${rise}`, alpha: Math.min(1, (220 - (t - effect.rise!)) / 58) };
		const age = t - effect.at;
		const step = Math.floor(age / 42);
		if (step >= 0 && step < 7) return { key: `lkPaid${effect.key}${step}`, alpha: Math.min(1, (294 - age) / 84) };
	});

	onMount(() => {
		const speed = featureTimeScale() * musicClock.rate();
		const started = performance.now();
		let raf = 0;
		const tick = (now: number) => {
			t = Math.min(HOLD_MS, Math.max(0, now - started) * speed);
			if (t < HOLD_MS) raf = requestAnimationFrame(tick);
			else onwon?.();
		};
		raf = requestAnimationFrame(tick);
		// (a hidden tab draws no frames)
		const late = setTimeout(() => onwon?.(), HOLD_MS / speed + 120);
		return () => {
			cancelAnimationFrame(raf);
			clearTimeout(late);
			// Board.svelte is waiting for this, also when something else changes the cell first
			onwon?.();
		};
	});
</script>

<Container x={props.x} y={props.y}>
	<!-- the card stays in the cell; the object comes off it -->
	<SymbolCard {name} />
	<Sprite key="lkCardLight" anchor={0.5} width={SYMBOL_WIDTH} height={SYMBOL_HEIGHT} tint={LIGHT[name] ?? 0xffce73} alpha={light} />
	<!-- (the containers keep what comes later under the object) -->
	<Container>
		{#if underlay}
			<Sprite
				key={underlay.key}
				anchor={{ x: 0.5, y: 0.7 }}
				y={Math.round(SYMBOL_HEIGHT * 0.29)}
				width={SYMBOL_WIDTH * 0.88}
				height={SYMBOL_HEIGHT * 0.39}
				alpha={underlay.alpha * (isGem ? 1 : 0.88)}
				tint={effect?.tint ?? 0xffffff}
				roundPixels
			/>
		{/if}
	</Container>
	<!-- it grows from where it stands, not from the middle of the cell -->
	<Container
		x={pose.dx * SYMBOL_SIZE}
		y={(pose.dy + foot * (1 - swell)) * SYMBOL_SIZE}
		rotation={pose.rotation}
		scale={{ x: swell * pose.scaleX, y: swell * pose.scaleY }}
	>
		<SymbolArt symbolInfo={props.symbolInfo} symbolName={name} actT={t} actKind="win" />
		{#if t < 90 && !isGem}
			<!-- the blow: white for a few frames, on the drawing that is up -->
			<SymbolArt symbolInfo={props.symbolInfo} symbolName={name} actT={t} actKind="win" overlayTint={0xffffff} overlayAlpha={0.55 * (1 - t / 90)} />
		{/if}
	</Container>
</Container>
