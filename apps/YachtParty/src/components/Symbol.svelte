<script lang="ts">
	/**
	 * One reel-board cell (base game and FREE GAME), symbols batch A (assets.ts yp*). Everything that
	 * happens to a cell after the stop is read from state the book handlers set, with its start time:
	 *   - a guest (F) wears the tile of her tier and her value on its tag (FREE GAME multipliers;
	 *     the base game's guests carry no value);
	 *   - scatters glow while they are the beat (stateGame.glow); the card hook's scatter pops in
	 *     0.1 -> 1.3 -> 0.9 -> 1.15 -> 1.0 (fx.pop);
	 *   - a respin / reel-in cell is hidden while it spins (RespinCells.svelte draws the spin) and
	 *     bounces as it stops;
	 *   - the spotlight / fireworks turn a cell into a guest: 0.3 s pre-glow, 0.2 s flip (fx.special);
	 *   - a winning cell hits, flashes and glints (symbolState 'win'; game/symbolWin.svelte.ts), the
	 *     rest darken (stateGame.winLit);
	 *   - a big reply card that got away (fx.plaqueMiss) hides its plaque until the next spin (YachtFx floats it off);
	 *   - the premiums, guests, WILD and scatters play their drawn eight (house rule C1b,
	 *     game/symbolFrameAct.ts): at a landing twice as fast, at a win at WIN_ACT_SPEED, and as their idle on
	 *     their own clock; the next hand waits for a landing / win act to finish (actor.ts). A guest acts in
	 *     her tier's drawings (F0..F4). The royals keep the breathing tile and their painted sparkle.
	 */
	import { Container, Sprite, Text } from 'pixi-svelte';

	import { getContext } from '../game/context';
	import { fx } from '../game/stateFx.svelte';
	import { featureArt } from '../game/featureArt.svelte';
	import { clock, keyed, easeOutCubic } from '../game/clock.svelte';
	import { cellKey } from '../game/stateGame.svelte';
	import { TIMING } from '../game/refTiming';
	import { SYMBOL_KEY, SYMBOL_SIZE, SYMBOL_SCALE, GREY, DIM_TINT, WIN_FRAME_SCALE, RINGED_CARD, PLAQUE, guestKey, plaqueKey, presenceScale, SCATTER_GROW_MS } from '../game/constants';
	import { NUMBER_FONT } from '../game/fonts';
	import type { RawSymbol, SymbolState } from '../game/types';
	import { symbolIdleAge, SYMBOL_IDLE } from '../game/symbolIdleMotion';
	import SymbolIdle from './SymbolIdle.svelte';
	import { WIN_RELEASE_MS, WIN_ACT_SPEED, winStartFor, winAmp, winPop, winFlash, winGlints, winReplay, winCells, idleActAllowed, teaseLive } from '../game/symbolWin.svelte';
	import { LAND_ACT_MS, LAND_ACT_SPEED, FRAME_ACT_MS, frameActKey, hasFrameAct, noteSymbolAct, actCode } from '../game/symbolFrameAct';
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
		if (respinStop !== null && Number.isFinite(respinStop)) {
			lastStop = respinStop;
			noteSymbolAct(name, respinStop, LAND_ACT_MS);
		}
	});
	// ── the landing: the reel engine's 'land' beat (a respin / reel-in stop counts too: lastStop) ──
	let landedAt = $state(-Infinity);
	let landing = false;
	$effect(() => {
		if (props.state === 'land' && !landing && props.row !== null) {
			landedAt = performance.now();
			noteSymbolAct(name, landedAt, LAND_ACT_MS);
		}
		landing = props.state === 'land';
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
			// lit in reel order behind the star running along the line (WinLines), after its landing act
			winAt = Math.max(winStartFor(performance.now(), props.reelIndex), Math.max(landedAt, lastStop) + LAND_ACT_MS);
			if (!winReplay.active) noteSymbolAct(name, winAt, FRAME_ACT_MS / WIN_ACT_SPEED);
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
	const ringed = $derived(winning && RINGED_CARD.test(name));
	const glints = $derived(winning ? winGlints(winT, size) : null);

	// ── idle: the tile breathes in its own window, and a low's sparkle runs along its letter (SymbolIdle) ──
	// a drawn idle act starts only (frame-animation.md check 6): (a) with no round in play — between two free
	// game hands the next reveal would cut it; (b) from its first drawing — a cell that comes back to rest in
	// the middle of its window waits for the next one; (c) clear of the next win-line replay (idleActAllowed)
	const roundIdle = $derived(context.stateXstateDerived.isIdle());
	/** the cell may start an idle act: at rest, and for a drawn act also no round in play */
	const actReady = $derived(idleOk && (!SYMBOL_IDLE[name].frames || roundIdle));
	let idleSince = $state(performance.now());
	$effect(() => {
		// reset on every rise of actReady, the end of a round included (a cell that rested through the round's
		// last hand would otherwise enter its window mid-act the moment the round ends)
		if (actReady) idleSince = performance.now();
	});
	const idleAge = $derived.by(() => {
		if (!actReady || props.row === null) return -1;
		const age = symbolIdleAge(name, now, props.reelIndex, props.row);
		const start = now - age;
		return age < 0 || start < idleSince - 34 || !idleActAllowed(start, SYMBOL_IDLE[name].duration) ? -1 : age;
	});
	/** the royals breathe; the drawn symbols' idle is their act (artKey) */
	const idleScale = $derived(idleAge < 0 || SYMBOL_IDLE[name].frames ? 1 : 1 + 0.045 * Math.sin((idleAge / SYMBOL_IDLE[name].duration) * Math.PI));

	/** the trigger's change (fx.morph): the scatter turns edge-on over the half flip before its `at`, then is gone
	 *  (YachtFx draws the balloon, or the invitation turning on round, from there) */
	const morphing = $derived(key && fx.morph ? fx.morph.cells.find((c) => cellKey(c.reel, c.row) === key) : undefined);
	const morphScaleX = $derived(morphing && fx.morph ? Math.max(0, Math.min(1, (morphing.at - now) / ((fx.morph.flip / 2) * 1000))) : 1);
	const hidden = $derived((respinStop !== null && now < respinStop) || (!!morphing && now >= morphing.at));
	// 12-08 (package QA, "a chin under the card"): the reel-in's card hangs over the reel's middle cell and only covers
	// part of it, so the cell's own letter showed under the card in the same sand colour, reading as part of the card.
	// That cell's symbol now fades out while the card drops onto it (0.3 -> 0.55 of the omen, the card is in place at
	// 0.75) and stays out until the reel spins, which hides the cell anyway (respinStop). Only when the card is drawn
	// (YachtFx waits for featureArt.ready).
	const hookFade = $derived.by(() => {
		const sp = fx.special;
		if (!featureArt.ready || !sp || sp.kind !== 'reelIn' || sp.reel !== props.reelIndex || props.row !== 1 || !sp.spinAt || (now >= sp.spinAt && respinStop !== null)) return 1;
		const omen = sp.spinAt - sp.start;
		return 1 - Math.max(0, Math.min(1, ((now - sp.start) / omen - 0.3) / 0.25));
	});
	const landBounce = $derived(now - lastStop < 300 ? 1 + 0.08 * Math.sin(((now - lastStop) / 300) * Math.PI) : 1);
	const popScale = $derived(popping ? keyed(TIMING.spark.popKeys, (now - popping.start) / 1000) : 1);
	/** presence (Stone 2026-12-06, qa/2026-12-06-anticipation): a scatter at rest stands 1.2x out of its cell
	 *  like the reference's CHANCE, growing in over SCATTER_GROW_MS from its landing; a tier-3 guest 1.06x and a
	 *  tier-4 one 1.18x with turning rays behind her. At rest these cells draw in the unmasked layer
	 *  (ReelSymbol.svelte), over their neighbours and past the board's edge. */
	const presenceRest = $derived(presenceScale(props.rawSymbol, props.spinning || props.row === null));
	const presence = $derived.by(() => {
		if (presenceRest === 1 || !(name === 'S1' || name === 'S2')) return presenceRest;
		const since = now - Math.max(landedAt, lastStop);
		if (!(since < SCATTER_GROW_MS)) return presenceRest;
		return 1 + (presenceRest - 1) * easeOutCubic(Math.max(0, since) / SCATTER_GROW_MS);
	});
	const topGuest = $derived(name === 'F' && presenceRest > 1.1);
	/** the turning rays behind a glowing cell. Not behind a scatter that is only waiting (a tease, a respin: Stone
	 *  12-23 took them, the rising sparkles and the landing dust out of that beat, qa/audit-1223/decide/2_respin.jpg);
	 *  they come once the feature is won (freeSpinTrigger sets stateGame.feature just before it lights the scatters). */
	const glowRays = $derived(glowing && !((name === 'S1' || name === 'S2') && !context.stateGame.feature));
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

	const restKey = $derived(name === 'F' ? guestKey(props.rawSymbol.multiplier) : (SYMBOL_KEY[name] ?? SYMBOL_KEY.L5));
	const artKey = $derived.by(() => {
		if (props.spinning || props.row === null || hidden || !hasFrameAct(name)) return restKey;
		const code = actCode(name, restKey);
		const landAge = now - Math.max(landedAt, lastStop);
		const winAge = winning ? now - winAt : -1;
		return (
			frameActKey(code, landAge, LAND_ACT_SPEED) ??
			frameActKey(code, winAge, WIN_ACT_SPEED) ??
			(SYMBOL_IDLE[name].frames ? frameActKey(code, idleAge) : null) ??
			restKey
		);
	});
	/** the guest's value on her tag: the bet times her multiplier (house rule C4: readable at every tier) */
	const tag = $derived(name === 'F' && props.rawSymbol.multiplier ? bookEventAmountToCurrencyString(props.rawSymbol.multiplier * 100) : '');
	/** a big reply card that got away (fx.plaqueMiss): YachtFx floats a copy of the plaque off; this one is gone until
	 *  the next spin */
	const plaqueGone = $derived(!!key && !!fx.plaqueMiss && now >= fx.plaqueMiss.start && fx.plaqueMiss.cells.some((c) => cellKey(c.reel, c.row) === key));
	let tagW = $state(1);
	// on her plaque (symbols batch A): light figures with an ink edge, the plaque hanging off the tile's foot
	const plaqueW = $derived(size * PLAQUE.width);
	const plaqueH = $derived(plaqueW * 0.5);
	const tagStyle = $derived({ fontFamily: NUMBER_FONT, fontSize: size * 0.18, fill: 0xfbf8f0, stroke: { color: 0x1d2f4f, width: Math.max(2, size * 0.025), join: 'round' as const } });
</script>

<Container alpha={hidden ? 0 : (props.spinning ? 0.92 : 1) * hookFade} tint={dimmed || (teaseLive() && !props.spinning && !glowing && props.row !== null) ? DIM_TINT : 0xffffff}>
	<!-- a glowing scatter / a cell about to turn: rays behind it (always mounted, alpha 0 at rest) -->
	<!-- a tier-4 guest: slow gold rays behind her tile, always (the reference's top prize symbol reads at a glance) -->
	<Sprite key="ypBurst" anchor={0.5} rotation={now / 2600} width={size * 1.5} height={size * 1.5} alpha={0.55} visible={topGuest} />
	<Sprite
		key="ypBurst"
		anchor={0.5}
		rotation={glowRays || turn.glow ? now / 900 : 0}
		width={size * presence * (1.28 + 0.12 * glowPulse)}
		height={size * presence * (1.28 + 0.12 * glowPulse)}
		alpha={glowRays ? 0.5 + 0.4 * glowPulse : turn.glow * 0.9}
	/>
	<Container
		scale={{ x: turn.scaleX * morphScaleX * presence * popScale * winScale * glowScale * idleScale * landBounce, y: presence * popScale * winScale * glowScale * idleScale * landBounce }}
		alpha={popping ? Math.max(0, Math.min(1, (now - popping.start) / 1000 / TIMING.spark.popFadeIn)) : 1}
	>
		<Sprite key={artKey} anchor={0.5} width={size} height={size} />
		<Sprite key={artKey} anchor={0.5} width={size} height={size} blendMode="add" alpha={flash + (glowing ? 0.12 + 0.3 * glowPulse : 0)} visible={flash > 0 || glowing} />
		<!-- the card's rope ring, on a winning card only (12-23: no card wears it at rest; it flashes with the card) -->
		<Sprite key="ypCardRing" anchor={0.5} width={size * WIN_FRAME_SCALE} height={size * WIN_FRAME_SCALE} visible={ringed} />
		<Sprite key="ypCardRing" anchor={0.5} width={size * WIN_FRAME_SCALE} height={size * WIN_FRAME_SCALE} blendMode="add" alpha={flash} visible={ringed && flash > 0} />
		<SymbolIdle {name} age={idleAge} {size} />
		{#if tag}
			<Container y={size / 2 + size * PLAQUE.drop - plaqueH / 2} visible={!plaqueGone}>
				<Sprite key={plaqueKey(props.rawSymbol.multiplier)} anchor={0.5} width={plaqueW} height={plaqueH} />
				<Container scale={Math.min(1, (plaqueW * 0.8) / tagW)}>
					<Text anchor={0.5} text={tag} style={tagStyle} onresize={({ width }) => (tagW = Math.max(1, width))} />
				</Container>
			</Container>
		{/if}
	</Container>
	{#each [0, 1, 2, 3] as i (i)}
		<Sprite
			key="ypSparkle"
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
