<script lang="ts">
	/**
	 * The BONUS (hold-and-win) board, grey interim:
	 *   RESPINS / TOTAL counters
	 *   upper row, 6 cells redrawn every round (slides out left, in from the right)
	 *   lower grid, 6 columns x 4 rows (rows 3-4 locked until dynamite opens them)
	 *   vault row, one vault per column (opens when its column's rows 3 and 4 are open)
	 * The teller (the collector) is a cell on the grid. The side character never
	 * enters the board. Every value shown is the maths' own (the reveal, the
	 * events' multiplier / totalMultiplier); counts in between are only for show.
	 *
	 * The anticipation round (12-08, new-games/tunnel-teller/anticipation-1208):
	 *   A1 a big pile (GOLDS, BULLION) in the upper row lights a gold frame as the row comes to rest and a light
	 *      sweeps across it; the frame goes out as its column dims (a pile that drops keeps it; FxLayer draws the drop)
	 *   B1 the RESPINS count plate turns red at 1 and 0 left, the lit lamp pulses at 1, the dark lamps blink once as
	 *      the last respin starts; rescued at 1 or 0 the lamps light one by one with sparks (fx.rescue). The count
	 *      shown steps with the lamps and lands on the maths' own value.
	 */
	import { untrack } from 'svelte';
	import { Container, Sprite, Text, Rectangle, Graphics } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';

	import { getContext } from '../game/context';
	import { fx } from '../game/stateFx.svelte';
	import { clock, progress, easeInQuart, easeOutQuart, keyed } from '../game/clock.svelte';
	import { TIMING, paced } from '../game/refTiming';
	import { kickOffset } from '../game/impact';
	import { beatPos, onBeat, drawnAt, drawnTable, drawnCycle } from '../game/drawnTime';
	import { BONUS, UPPER_KEY, LOWER_KEY, GREY, bonusColX, bonusRowY } from '../game/constants';
	import { GAME_FONT, NUMBER_FONT } from '../game/fonts';
	import { gameText } from '../game/i18nText';
	import type { BonusCell } from '../game/types';
	import FxLayer from './FxLayer.svelte';
	import PaintedPlate from './PaintedPlate.svelte';
	import { ink, fitInk, PLATE_FIELDS, type Ink } from '../game/inkCentre';
	import { ANTICIPATION } from '../game/anticipation';

	const context = getContext();
	const b = $derived(context.stateGame.bonus);
	const layout = $derived(context.stateGameDerived.bonusLayout());
	const now = $derived(clock.now);
	const C = BONUS.cell;
	/** the ink well under the upper row, the grid and the vaults (the grid runs the board's full
	 *  width, over the back's side rails), board units; the back's top band keeps the counters */
	const WELL = { x: -8, y: 58, w: BONUS.width + 16, h: BONUS.height - 50 };

	const slideX = $derived.by(() => {
		const s = fx.upperSlide;
		if (!s) return 0;
		if (s.phase === 'out') return -easeInQuart(progress(now, s.start, s.end)) * (BONUS.width + C);
		if (!Number.isFinite(s.start) || now < s.start) return BONUS.width + C;
		return (1 - easeOutQuart(progress(now, s.start, s.end))) * (BONUS.width + C);
	});

	// 12-07 ("Poor animations": the BONUS read as a still grid between beats) - nothing here moves a beat in time:
	// (1) the upper row's icons hop once, left to right, as the row comes to rest after sliding in;
	let upperLandAt = $state(-Infinity);
	$effect(() => {
		const sl = fx.upperSlide;
		if (sl && sl.phase === 'in' && Number.isFinite(sl.end)) upperLandAt = sl.end;
	});
	// 12-14 (hand-drawn pass): every beat on this board is drawn on twos, counted from its own start - the hop, a coin's
	// landing, pop and figure, the flip to its metal, a pile giving. Nothing fades: a column dims in two steps, the red
	// count plate and the pile's frame cut in, lamps and glints are two or three sizes held. The upper row's slide and
	// the blank coins running through a spinning cell stay on ones (machinery, like the reels and a camera pan).
	const upperHop = (col: number) => {
		const raw = (now - upperLandAt) / 1000 - col * 0.05;
		const t = raw <= 0 ? 0 : onBeat(raw, 2);
		return raw <= 0 || t >= 0.42 ? 0 : keyed([[0, 0], [0.13, -0.13], [0.26, 0], [0.34, -0.035], [0.42, 0]], t) * C;
	};
	// (2) a glint runs across the empty and locked cells' brass rivets, corner to corner, every 3.4 s.
	const glint = (col: number, row: number) => {
		const phase = (onBeat(now / 1000, 2) % 3.4) / 0.9;
		const x = (phase - (col + row) / 9) / 0.12;
		return Math.abs(x) >= 1 ? 0 : 1 - x * x;
	};

	const shownValue = (cell: BonusCell) => {
		if (cell.steps && cell.steps.length) {
			let v = cell.multiplier ?? 0;
			for (const s of cell.steps) if (now >= s.at) v = s.value;
			return v;
		}
		return cell.multiplier ?? 0;
	};
	const popScale = (cell: BonusCell) => {
		if (!cell.at) return 1;
		if (now < cell.at) return 0;
		const age = onBeat((now - cell.at) / 1000, 2);
		const rebound = paced(TIMING.bonus.coinRebound);
		if (age >= rebound) return 1;
		const p = age / rebound;
		return 1 + (cell.pop ? 0.3 : 0.18) * Math.sin(p * Math.PI) * (1 - p);
	};
	/** a silver / gold coin shows copper until upgradeAt, then flips to its metal */
	const lowerKey = (cell: BonusCell) => {
		if (cell.upgradeAt && drawnAt(now, cell.upgradeAt) < cell.upgradeAt + (TIMING.bonus.coinUpgrade * 1000) / 2) return LOWER_KEY.BRONZE!;
		return LOWER_KEY[cell.name] ?? LOWER_KEY.EMPTY!;
	};
	const upgradeScaleX = (cell: BonusCell) => {
		if (!cell.upgradeAt) return 1;
		const p = progress(drawnAt(now, cell.upgradeAt), cell.upgradeAt, cell.upgradeAt + TIMING.bonus.coinUpgrade * 1000);
		return p <= 0 || p >= 1 ? 1 : Math.max(0.05, Math.abs(Math.cos(p * Math.PI)));
	};
	const vaultValue = (v: (typeof b.vaults)[number]) => {
		if (v.target === undefined || v.countFrom === undefined || v.countTo === undefined) return v.value;
		const p = progress(now, v.countFrom, v.countTo);
		return Math.round(v.value + (v.target - v.value) * p);
	};
	/** a column going dim, 0 lit .. 1 dim: 12-16 a quick fade through the two drawings' values (12-14: two held steps) */
	const dimStep = () => (now < fx.dimAt ? 0 : drawnTable([0, 0.5, 1], (now - fx.dimAt) / 1000, 2));
	const upperAlpha = (col: number) => (fx.potBeat?.reel === col ? 1 : b.dim[col] ? 1 - 0.7 * dimStep() : 1);
	/** an open cell spinning: from the moment the row comes back in to its column's stop */
	const spinOn = (col: number, row: number) =>
		!!fx.bonusSpin && now >= fx.bonusSpin.start && now < fx.bonusSpin.stops[col] && fx.bonusSpin.cells.includes(`${col},${row}`);
	/** blank coins running down through a spinning cell (two copies, faded at the cell's edges) */
	const spinStrip = (col: number, row: number) => {
		const phase = (((now - (fx.bonusSpin?.start ?? now)) / 1000) * 9 + col * 0.37 + row * 0.21) % 1;
		return [phase, phase - 1].map((p) => ({ y: p * C * 1.1, alpha: Math.max(0, 1 - Math.abs(p * 1.1) / 0.62) * 0.8 }));
	};
	/** a coin landing as its cell stops: it comes down past its seat and settles (coinRebound) */
	const landY = (cell: BonusCell) => {
		if (!cell.at || now < cell.at) return 0;
		const p = onBeat((now - cell.at) / 1000, 2) / paced(TIMING.bonus.coinRebound);
		return p >= 1 ? 0 : keyed([[0, -0.35], [0.3, 0.07], [0.6, -0.02], [1, 0]], p) * C;
	};
	const showsNumber = (cell: BonusCell) => cell.numberAt === undefined || now >= cell.numberAt;
	const numberPop = (cell: BonusCell) => (cell.numberAt && Number.isFinite(cell.numberAt) ? keyed([[0, 1.6], [0.12, 0.9], [0.24, 1.08], [0.36, 1]], onBeat(Math.max(0, now - cell.numberAt) / 1000, 2)) : 1);
	const givingScale = (col: number) => {
		let s = 1;
		for (const g of fx.giving) if (g.col === col && now >= g.start) s = Math.max(s, 1 + 0.28 * Math.sin(Math.min(1, (onBeat((now - g.start) / 1000, 2) * 1000) / 450) * Math.PI));
		return s;
	};
    const potValue=()=>{let value=0;for(const step of fx.potBeat?.steps??[])if(now>=step.at)value=step.value;return value;};
	/** the sack collecting: held large, two sizes alternating on threes (was a sine wobble) */
	const upperScale = (col: number) => (fx.potBeat?.reel === col && fx.potBeat.phase !== 'drop' ? 1.24 + drawnCycle([-0.05, 0.05], Math.max(0, now - fx.potBeat.start) / 1000, 3) : givingScale(col));
	/** multiplier tags: the display face's own × is a dot at this size, so the tags use the title face */
	const tag = (size: number) => ({ fontFamily: GAME_FONT, fontWeight: '800' as const, fontSize: size, fill: GREY.ink });
	// ── B1: the RESPINS countdown ──
	/** a rescue's lamps lit so far (each step one more, from where the count stood), or null when none plays */
	const rescueShown = $derived.by(() => {
		const r = fx.rescue;
		if (!r || now < r.start) return null;
		const k = Math.floor((now - r.start) / r.step);
		return k >= 3 ? null : Math.max(r.from, k);
	});
	const shownRespins = $derived(rescueShown ?? b.respins);
	const respinsLit = $derived(Math.max(0, Math.min(3, shownRespins)));
	/** the count plate red at 1 and 0 left (cut on and off) */
	let dangerSince = $state(-Infinity);
	let dangerUntil = $state(-Infinity);
	$effect(() => {
		const on = shownRespins <= 1;
		untrack(() => {
			const t = performance.now();
			if (on && dangerSince <= dangerUntil) dangerSince = t;
			if (!on && dangerSince > dangerUntil) dangerUntil = t;
		});
	});
	const danger = $derived(dangerSince > dangerUntil ? 1 : 0);
	/** each lamp's spark as a rescue lights it: 0..1 over 0.3 s from its step, else -1 */
	const rescueSpark = (i: number) => {
		const r = fx.rescue;
		if (!r) return -1;
		const t = (now - r.start - (i + 1) * r.step) / 1000;
		return t < 0 || t > 0.3 + (i === 2 ? ANTICIPATION.rescueTail - 0.3 : 0) ? -1 : onBeat(t, 2);
	};
	/** the last respin's one blink of the dark lamps */
	const lastBlink = $derived.by(() => {
		const t = (now - fx.lastSpinAt) / 1000;
		return fx.lastSpinAt && t >= 0 && t < ANTICIPATION.lastSpinBlink ? keyed([[0, 0.95], [0.17, 0.95], [0.33, 0.5], [0.42, 0]], onBeat(t, 2)) : 0;
	});

	// ── A1: a big pile's gold frame and light sweep ──
	const bigPile = (cell: BonusCell) => ANTICIPATION.bigPiles.includes(cell.name);
	/** the row is at rest (it has landed in this BONUS and is not sliding out or in) */
	const rowLanded = $derived(Number.isFinite(upperLandAt) && now >= upperLandAt && !fx.upperSlide);
	const pileFrame = (col: number) => {
		// cut in one drawing after the row lands (was a 0.12 s fade)
		const on = (now - upperLandAt) / 1000 >= ANTICIPATION.pileFrameIn ? 1 : 0;
		// its column dims (nothing drops from it this round): the frame goes out with it, on the dim's second step
		const out = b.dim[col] && fx.potBeat?.reel !== col && dimStep() >= 1 ? 1 : 0;
		return on * (1 - out);
	};
	/** the sweep's progress across the pile, 0..1, or -1 outside it */
	const pileSweep = (col: number) => {
		const t = (now - upperLandAt) / 1000 - ANTICIPATION.pileFrameIn - col * ANTICIPATION.pileSweepStagger;
		return t < 0 || t > ANTICIPATION.pileSweep ? -1 : onBeat(t, 2) / ANTICIPATION.pileSweep;
	};
	/** the sweep's two slots: a wide faint one and a narrow bright one (slot width in board units, add alpha) */
	const SWEEP_BANDS = [
		{ w: 38, a: 0.32 },
		{ w: 14, a: 0.5 },
	];
	const label =(size: number, fill = GREY.paper) => ({ fontFamily: GAME_FONT, fontWeight: '800' as const, fontSize: size, fill });
	const num = (size: number, fill = GREY.ink) => ({
		fontFamily: NUMBER_FONT,
		fontSize: size,
		fill,
		stroke: { color: fill === GREY.ink ? GREY.paper : GREY.ink, width: 4, join: 'round' as const },
	});
	/**
	 * Ink-centred placement (2026-12-02, Stone: 「這個數字也沒置中」): what to add to an anchor-0.5 Text
	 * at a point so its INK sits there, scaled to fit maxW x maxH. Labels anchored at one side use .y only.
	 */
	type Put = Ink & { k: number };
	const put = (text: string, style: Parameters<typeof ink>[1], maxW = Infinity, maxH = Infinity): Put => {
		const i = ink(text, style);
		const k = fitInk(i, maxW, maxH);
		return { ...i, x: i.x * k, y: i.y * k, w: i.w * k, h: i.h * k, k };
	};
	/** the paper tag every ×n sits on (upper row, sack, teller, vault): 34 px high, as wide as the figure needs */
	const TAG_H = 34;
	const tagW = (p: Put) => Math.max(66, p.w + 18);
	const COIN = PLATE_FIELDS.bonusCoin;
	const COIN_S = C * 0.94;
