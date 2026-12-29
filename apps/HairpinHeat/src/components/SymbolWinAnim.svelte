<script lang="ts">
	import { Container, Sprite } from 'pixi-svelte';
	import { onMount, untrack } from 'svelte';
	import { Tween } from 'svelte/motion';
	import { backOut, cubicOut, cubicInOut } from 'svelte/easing';
	import { featureTimeScale } from '../game/timeScale';

	import { SYMBOL_WIDTH, SYMBOL_HEIGHT, SYMBOL_SIZE, BIG_WIN_UNITS, CARD_FILL, CARD_FILL_BY_NAME, SYMBOL_CARD } from '../game/constants';
	import { stateGame } from '../game/stateGame.svelte';
	import { getSymbolInfo } from '../game/utils';
	import { getSymbolWinMotion, HOLD_MS } from '../game/symbolWinMotion';
	import { winShow, cellKeyOf, WIN_RELEASE_MS } from '../game/winShow.svelte';
	import SymbolArt from './SymbolArt.svelte';
	import SymbolCard from './SymbolCard.svelte';

	type Props = {
		x?: number;
		y?: number;
		symbolInfo: ReturnType<typeof getSymbolInfo>;
		/** which symbol: the cell furniture is shared, the symbol's own reaction comes from this name */
		symbolName: string;
		/** cell position — forwarded to SymbolArt (blink) and used to find this cell in the show */
		cell?: { reel: number; row: number };
		oncomplete?: () => void;
	};

	const props: Props = $props();

	// ── 12-03 review: "The line and symbol win animations lack polish." ─────────────────────────────────────
	// Filmed on front v10 (new-games/hairpin-heat/qa/review-1203/診斷_1203.jpg): the lit cell was the dark card
	// under an additive warm glow and a gold wash (muddy beige), a code-drawn gold keyline with two beads, and
	// each cell let go on its own clock, going dark before the board came back. Now:
	//   lit       the cell crossfades to the bright card the dark one was recoloured from, in the card's own
	//             frame relit gold (hud/win_frame.png) — painted parts, no code-drawn lines (house-rules D8)
	//   hit       dip 0.9 -> overshoot 1.3 -> settle 1.12 with a white flash (smaller when many cells light)
	//   glints    the game's comic stars pop at the corners in turn while the cell is lit
	//   release   every cell of a WinLines show lets go at one moment (game/winShow.svelte.ts) and eases back
	//             to the resting card over WIN_RELEASE_MS before reporting done
	// The symbol's own reaction (drawn frame act or the motion table) is unchanged.
	const fs = (ms: number) => ms / featureTimeScale();

	let elapsed = $state(0);
	let pulse = $state(0);
	/** 0 lit .. 1 back at rest */
	let release = $state(0);
	const motion = $derived(getSymbolWinMotion(props.symbolName));
	const isBigWin = $derived(stateGame.currentWinTotal >= BIG_WIN_UNITS);
	const frame = $derived(motion.frame(elapsed));

	// the show this cell belongs to, taken once: a later show (or a hide) never moves this cell's release
	const showId = untrack(() => winShow.id);
	const inShow = untrack(() => (props.cell ? winShow.cells.has(cellKeyOf(props.cell)) : false));
	const crowd = untrack(() => (inShow ? winShow.cells.size : 1));
	// many cells at once heap up: a smaller pop (Tunnel Teller 12-02)
	const crowdK = crowd >= 9 ? 0.65 : crowd >= 6 ? 0.8 : 1;
	const punch = Math.max(0.8, untrack(() => getSymbolWinMotion(props.symbolName).hitScale)) * crowdK;
	const OVERSHOOT = 1 + 0.3 * punch;
	const SETTLED = 1 + 0.12 * punch;

	const hit = new Tween(1, { duration: fs(70), easing: cubicOut });
	const flash = new Tween(0.55, { duration: fs(320), easing: cubicOut });
	const litIn = new Tween(0, { duration: fs(90), easing: cubicOut });

	const WIN_HOLD_MS = HOLD_MS;
	// 12-03 first film: the bright (pastel) card under a lit cell read as a flat highlight box (a white stopwatch
	// on ice blue); the cell keeps its own deep card and is marked by the gold frame, the burst and the glints
	const LIT_CARD = false;

	onMount(() => {
		const phase = Math.random() * Math.PI * 2;
		const rate = 225 * (0.9 + Math.random() * 0.2);
		const started = performance.now();
		let relStart = -1;
		let done = false;
		let raf = 0;
		const finish = () => {
			if (done) return;
			done = true;
			props.oncomplete?.();
		};
		const tick = (now: number) => {
			elapsed = (now - started) * featureTimeScale();
			pulse = 0.5 + 0.5 * Math.sin(now / rate + phase);
			beatsFit = inShow && winShow.id === showId ? Math.max(0, Math.floor(((winShow.holdUntil - started) * featureTimeScale() - HOLD_MS) / BEAT_MS)) : 0;
			const releaseAt = inShow && winShow.id === showId ? winShow.releaseAt : started + fs(WIN_HOLD_MS);
			if (relStart < 0 && now >= releaseAt) relStart = now;
			if (relStart >= 0) {
				release = Math.min(1, (now - relStart) / fs(WIN_RELEASE_MS));
				if (release >= 1) return finish();
			}
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);

		litIn.set(1);
		hit.set(0.9, { duration: fs(70), easing: cubicOut });
		const pop = setTimeout(() => hit.set(OVERSHOOT, { duration: fs(200), easing: backOut }), fs(70));
		const settle = setTimeout(() => hit.set(SETTLED, { duration: fs(240), easing: cubicOut }), fs(270));
		flash.set(0, { duration: fs(320), easing: cubicOut });

		return () => {
			cancelAnimationFrame(raf);
			clearTimeout(pop);
			clearTimeout(settle);
			// resolve on the way out too: Board.svelte awaits this, a torn-down cell must not hang it
			finish();
		};
	});

	const relE = $derived(cubicInOut(release));

	// 12-21 (sixth review): a cell that stays lit after its own act (a second symbol's lines are still growing, a
	// long hold) used to stand still at its settled size until the release. It now keeps the beat: a foot-anchored
	// hop every BEAT_MS, only while a whole hop still fits before the show's hold ends (winShow.holdUntil: a cell is
	// never caught mid-hop by the release, and a single-symbol win, which lets go at HOLD_MS, has none) — crouch, spring up tall, land wide, recover (the squash-and-stretch of the collaborator's
	// Fang Frenzy three-beat card bounce) — the feature symbols hardest (the letters as much as the premiums: a win is the one moment they do not recede).
	const BEAT_MS = 300;
	const beatK = untrack(() => (getSymbolWinMotion(props.symbolName).hitScale >= 1.25 ? 1.1 : 1)) * crowdK;
	/** how many whole hops fit between this cell's own act and the end of the show's hold; 0 outside a show */
	let beatsFit = $state(0);
	const beat = $derived.by(() => {
		const t = elapsed - HOLD_MS;
		if (t < 0) return { sx: 1, sy: 1, dy: 0 };
		const n = Math.floor(t / BEAT_MS);
		if (n >= beatsFit) return { sx: 1, sy: 1, dy: 0 };
		const u = (t - n * BEAT_MS) / BEAT_MS;
		const k = beatK * Math.max(0.6, 0.85 ** n) * (1 - relE);
		const hump = (a: number, b: number) => (u <= a || u >= b ? 0 : Math.sin((Math.PI * (u - a)) / (b - a)));
		// crouch 0-.22, airborne .18-.62, landing squash .6-.82
		const sy = 1 + k * (-0.09 * hump(0, 0.22) + 0.08 * hump(0.18, 0.62) - 0.07 * hump(0.6, 0.82));
		const sx = 1 + k * (0.07 * hump(0, 0.22) - 0.05 * hump(0.18, 0.62) + 0.07 * hump(0.6, 0.82));
		// the foot stays on the card: the art's half height is about 0.4 of the cell
		const dy = (1 - sy) * 0.4 - k * 0.07 * hump(0.2, 0.62);
		return { sx, sy, dy };
	});
	// the cell's scale: the hit while lit, eased back to 1 by the release
	const cellScale = $derived(hit.current + (1 - hit.current) * relE);
	const lit = $derived(litIn.current * (1 - relE));
	const entry = $derived(Math.min(1, elapsed / 260));
	// burst: opens with the overshoot (70 ms), fully out by 640 ms
	const BURST_MS = 640;
	const burstU = $derived(Math.max(0, Math.min(1, (elapsed - 70) / BURST_MS)));
	const burstGrow = $derived(1 - (1 - burstU) ** 3);
	const burst = $derived(elapsed < 70 ? 0 : (1 - burstU) ** 1.4 * (1 - relE));
	const fill = $derived(CARD_FILL_BY_NAME[props.symbolName] ?? CARD_FILL);
	const hasCard = $derived(!!SYMBOL_CARD[props.symbolName]);
	const CW = $derived(SYMBOL_WIDTH * fill.width);
	const CH = $derived(SYMBOL_HEIGHT * fill.height);

	// four comic star glints popping at the corners in turn, round and round while the cell is lit
	const GLINTS = [
		{ x: -0.44, y: -0.4, at: 60 },
		{ x: 0.44, y: -0.4, at: 220 },
		{ x: 0.44, y: 0.4, at: 380 },
		{ x: -0.44, y: 0.4, at: 540 },
	];
	const GLINT_CYCLE = 1100;
	const GLINT_LIFE = 380;
	const glint = (at: number) => {
		const t = elapsed - at;
		if (t < 0) return 0;
		const u = (t % GLINT_CYCLE) / GLINT_LIFE;
		return u >= 1 ? 0 : Math.sin(Math.PI * u);
	};
