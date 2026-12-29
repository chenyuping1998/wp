<script lang="ts">
	/**
	 * The BONUS board: RESPINS and TOTAL along the top, five columns of three seats, and the booth
	 * row under them (EVENTS.md). Empty seats spin with each round and stop a column at a time; a
	 * guest sits down with her value on her tag; the champagne tower stands over its column; a full
	 * column walks into its booth. Every value shown is the maths' own (the reveal, the events'
	 * multipliers and booth totals); counts in between are only for show.
	 * 12-06: painted parts only (art batch B ui + symbols A; before, greybox rectangles): the board is
	 * ypUiBonusBack (navy salon, rope, the booths standing on its coral floor), the counters sit on
	 * ypUiHeader, an empty booth is ypBOOTHClosed and an open one ypBOOTH, a spinning seat is a little
	 * blurred reel of seat and guest tiles, and the tower is ten ypCoupe glasses stacking up.
	 * 12-06 (C1b, Stone: the tower in drawings): the stack then pours in eight drawings (a bottle swoops in, the
	 * champagne cascades down tier by tier) or topples, each glass tipping off with its champagne spilling over its
	 * lower rim in eight drawings (towerFrames.ts).
	 * 12-07: a column about to fill its booth lights up first, its seats framed in the painted rope and its booth
	 * glowing, the other tables dimmed (fx.boothLit).
	 * 12-07 (anticipation B): RESPINS down to its last (1, and the 0 of the spin it leaves) sits on a coral plate that
	 * beats like a pulse (Sound.svelte plays the heartbeat under that last spin), back to the navy bar when a guest
	 * sits down; a column with two seated has its empty seat framed in gold and its booth's edge lit while that seat
	 * spins on to the last (fx.bonusSpin.late), the frame fading if no one sits there. Light on purpose: most rounds
	 * have one such column, so no dimming.
	 * 12-08 (art batch C): RESPINS sits on the painted navy plate (ypRespinsPlateNavy, in the header's navy field, 30
	 * units high) and the last respins on the painted coral one (ypRespinsPlateCoral), beating in phase with the
	 * heartbeat loop (0.92 s, its lub and dub; heartbeatClock); the late seat's frame is the painted rope
	 * (ypCellFrame) and its booth's the wide one (ypCellFrameWide), each lit by the same drawing laid over it
	 * additively. The plates and the wide frame are feature art (featureArt.svelte.ts).
	 * 12-10 (self-check A2): the booths' total is the award; reply cards still on the seats when the BONUS ends are not
	 * added (game_executables.py settles the booths only). From the settlement (stateGame.bonus.endedAt, set by the
	 * BONUS's winInfo) those guests and their plaques darken to about 42 % over 0.35 s while the booths stay lit, so the
	 * total is never announced beside priced seats that look live. A tint on the cell's existing container: no new
	 * sprite, filter or mount.
	 */
	import { BlurFilter } from 'pixi.js';
	import { Container, Graphics, Sprite, Text, Rectangle } from 'pixi-svelte';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';
	import { stateBet } from 'state-shared';

	import { getContext } from '../game/context';
	import { fx, heartbeatClock } from '../game/stateFx.svelte';
	import { clock, easeOutCubic } from '../game/clock.svelte';
	import { kickOffset } from '../game/impact';
	import { TIMING, paced } from '../game/refTiming';
	import { BONUS, BONUS_PLATE, GREY, PLAQUE, SEAT_SPIN_BLUR, SEAT_STRIP_KEYS, bonusColX, bonusRowY, guestKey, plaqueKey } from '../game/constants';
	import { ink } from '../game/inkCentre';
	import { GAME_FONT, NUMBER_FONT } from '../game/fonts';
	import { gameText } from '../game/i18nText';
	import { copy } from '../game/copy';
	import { POUR_BOX, POUR_HOLDS, SPILL_BOX, SPILL_HOLDS, actLength, boxAnchor, boxPlace, drawingAt, pourKey, spillKey } from '../game/towerFrames';
	import { cellKey } from '../game/stateGame.svelte';
	import type { BonusCell } from '../game/types';
	import FxLayer from './FxLayer.svelte';
	import PaintedPlate from './PaintedPlate.svelte';

	const context = getContext();
	const b = $derived(context.stateGame.bonus);
	const layout = $derived(context.stateGameDerived.bonusLayout());
	const now = $derived(clock.now);
	const C = BONUS.cell;
	/** what runs through a spinning seat: empty chairs with a guest now and then */
	const SEAT_KEYS = SEAT_STRIP_KEYS;

	const shownValue = (cell: BonusCell) => {
		let v = cell.multiplier ?? 0;
		for (const s of cell.steps ?? []) if (now >= s.at) v = s.value;
		return v;
	};
	const popScale = (cell: BonusCell) => {
		if (!cell.at) return 1;
		if (now < cell.at) return 0;
		const p = (now - cell.at) / 400;
		return p >= 1 ? 1 : 1 + (cell.pop ? 0.3 : 0.15) * Math.sin(p * Math.PI) * (1 - p);
	};
	/** an empty seat spinning this round: a little reel of its own until its column stops */
	const spinning = (col: number, row: number) => {
		const s = fx.bonusSpin;
		return !!s && s.cells.includes(cellKey(col, row)) && now >= s.start && now < s.stops[col];
	};
	const spinCells = $derived.by(() => {
		const out: { col: number; row: number; seed: number }[] = [];
		b.grid.forEach((column, col) => column.forEach((_, row) => row < BONUS.seats && spinning(col, row) && out.push({ col, row, seed: col * 3 + row * 5 })));
		return out;
	});
	/** ms for one tile to run through a seat */
	const PER = 80;
	const step = $derived(Math.floor(now / PER));
	const frac = $derived((now % PER) / PER);
	const stripKey = (seed: number, j: number) => SEAT_KEYS[(((step - j + seed) % SEAT_KEYS.length) + SEAT_KEYS.length) % SEAT_KEYS.length];
	const SLOTS = [-1, 0, 1];
	// the same blur BonusSpinWarm.svelte sets up on the GPU under the transition's wall (12-15)
	const spinBlur = [new BlurFilter(SEAT_SPIN_BLUR)];
	/** a seat tile's painted card inside its cell (ypSEAT's ink: 33-478 x 10-502 of 512) */
	const CARD = { w: C * 0.88, h: C * 0.96, r: C * 0.1 };
	/** the counter bar: as wide as the seat columns, inside the board's rope */
	const COUNTERS = { x: bonusColX(0) - C / 2, w: bonusColX(BONUS.cols - 1) - bonusColX(0) + C, h: 52 };
	const label = (size: number, fill = GREY.paper) => ({ fontFamily: GAME_FONT, fontWeight: '800' as const, fontSize: size, fill });
	const num = (size: number, fill = GREY.ink) => ({ fontFamily: NUMBER_FONT, fontSize: size, fill });
	const fit = (w: number, max: number) => Math.min(1, max / Math.max(1, w));
	const plaqueNum = { fontFamily: NUMBER_FONT, fontSize: 20, fill: 0xfbf8f0, stroke: { color: 0x1d2f4f, width: 3, join: 'round' as const } };
	let tagW = $state<Record<string, number>>({});
	/** the table filling its booth (fx.boothLit): fades in over 0.2 s, out over the last 0.2 s */
	const boothLit = $derived.by(() => {
		const l = fx.boothLit;
		if (!l || now < l.start || now > l.end) return null;
		const age = (now - l.start) / 1000;
		return { reel: l.reel, age, in: Math.min(1, age / 0.2, (l.end - now) / 200), pulse: 0.5 + 0.5 * Math.sin(age * Math.PI * 4) };
	});
	/** the last respins (1, and the 0 of the spin it leaves): the coral plate behind RESPINS */
	const lastSpins = $derived(b.respins <= 1);
	/** when the coral plate came up: its beat runs from then until the heartbeat loop starts, then from the loop */
	let coralSince = $state(0);
	$effect(() => {
		if (lastSpins) coralSince = performance.now();
	});
	/** the heartbeat loop (heartbeat_loop.m4a, 0.92 s): the lub at 0.165 s and the dub at 0.415 s (onsets measured on
	 *  one channel, 2026-12-08); each a quick swell (60 ms) and a fall (decay 90 ms), the dub smaller */
	const HEART = { period: 0.92, lub: 0.165, dub: 0.415 };
	const swell = (u: number) => (u < 0 ? 0 : u < 0.06 ? u / 0.06 : Math.exp(-(u - 0.06) / 0.09));
	const beat = $derived.by(() => {
		const origin = heartbeatClock.at > coralSince ? heartbeatClock.at : coralSince;
		const t = ((((now - origin) / 1000) % HEART.period) + HEART.period) % HEART.period;
		return Math.min(1, swell(t - HEART.lub) * 0.85 + swell(t - HEART.dub) * 0.55);
	});
	/** the plates fit the words (16 units either side of the text's ink), 30 units high: the header's navy field */
	const RESPIN_PLATE = $derived({ x: COUNTERS.x + 34, w: ink(`${gameText('respins')} ${b.respins}`, label(24)).w + 32, h: 30 });
	const plateGrow = $derived(lastSpins ? 1 + 0.05 * beat : 1);
	/** the late seats (fx.bonusSpin.late): framed while they spin, the frame fading over seatFrameFade from the stop */
	const lateSeats = $derived.by(() => {
		const s = fx.bonusSpin;
		if (!s?.late?.length) return [];
		const fade = TIMING.yacht.seatFrameFade * 1000;
		return s.late
			.map((l) => ({ ...l, a: now < s.start ? 0 : Math.min(1, (now - s.start) / 200, Math.max(0, 1 - (now - s.stops[l.col]) / fade)) }))
			.filter((l) => l.a > 0);
	});
	const latePulse = $derived(0.5 + 0.5 * Math.sin((now / 1000) * Math.PI * 3));
	/** the late seat's frame: its card plus 6 units a side; its booth's: the booth's plate (C + 10 wide, 0.62 C high) */
	const SEAT_FRAME = { w: CARD.w + 12, h: CARD.h + 12 };
	const BOOTH_FRAME = { w: C + 10, h: C * 0.62 };
	/** the unpaid seats at the BONUS's end: white (as drawn) to 0x6b6b6b over UNPAID_FADE ms from the settlement */
	const UNPAID_FADE = 350;
	const UNPAID_LEVEL = 0x6b;
	const unpaidTint = $derived.by(() => {
		if (!b.endedAt) return 0xffffff;
		const k = Math.max(0, Math.min(1, (now - b.endedAt) / UNPAID_FADE));
		const v = Math.round(255 - (255 - UNPAID_LEVEL) * k);
		return (v << 16) | (v << 8) | v;
	});
	const towerAge = $derived(fx.tower ? (now - fx.tower.start) / 1000 : 0);
	/** the tower's drawn size; the glasses stand at fractions of it (bowl centres of the first painted tower's
	 *  512 px drawing), bottom row first; the pour drawings were painted over exactly this stack (make_refs.py) */
	const TW = C * 2;
	/** the tower stands on its column's bottom seat */
	const TOWER_Y = bonusRowY(1) + C * 0.15;
	const GLASS = 0.195;
	const GLASSES = [
		[0.195, 0.83], [0.381, 0.83], [0.566, 0.83], [0.752, 0.83],
		[0.273, 0.664], [0.465, 0.664], [0.654, 0.664],
		[0.371, 0.504], [0.557, 0.504],
		[0.465, 0.342],
	].map(([u, v], i) => ({ i, x: (u - 0.5) * TW, y: (v - 0.5) * TW + 0.055 * TW, side: u < 0.47 ? -1 : 1 }));
	/** glass i drops in at STACK.at + i * STACK.step over STACK.drop s; the stack is up at STACK.up, then the drawn
	 *  act runs (pour 0.7 s, then its last drawing holds; topple: each glass's 0.7 s spill, the upper ones first).
	 *  Turbo builds faster and plays the drawings 1.2x (A7 keeps highlights at 0.6-0.8x), so the whole act still
	 *  plays inside towerBuild: normal up 1.15 s, pour over by 1.85 s, the last glass gone by 2.24 s of 2.4; turbo
	 *  up 0.75 s, pour over by 1.33 s, the last glass gone by 1.66 s of 1.7. `up` and `speed` are refTiming's
	 *  (towerStackUp / towerActSpeed): the handler starts the toppling's sound from them. */
	const STACK = $derived({
		...(stateBet.isTurbo ? { at: 0.1, step: 0.05, drop: 0.14 } : { at: 0.2, step: 0.09, drop: 0.18 }),
		up: paced(TIMING.yacht.towerStackUp),
		speed: paced(TIMING.yacht.towerActSpeed),
	});
	const glassIn = (i: number) => STACK.at + i * STACK.step;
	/** ms into the drawn act (act time: turbo runs it 1.2x) */
	const actMs = $derived(fx.tower ? (towerAge - STACK.up) * 1000 * STACK.speed : -1);
	const pourDrawing = $derived(fx.tower?.success ? drawingAt(POUR_HOLDS, actMs) : 0);
	/** a poured tower clears off in its success hold, so the doubled guests under it show before the next beat */
	const towerOut = $derived(fx.tower?.success ? Math.max(0, Math.min(1, (towerAge - paced(TIMING.yacht.towerBuild) - 0.05) / 0.3)) : 0);
	/** toppling: the upper glasses go first, 25 ms of act time apart */
	const SPILL_MS = actLength(SPILL_HOLDS);
	const spillMs = (g: (typeof GLASSES)[number]) => (fx.tower && !fx.tower.success ? actMs - TIMING.yacht.towerSpillLead * 1000 - (9 - g.i) * 25 : -1);
	const glassAt = (g: (typeof GLASSES)[number]) => {
		const p = Math.max(0, Math.min(1, (towerAge - glassIn(g.i)) / STACK.drop));
		const drop = (1 - easeOutCubic(p)) * -40;
		const ms = spillMs(g);
		if (ms <= 0) return { x: g.x, y: g.y + drop, r: 0, a: p, n: 1 };
		// it tips toward its own side as its champagne spills (the drawings), slides off and drops, then fades
		const f = ms / 1000;
		const q = Math.min(1, ms / SPILL_MS);
		return {
			x: g.x + g.side * f * 80,
			y: g.y + 260 * f * f,
			r: g.side * 1.75 * Math.pow(q, 1.3),
			a: 1 - Math.max(0, Math.min(1, (ms - SPILL_MS + 120) / 220)),
			n: drawingAt(SPILL_HOLDS, ms),
		};
	};
	const glassUnit = GLASS * TW * 1.1;
	const spillPlace = boxPlace(SPILL_BOX, glassUnit);
	const spillAnchor = boxAnchor(SPILL_BOX);
	const pourPlace = boxPlace(POUR_BOX, TW);
	const TITLE_STYLE = { fontFamily: GAME_FONT, fontWeight: '800' as const, fontSize: 24, fill: GREY.ink };
	const TITLE_W = C * 2.2;
	const titleFit = $derived.by(() => {
		const i = ink(copy('champagneTower') || ' ', TITLE_STYLE);
		const k = Math.min(1, (TITLE_W - 44) / Math.max(1, i.w));
		return { k, x: i.x * k, y: i.y * k };
	});
	/** the tower's title is wider than a column: on an edge column it slides in to stay on the board */
	const towerTitleShift = $derived.by(() => {
		if (!fx.tower) return 0;
		const x = bonusColX(fx.tower.reel);
		const half = TITLE_W / 2 + 28;
		return Math.min(BONUS.width - half, Math.max(half, x)) - x;
	});
