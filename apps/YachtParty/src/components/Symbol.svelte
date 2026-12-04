<script lang="ts">
	/**
	 * One reel-board cell (base game and FREE GAME), greybox tiles (assets.ts yp*). Everything that
	 * happens to a cell after the stop is read from state the book handlers set, with its start time:
	 *   - a guest (F) wears the tile of her tier and her value on its tag (FREE GAME multipliers;
	 *     the base game's guests carry no value);
	 *   - scatters glow while they are the beat (stateGame.glow); the card hook's scatter pops in
	 *     0.1 -> 1.3 -> 0.9 -> 1.15 -> 1.0 (fx.pop);
	 *   - a respin / reel-in cell is hidden while it spins (RespinCells.svelte draws the spin) and
	 *     bounces as it stops;
	 *   - the spotlight / fireworks turn a cell into a guest: 0.3 s pre-glow, 0.2 s flip (fx.special);
	 *   - a winning cell hits, flashes and glints (symbolState 'win'; game/symbolWin.svelte.ts), the
	 *     rest darken (stateGame.winLit).
	 */
	import { Container, Sprite, Text } from 'pixi-svelte';

	import { getContext } from '../game/context';
	import { fx } from '../game/stateFx.svelte';
	import { clock, keyed, easeOutCubic } from '../game/clock.svelte';
	import { cellKey } from '../game/stateGame.svelte';
	import { TIMING } from '../game/refTiming';
	import { SYMBOL_KEY, SYMBOL_SIZE, SYMBOL_SCALE, GREY, guestKey } from '../game/constants';
	import { NUMBER_FONT } from '../game/fonts';
	import type { RawSymbol, SymbolState } from '../game/types';
	import { symbolIdleAge, SYMBOL_IDLE } from '../game/symbolIdleMotion';
	import { WIN_RELEASE_MS, winStartFor, winAmp, winPop, winFlash, winGlints, winReplay, winCells, idleActAllowed, teaseLive } from '../game/symbolWin.svelte';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';

	type Props = { reelIndex: number; row: number | null; rawSymbol: RawSymbol; state: SymbolState; spinning: boolean };
	const props: Props = $props();
	const context = getContext();

	const size = SYMBOL_SIZE * SYMBOL_SCALE;
	const key = $derived(props.row === null ? null : cellKey(props.reelIndex, props.row));
	const name = $derived(props.rawSymbol.name);
	const glowing = $derived(props.row !== null && context.stateGame.glow.some((p) => p.reel === props.reelIndex && p.row === props.row));
	const popping = $derived(fx.pop !== null && props.row !== null && fx.pop.reel === props.reelIndex && fx.pop.row === props.row ? fx.pop : null);
	const respinStop = $derived(key && fx.respin?.cells.includes(key) ? (fx.respin.stops[key] ?? Infinity) : null);
	const changing = $derived(key && fx.special ? fx.special.cells.find((c) => cellKey(c.reel, c.row) === key && fx.special!.kind !== 'reelIn') : undefined);
	const winning = $derived(props.state === 'win');
	const dimmed = $derived(key !== null && context.stateGame.winLit !== null && !context.stateGame.winLit.includes(key));
	let releasing = $state(false);
	let lastStop = $state(-Infinity);
	$effect(() => {
		if (respinStop !== null && Number.isFinite(respinStop)) lastStop = respinStop;
	});
	const animating = $derived(glowing || !!popping || winning || releasing || respinStop !== null || !!changing || clock.now - lastStop < 400);
	const idleOk = $derived(!props.spinning && !animating && !dimmed && props.row !== null);
	const now = $derived(clock.now);

	// ── the win ──
	let winAt = $state(-Infinity);
	let releaseAt = $state(-Infinity);
	let releaseFrom = 1;
	let wasWinning = false;
	const amp = $derived(winAmp(context.stateGame.winLit?.length ?? 0));
	$effect(() => {
		if (winning && !wasWinning) {
			winAt = winStartFor(performance.now(), props.reelIndex);
			if (key && !winReplay.active) winCells[key] = winAt;
			releasing = false;
		}
		if (!winning && wasWinning) {
			if (key) delete winCells[key];
			releaseAt = performance.now();
			releaseFrom = winPop(releaseAt - winAt, amp);
			releasing = true;
			setTimeout(() => (releasing = false), WIN_RELEASE_MS + 40);
		}
		wasWinning = winning;
	});
	const winT = $derived(winning ? now - winAt : -1);
	const winScale = $derived(
		winning ? winPop(winT, amp) : releasing ? releaseFrom + (1 - releaseFrom) * easeOutCubic(Math.min(1, (now - releaseAt) / WIN_RELEASE_MS)) : 1,
	);
	const flash = $derived(winning ? winFlash(winT) : 0);
	const glints = $derived(winning ? winGlints(winT, size) : null);

	// ── idle: the tile breathes in its own window (greybox: no drawn acts yet) ──
	const idleScale = $derived.by(() => {
		if (!idleOk || props.row === null) return 1;
		const age = symbolIdleAge(name, now, props.reelIndex, props.row);
		if (age < 0 || !idleActAllowed(now - age, SYMBOL_IDLE[name].duration)) return 1;
		return 1 + 0.045 * Math.sin((age / SYMBOL_IDLE[name].duration) * Math.PI);
	});

	const hidden = $derived(respinStop !== null && now < respinStop);
	const landBounce = $derived(now - lastStop < 300 ? 1 + 0.08 * Math.sin(((now - lastStop) / 300) * Math.PI) : 1);
	const popScale = $derived(popping ? keyed(TIMING.spark.popKeys, (now - popping.start) / 1000) : 1);
	const glowPulse = $derived(glowing ? 0.55 + 0.45 * Math.sin((now / 1000) * Math.PI * 3) : 0);
	const glowScale = $derived(glowing ? 1 + 0.08 * glowPulse : 1);
	/** the spotlight / fireworks turn: pre-glow, then the tile flips edge-on and back as the guest */
	const turn = $derived.by(() => {
		if (!changing) return { glow: 0, scaleX: 1 };
		const t = (now - changing.at) / 1000;
		const half = TIMING.yacht.cellFlip / 2;
		const pre = TIMING.yacht.cellPreGlow;
		if (t < -half - pre) return { glow: 0, scaleX: 1 };
		if (t < -half) return { glow: (t + half + pre) / pre, scaleX: 1 };
		// the old symbol turns edge-on, the guest (set at `at`) turns back
		if (t < half) return { glow: 1, scaleX: Math.max(0.05, Math.abs(t) / half) };
		return { glow: Math.max(0, 1 - (t - half) / 0.3), scaleX: 1 };
	});

	const artKey = $derived(name === 'F' ? guestKey(props.rawSymbol.multiplier) : (SYMBOL_KEY[name] ?? SYMBOL_KEY.L5));
	/** the guest's value on her tag: the bet times her multiplier (house rule C4: readable at every tier) */
	const tag = $derived(name === 'F' && props.rawSymbol.multiplier ? bookEventAmountToCurrencyString(props.rawSymbol.multiplier * 100) : '');
	let tagW = $state(1);
	const tagStyle = { fontFamily: NUMBER_FONT, fontSize: size * 0.2, fill: GREY.ink };