</script>

<!-- the board takes its hits as one piece (impact.ts kick: coins seating, a key / the vault opening) -->
<Container x={layout.x} y={layout.y + kickOffset(now)} scale={layout.scale} pivot={{ x: BONUS.width / 2, y: BONUS.height / 2 }}>
	<Sprite key="ttBonusBack" width={BONUS.width} height={BONUS.height} />
	<!-- The back's own drawers (a 6x6 safe-deposit wall) and its row of brass knobs do not line
	     up with this board's 6x4 grid and upper row: they showed between the cells as knobs and
	     double frames (Stone 12-01: "the FG colours are too busy"). Its riveted frame stays; the
	     inside is one flat ink well, with a warmer shelf for the upper row. -->
	<!-- the well: the painted calm backing (ink, faint hatching only at its edges) and a timber shelf the
	     upper row stands on (12-03: was a code-drawn flat fill and a warm rect; same calm, now painted) -->
	<PaintedPlate key="ttUiBonusBack" x={WELL.x} y={WELL.y} width={WELL.w} height={WELL.h} border={0.2} />
	<PaintedPlate key="ttUiShelf" x={WELL.x + 10} y={BONUS.upperY + C * 0.5 - 6} width={WELL.w - 20} height={26} border={0.36} />

	<!-- counters: one painted sign plank under both, end caps only at its two outer ends -->
	<PaintedPlate key="ttUiHeader" x={-6} y={BONUS.countersY - 28} width={648} height={56} border={0.2} />
	<!-- counters -->
	<Container x={136} y={BONUS.countersY}>
		<!-- B1: the count plate's dark field turned the print's red at 1 and 0 left, breathing a little (always
		     mounted: pixi appends a conditional child last, over the lamps and the figures) -->
		<!-- 12-11: the painted red enamel field (was a code-drawn round rect) -->
		<PaintedPlate key="ttUiRespinsDanger" x={-124} y={-19} width={244} height={38} border={0.5} alpha={drawnCycle([0.82, 1], now / 1000, 12)} visible={danger > 0} />
		<!-- the RESPINS lamps lit / dark (12-03: were code dots on a code ink pill) -->
		{#each [0, 1, 2] as i (i)}
			{@const sp = rescueSpark(i)}
			<Sprite key={i < respinsLit ? 'ttUiLampOn' : 'ttUiLampOff'} anchor={0.5} x={50 + i * 26} y={0} width={24} height={24} />
			<!-- B1: the lit lamp pulsing at 1 left; the dark lamps' one red blink as the last respin starts; a rescue's light -->
			<Sprite
				key="ttUiLampOn"
				anchor={0.5}
				x={50 + i * 26}
				y={0}
				width={24 * (sp >= 0 ? 1 + 0.35 * Math.sin(Math.min(1, sp / 0.3) * Math.PI) : 1)}
				height={24 * (sp >= 0 ? 1 + 0.35 * Math.sin(Math.min(1, sp / 0.3) * Math.PI) : 1)}
				blendMode="add"
				tint={lastBlink > 0 && i >= respinsLit ? GREY.mid : 0xffffff}
				alpha={sp >= 0 ? 0.9 * (1 - Math.min(1, sp / 0.3)) : i < respinsLit && shownRespins === 1 ? drawnCycle([0.25, 0.6], now / 1000, 10) : i >= respinsLit ? lastBlink : 0}
				visible={sp >= 0 || (i < respinsLit && shownRespins === 1) || (i >= respinsLit && lastBlink > 0)}
			/>
			<!-- a rescue's spark off each lamp as it lights (the third the biggest) -->
			<Sprite
				key="ttFxSparkle"
				anchor={0.5}
				x={50 + i * 26 + 8}
				y={-10}
				rotation={sp * 3}
				width={(i === 2 ? 46 : 30) * Math.sin(Math.min(1, sp / (i === 2 ? ANTICIPATION.rescueTail : 0.3)) * Math.PI)}
				height={(i === 2 ? 46 : 30) * Math.sin(Math.min(1, sp / (i === 2 ? ANTICIPATION.rescueTail : 0.3)) * Math.PI)}
				visible={sp >= 0}
			/>
		{/each}
		{@const rl = put(gameText('respins'), label(18), 112, 40)}
		{@const rn = put(`${shownRespins}`, num(34, GREY.paper))}
		<Text anchor={{ x: 0, y: 0.5 }} x={-114} y={rl.y} scale={rl.k} text={gameText('respins')} style={label(18)} />
		<Text anchor={0.5} x={18 + rn.x} y={rn.y} text={`${shownRespins}`} style={num(34, GREY.paper)} />
	</Container>
	<Container x={455} y={BONUS.countersY}>
		{@const tl = put(gameText('total'), label(20), 66, 40)}
		{@const tx = put(`×${b.total}`, { ...tag(32), fill: GREY.paper }, 128, 44)}
		{@const ta = put(bookEventAmountToCurrencyString(b.total * 100), label(18, GREY.light), 96, 40)}
		<Text anchor={{ x: 0, y: 0.5 }} x={-156} y={tl.y} scale={tl.k} text={gameText('total')} style={label(20)} />
		<Text anchor={{ x: 0, y: 0.5 }} x={-84} y={tx.y} scale={tx.k} text={`×${b.total}`} style={{ ...tag(32), fill: GREY.paper }} />
		<Text anchor={{ x: 1, y: 0.5 }} x={158} y={ta.y} scale={ta.k} text={bookEventAmountToCurrencyString(b.total * 100)} style={label(18, GREY.light)} />
	</Container>

	<!-- upper row, clipped to the board while it slides -->
	<Container>
		<Rectangle isMask x={0} y={BONUS.upperY - C} width={BONUS.width} height={C * 2} />
		<Container x={slideX}>
			{#each b.upper as cell, col (col)}
				<Container x={bonusColX(col)} y={BONUS.upperY + upperHop(col)} alpha={fx.spentUpper.includes(col)?0:upperAlpha(col)} scale={upperScale(col)}>
					<!-- Always mount the backlight before the icon: pixi children are
					     appended when conditional components mount. -->
                    <Sprite key="ttFxSparkle" anchor={0.5} width={C*1.45} height={C*1.45} rotation={beatPos(now / 1000, 3) * 0.114} alpha={fx.potBeat?.reel===col && fx.potBeat.phase!=='drop'?0.35:0} />
					<Sprite key={UPPER_KEY[cell.name] ?? 'ttUpCOINS'} anchor={0.5} width={C * 0.96} height={C * 0.96} />
					<!-- A1: a big pile's light sweep: the pile drawn again additive, seen through a moving diagonal slot (a wide
					     faint one and a narrow bright one), so only the pile's own painted strokes light up. Always mounted
					     with their masks; shown only while it runs. -->
					{@const sw = rowLanded && bigPile(cell) ? pileSweep(col) : -1}
					{#each SWEEP_BANDS as band (band.w)}
						<Container visible={sw >= 0}>
							<Graphics
								isMask
								x={(sw - 0.5) * C * 1.5}
								rotation={0.5}
								draw={(g: PixiGraphics) => {
									g.clear();
									g.rect(-band.w / 2, -C, band.w, C * 2);
									g.fill({ color: 0xffffff });
								}}
							/>
							<Sprite key={UPPER_KEY[cell.name] ?? 'ttUpCOINS'} anchor={0.5} width={C * 0.96} height={C * 0.96} blendMode="add" alpha={band.a} />
						</Container>
					{/each}
					<!-- A1: the gold frame round a big pile once the row is at rest, a glint at its corner -->
					{@const fr = rowLanded && bigPile(cell) ? pileFrame(col) : 0}
					<Sprite key="ttCellLit" anchor={0.5} y={C * 0.04} width={C * 1.04} height={C * 1.04} visible={fr > 0} />
					<Sprite
						key="ttFxSparkle"
						anchor={0.5}
						x={C * 0.47}
						y={-C * 0.44}
						rotation={beatPos(now / 1000, 3) * 0.18}
						width={C * 0.26 * drawnCycle([0.72, 1], now / 1000, 6)}
						height={C * 0.26 * drawnCycle([0.72, 1], now / 1000, 6)}
						visible={fr > 0}
					/>
					{#if fx.potBeat?.reel===col && fx.potBeat.phase==='collect'}
						<!-- the sack's running total on the same tag as the multipliers, inside the shelf -->
						{@const pc = put(`×${potValue()}`, tag(27), 120, TAG_H - 6)}
						<Container y={C * 0.34}>
							<PaintedPlate key="ttUiTicket" centred width={tagW(pc)} height={TAG_H} border={0.12} />
							<Text anchor={0.5} x={pc.x} y={pc.y} scale={pc.k} text={`×${potValue()}`} style={tag(27)} />
						</Container>
					{:else if cell.multiplier}
						{@const um = put(`×${cell.multiplier}`, tag(27), 120, TAG_H - 6)}
						<Container y={C * 0.34}>
							<PaintedPlate key="ttUiTicket" centred width={tagW(um)} height={TAG_H} border={0.12} />
							<Text anchor={0.5} x={um.x} y={um.y} scale={um.k} text={`×${cell.multiplier}`} style={tag(27)} />
						</Container>
					{/if}
				</Container>
			{/each}
		</Container>
	</Container>

	<!-- lower grid -->
	{#each b.grid as column, col (col)}
		{#each column as cell, r (r)}
			<Container x={bonusColX(col)} y={bonusRowY(r + 1)}>
				<Sprite key="ttLoEMPTY" anchor={0.5} width={C} height={C} />
				{#if spinOn(col, r + 1)}
					{#each spinStrip(col, r + 1) as strip, i (i)}
						<Sprite key="ttLoBRONZE" anchor={0.5} y={strip.y} width={C * 0.86} height={C * 0.98} alpha={strip.alpha} />
					{/each}
				{:else if cell.name !== 'EMPTY'}
					<Container y={landY(cell)} scale={{ x: popScale(cell) * upgradeScaleX(cell), y: popScale(cell) }} alpha={cell.name === 'LOCKED' ? 0.5 : 1}>
						<Sprite key={lowerKey(cell)} anchor={0.5} width={C * 0.94} height={C * 0.94} />
						{#if cell.name === 'POT' || cell.name === 'TELLER'}
							{@const lv = put(`×${shownValue(cell)}`, tag(24), C * 0.86, TAG_H - 8)}
							<Container y={C * 0.31}>
								<PaintedPlate key="ttUiTicket" centred width={Math.min(C * 0.94, tagW(lv) - 8)} height={TAG_H} border={0.12} />
								<Text anchor={0.5} x={lv.x} y={lv.y} scale={lv.k} text={`×${shownValue(cell)}`} style={tag(24)} />
							</Container>
						{:else if cell.multiplier && showsNumber(cell)}
							<!-- the figure on the coin's own cream label, popping around its ink centre -->
							{@const cn = put(`${cell.multiplier}`, num(36), COIN.w * COIN_S * 0.86, COIN.h * COIN_S * 0.9)}
							<Container x={COIN.cx * COIN_S} y={COIN.cy * COIN_S} scale={numberPop(cell)}>
								<Text anchor={0.5} x={cn.x} y={cn.y} scale={cn.k} text={`${cell.multiplier}`} style={num(36)} />
							</Container>
						{/if}
					</Container>
				{/if}
				<!-- the glint: always mounted (pixi children append on mount), a glint of ore in a blocked cell's rocks -->
				{@const gl = cell.name === 'LOCKED' && !spinOn(col, r + 1) ? glint(col, r + 1) : 0}
				<Sprite key="ttFxSparkle" anchor={0.5} x={C * 0.04} y={-C * 0.1} width={C * 0.3 * (0.6 + 0.4 * gl)} height={C * 0.3 * (0.6 + 0.4 * gl)} rotation={gl * 0.5} visible={gl > 0.15} />
			</Container>
		{/each}
	{/each}

	<!-- vault row -->
	{#each b.vaults as v, col (col)}
		<Container x={bonusColX(col)} y={BONUS.vaultY}>
			<Sprite key={v.open ? 'ttVaultOpen' : 'ttVaultClosed'} anchor={0.5} width={C} height={BONUS.vaultH} />
			{#if v.open}
				{@const vv = put(`×${vaultValue(v)}`, tag(24), C * 0.86, TAG_H - 8)}
				<Container y={8}>
					<PaintedPlate key="ttUiTicket" centred width={Math.min(C * 0.94, tagW(vv) - 8)} height={TAG_H} border={0.12} />
					<Text anchor={0.5} x={vv.x} y={vv.y} scale={vv.k} text={`×${vaultValue(v)}`} style={tag(24)} />
				</Container>
			{/if}
		</Container>
	{/each}

	<FxLayer space="bonus" />
</Container>