</script>

<!--
  Win presentation of one cell (12-03). Layers, back to front: the resting (dark) card, the lit card fading in
  over it, the relit gold frame, the symbol with its own reaction and the hit, the white impact flash, the star
  glints. A soft gold halo sits behind the card only, so it never washes the card itself.
-->
<Container x={props.x} y={props.y}>
	<!-- the painted ray burst (fx/win_burst.png) opens on the card, behind the symbol, on the hit and fades: a moment,
	     not a wallpaper (zIndex: over the card container -10, under the art 0) -->
	{#if burst > 0.01}
		<Sprite
			key="hhWinBurst"
			zIndex={-8}
			anchor={0.5}
			width={SYMBOL_HEIGHT * (1.25 + 0.75 * burstGrow)}
			height={SYMBOL_HEIGHT * (1.25 + 0.75 * burstGrow)}
			rotation={elapsed / 2400}
			alpha={burst * crowdK}
		/>
	{/if}
	<Sprite key="fxGlow" zIndex={-20} anchor={0.5} width={SYMBOL_WIDTH * 1.5} height={SYMBOL_HEIGHT * 1.5} tint={0xffc24a} alpha={(0.28 + 0.14 * pulse) * lit} blendMode="add" />
	<Container scale={cellScale} zIndex={-10}>
		<SymbolCard name={props.symbolName} />
		{#if LIT_CARD}<SymbolCard name={props.symbolName} lit alpha={lit} />{/if}
		<!-- no frame on a symbol that stands on no card (S, CAR): the Scatter's outline is never a square (house-rules C6) -->
		{#if hasCard}
			<Sprite key="hhWinFrame" anchor={0.5} width={CW * (1 + 0.1 * (1 - entry) ** 2)} height={CH * (1 + 0.1 * (1 - entry) ** 2)} alpha={lit} />
		{/if}
	</Container>

	{#each frame.overlays.filter((o) => o.behind) as overlay, i (i)}
		<Sprite
			zIndex={-5}
			anchor={0.5}
			key={overlay.key}
			x={overlay.x * SYMBOL_SIZE}
			y={overlay.y * SYMBOL_SIZE}
			width={overlay.width * SYMBOL_SIZE}
			height={overlay.height * SYMBOL_SIZE}
			rotation={overlay.rotation}
			alpha={overlay.alpha * (1 - relE)}
			tint={overlay.tint}
			blendMode="add"
		/>
	{/each}

	<Container
		zIndex={0}
		scale={{ x: cellScale * beat.sx * (frame.scaleX + (1 - frame.scaleX) * relE), y: cellScale * beat.sy * (frame.scaleY + (1 - frame.scaleY) * relE) }}
		rotation={frame.rotation * (1 - relE)}
		x={frame.dx * SYMBOL_SIZE * (1 - relE)}
		y={(frame.dy * (1 - relE) + beat.dy) * SYMBOL_SIZE}
	>
		<SymbolArt
			symbolInfo={props.symbolInfo}
			symbolName={props.symbolName}
			mode="win"
			t={elapsed}
			cell={props.cell}
			big={isBigWin}
		/>
		{#if frame.bloomAlpha * (1 - relE) > 0.01}
			<SymbolArt
				symbolInfo={props.symbolInfo}
				symbolName={props.symbolName}
				mode="win"
				t={elapsed}
				overlayTint={frame.bloomTint}
				overlayAlpha={frame.bloomAlpha * (1 - relE)}
			/>
		{/if}
		{#if flash.current > 0.01}
			<SymbolArt
				symbolInfo={props.symbolInfo}
				symbolName={props.symbolName}
				mode="win"
				t={elapsed}
				overlayTint={0xffffff}
				overlayAlpha={flash.current}
			/>
		{/if}
	</Container>

	{#each frame.overlays.filter((o) => !o.behind) as overlay, i (i)}
		<Sprite
			zIndex={5}
			anchor={0.5}
			key={overlay.key}
			x={overlay.x * SYMBOL_SIZE}
			y={overlay.y * SYMBOL_SIZE}
			width={overlay.width * SYMBOL_SIZE}
			height={overlay.height * SYMBOL_SIZE}
			rotation={overlay.rotation}
			alpha={overlay.alpha * (1 - relE)}
			tint={overlay.tint}
			blendMode="add"
		/>
	{/each}

	{#each GLINTS as g, i (i)}
		{@const k = glint(g.at) * lit}
		{#if k > 0.01}
			<Sprite
				key="hhStar0"
				zIndex={10}
				anchor={0.5}
				x={g.x * CW * cellScale}
				y={g.y * CH * cellScale}
				width={46 * k}
				height={46 * k * (191 / 210)}
				rotation={(elapsed / 900 + i) * 1.2}
			/>
		{/if}
	{/each}
</Container>