</script>

<Container alpha={hidden ? 0 : props.spinning ? 0.92 : 1} tint={dimmed || (teaseLive() && !props.spinning && !glowing && props.row !== null) ? 0x707070 : 0xffffff}>
	<!-- a glowing scatter / a cell about to turn: rays behind it (always mounted, alpha 0 at rest) -->
	<Sprite
		key="ttBurst"
		anchor={0.5}
		rotation={glowing || turn.glow ? now / 900 : 0}
		width={size * (1.28 + 0.12 * glowPulse)}
		height={size * (1.28 + 0.12 * glowPulse)}
		alpha={glowing ? 0.5 + 0.4 * glowPulse : turn.glow * 0.9}
	/>
	<Container
		scale={{ x: turn.scaleX * popScale * winScale * glowScale * idleScale * landBounce, y: popScale * winScale * glowScale * idleScale * landBounce }}
		alpha={popping ? Math.min(1, (now - popping.start) / 1000 / TIMING.spark.popFadeIn) : 1}
	>
		<Sprite key={artKey} anchor={0.5} width={size} height={size} />
		<Sprite key={artKey} anchor={0.5} width={size} height={size} blendMode="add" alpha={flash + (glowing ? 0.12 + 0.3 * glowPulse : 0)} visible={flash > 0 || glowing} />
		{#if tag}
			<Container y={size * 0.3} scale={Math.min(1, (size * 0.64) / tagW)}>
				<Text anchor={0.5} text={tag} style={tagStyle} onresize={({ width }) => (tagW = Math.max(1, width))} />
			</Container>
		{/if}
	</Container>
	{#each [0, 1, 2, 3] as i (i)}
		<Sprite
			key="ttFxSparkle"
			anchor={0.5}
			x={glints?.[i].x ?? 0}
			y={glints?.[i].y ?? 0}
			rotation={glints?.[i].rotation ?? 0}
			width={size * 0.3 * (glints?.[i].scale ?? 0)}
			height={size * 0.3 * (glints?.[i].scale ?? 0)}
			visible={!!glints?.[i].visible}
		/>
	{/each}
</Container>