</script>

<Container x={layout.x} y={layout.y + kickOffset(now)} scale={layout.scale} pivot={{ x: BONUS.width / 2, y: BONUS.height / 2 }}>
	<PaintedPlate key="ypUiBonusBack" width={BONUS.width} height={BONUS.height} border={BONUS_PLATE} />
	<!-- RESPINS / TOTAL on the painted counter bar, as wide as the seat columns -->
	<PaintedPlate key="ypUiHeader" x={COUNTERS.x} y={BONUS.countersY - COUNTERS.h / 2} width={COUNTERS.w} height={COUNTERS.h} border={COUNTERS.h / 127} />
	<!-- RESPINS on the painted navy plate; the last respins on the coral one, beating with the heartbeat, its glow the
	     same plate laid over it additively, larger. Mounted always, shown or hidden: a pixi child mounted later by an
	     {#if} is appended over the RESPINS text and hid it -->
	<Container x={RESPIN_PLATE.x + RESPIN_PLATE.w / 2} y={BONUS.countersY} scale={plateGrow}>
		<PaintedPlate key="ypRespinsPlateNavy" centred width={RESPIN_PLATE.w} height={RESPIN_PLATE.h} border={RESPIN_PLATE.h / 128} visible={!lastSpins} />
		<PaintedPlate key="ypRespinsPlateCoral" centred width={RESPIN_PLATE.w + 8} height={RESPIN_PLATE.h + 4} border={(RESPIN_PLATE.h + 4) / 128} blendMode="add" alpha={0.15 + 0.45 * beat} visible={lastSpins} />
		<PaintedPlate key="ypRespinsPlateCoral" centred width={RESPIN_PLATE.w} height={RESPIN_PLATE.h} border={RESPIN_PLATE.h / 128} visible={lastSpins} />
	</Container>
	<Text anchor={{ x: 0, y: 0.5 }} x={COUNTERS.x + 50} y={BONUS.countersY} scale={lastSpins ? 1 + 0.06 * beat : 1} text={`${gameText('respins')} ${b.respins}`} style={label(24)} />
	<Text anchor={{ x: 1, y: 0.5 }} x={COUNTERS.x + COUNTERS.w - 50} y={BONUS.countersY} text={`${gameText('total')} ${bookEventAmountToCurrencyString(Math.round(b.total * 100))}`} style={label(22, GREY.light)} />
	{#each b.grid as column, col (col)}
		{#each column as cell, row (row)}
			{@const booth = row === BONUS.seats}
			{@const spin = !booth && spinning(col, row)}
			<Container x={bonusColX(col)} y={bonusRowY(row)}>
				<!-- an empty booth is the plain cream plate, an open one the gold plate with its stars -->
				<Sprite key={booth ? (cell.name === 'BOOTH' ? 'ypBOOTH' : 'ypBOOTHClosed') : 'ypSEAT'} anchor={0.5} width={C} height={C} visible={!spin} />
				{#if spin}
					<!-- drawn by the seat reels below -->
				{:else if cell.name === 'F'}
					<Container scale={popScale(cell)} tint={unpaidTint}>
						<Sprite key={guestKey(cell.multiplier, true)} anchor={0.5} width={C * 0.94} height={C * 0.94} />
						<!-- her value on her tier's plaque (symbols batch A), hanging off the tile's foot -->
						<Container y={C * 0.47 + C * 0.94 * PLAQUE.drop - C * 0.94 * PLAQUE.width * 0.25}>
							<Sprite key={plaqueKey(cell.multiplier, true)} anchor={0.5} width={C * 0.94 * PLAQUE.width} height={C * 0.94 * PLAQUE.width * 0.5} />
							<Container scale={fit(tagW[`${col},${row}`] ?? 1, C * 0.94 * PLAQUE.width * 0.8)}>
								<Text
									anchor={0.5}
									text={bookEventAmountToCurrencyString(shownValue(cell) * 100)}
									style={plaqueNum}
									onresize={({ width }) => (tagW[`${col},${row}`] = width)}
								/>
							</Container>
						</Container>
					</Container>
				{:else if cell.name === 'BOOTH' && shownValue(cell) > 0}
					<!-- a booth shows its figure once the first guest has walked in, not a bare $0.00 -->
					<!-- on the booth's gold plate (ypBOOTH ink: plate 180-327 of 512, 0.64 of the width) -->
					<Container y={-C * 0.005} scale={popScale(cell) * fit(tagW[`b${col}`] ?? 1, C * 0.56)}>
						<Text
							anchor={0.5}
							text={bookEventAmountToCurrencyString(shownValue(cell) * 100)}
							style={num(26)}
							onresize={({ width }) => (tagW[`b${col}`] = width)}
						/>
					</Container>
				{/if}
			</Container>
		{/each}
	{/each}
	<!-- the seats spinning this round: each a little reel of seat and guest tiles running down through its card,
	     blurred along the run; one mask for all of them, always mounted (an unmounted pixi-svelte mask dangles) -->
	<Container filters={spinCells.length ? spinBlur : []}>
		<Graphics
			isMask
			draw={(g) => {
				if (!spinCells.length) {
					g.rect(0, 0, 1, 1).fill(0xffffff);
					return;
				}
				for (const c of spinCells) g.roundRect(bonusColX(c.col) - CARD.w / 2, bonusRowY(c.row) - CARD.h / 2, CARD.w, CARD.h, CARD.r).fill(0xffffff);
			}}
		/>
		{#each spinCells as c (`${c.col},${c.row}`)}
			{#each SLOTS as j (j)}
				<Sprite key={stripKey(c.seed, j)} anchor={0.5} x={bonusColX(c.col)} y={bonusRowY(c.row) + C * (j + frac)} width={C} height={C} />
			{/each}
		{/each}
	</Container>
	<!-- the seat that will stop last in a column with two seated: the painted rope frame round it and the wide one round
	     its booth, breathing (the same drawing added over it). One slot per column, mounted always -->
	{#each Array.from({ length: BONUS.cols }) as _c, col (col)}
		{@const l = lateSeats.find((s) => s.col === col)}
		<Container x={bonusColX(col)} visible={!!l} alpha={l?.a ?? 0}>
			<Container y={bonusRowY(l?.row ?? 0)}>
				<PaintedPlate key="ypCellFrame" centred width={SEAT_FRAME.w} height={SEAT_FRAME.h} border={SEAT_FRAME.w / 512} />
				<PaintedPlate key="ypCellFrame" centred width={SEAT_FRAME.w} height={SEAT_FRAME.h} border={SEAT_FRAME.w / 512} blendMode="add" alpha={0.1 + 0.25 * latePulse} />
			</Container>
			<Container y={bonusRowY(BONUS.seats)}>
				<PaintedPlate key="ypCellFrameWide" centred width={BOOTH_FRAME.w} height={BOOTH_FRAME.h} border={BOOTH_FRAME.w / 640} />
				<PaintedPlate key="ypCellFrameWide" centred width={BOOTH_FRAME.w} height={BOOTH_FRAME.h} border={BOOTH_FRAME.w / 640} blendMode="add" alpha={0.1 + 0.25 * latePulse} />
			</Container>
		</Container>
	{/each}
	{#if boothLit}
		<!-- a column filling its booth (fx.boothLit): the other tables dim, this one's three seats framed in the painted rope
		     and its booth lit, breathing; the reply cards then fly over this (FxLayer) -->
		{#each Array.from({ length: BONUS.cols }) as _c, col (col)}
			{#if col !== boothLit.reel}
				<Rectangle x={bonusColX(col) - C / 2 - 3} y={BONUS.gridY - 8} width={C + 6} height={bonusRowY(BONUS.seats) + C / 2 + 14 - BONUS.gridY} backgroundColor={GREY.ink} alpha={0.55 * boothLit.in} />
			{/if}
		{/each}
		<Sprite key="ypTeaseFrame" anchor={0.5} x={bonusColX(boothLit.reel)} y={(BONUS.gridY + bonusRowY(BONUS.seats - 1) + C / 2 + 26) / 2} width={C + 16} height={bonusRowY(BONUS.seats - 1) + C / 2 + 34 - BONUS.gridY} alpha={boothLit.in} />
		<Sprite key="ypTeaseFrame" anchor={0.5} x={bonusColX(boothLit.reel)} y={(BONUS.gridY + bonusRowY(BONUS.seats - 1) + C / 2 + 26) / 2} width={C + 16} height={bonusRowY(BONUS.seats - 1) + C / 2 + 34 - BONUS.gridY} blendMode="add" alpha={boothLit.in * (0.3 + 0.4 * boothLit.pulse)} />
		<Sprite key="ypBurst" anchor={0.5} x={bonusColX(boothLit.reel)} y={bonusRowY(BONUS.seats)} width={C * 1.7} height={C * 1.7} rotation={boothLit.age * 0.6} alpha={boothLit.in * 0.7} />
		<Sprite key="ypBOOTH" anchor={0.5} x={bonusColX(boothLit.reel)} y={bonusRowY(BONUS.seats)} width={C} height={C} blendMode="add" alpha={boothLit.in * (0.06 + 0.14 * boothLit.pulse)} />
	{/if}
	{#if fx.tower}
		<!-- the champagne tower over its column: ten coupes stacking up, then it pours (the painted tower,
		     bottle and all) or topples, the glasses sliding off and tumbling down -->
		<Container x={bonusColX(fx.tower.reel)} y={TOWER_Y} alpha={1 - towerOut}>
			{#if pourDrawing >= 2}
				<!-- the pour: drawings 2-8 painted over the stack itself (drawing 1 is the stack), so it hands over in place -->
				<Sprite key={pourKey(pourDrawing)} x={pourPlace.x} y={pourPlace.y} width={pourPlace.width} height={pourPlace.height} />
			{:else}
				{#each GLASSES as g (g.i)}
					{@const at = glassAt(g)}
					{#if at.n <= 1}
						<Sprite key="ypCoupe" anchor={0.5} x={at.x} y={at.y} rotation={at.r} width={glassUnit} height={glassUnit} alpha={at.a} />
					{:else}
						<!-- a toppling glass: the spill drawing turns about the glass's centre; a left-hand glass is mirrored -->
						<Container x={at.x} y={at.y} rotation={at.r} scale={{ x: g.side, y: 1 }} alpha={at.a}>
							<Sprite key={spillKey(at.n)} anchor={spillAnchor} width={spillPlace.width} height={spillPlace.height} />
						</Container>
					{/if}
				{/each}
			{/if}
			<!-- its title in the clear band under the counters, never over a guest's value -->
			<Container x={towerTitleShift} y={(BONUS.countersY + 26 + BONUS.gridY) / 2 - TOWER_Y} alpha={Math.min(1, towerAge / 0.3) * (fx.tower.success ? 1 : 1 - Math.max(0, Math.min(1, (actMs - 60) / 330)))}>
				<PaintedPlate key="ypUiTicket" centred width={TITLE_W} height={44} border={0.28} />
				<Text anchor={0.5} x={titleFit.x} y={titleFit.y} scale={titleFit.k} text={copy('champagneTower')} style={TITLE_STYLE} />
			</Container>
		</Container>
	{/if}
	<FxLayer space="bonus" />
</Container>
