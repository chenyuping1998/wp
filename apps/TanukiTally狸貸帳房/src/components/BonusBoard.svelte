<script lang="ts">
	/**
	 * The BONUS (hold-and-win) board, grey interim:
	 *   RESPINS / TOTAL counters
	 *   upper row, 6 cells redrawn every round (slides out left, in from the right)
	 *   lower grid, 6 columns x 4 rows (rows 3-4 locked until dynamite opens them)
	 *   vault row, one vault per column (opens when its column's rows 3 and 4 are open)
	 * The teller (the collector) lands in a cell, then walks the walkway over the vaults
	 * (Tanuki Tally: bookEventHandlerMap bonusCollector). The side character never
	 * enters the board. Every value shown is the maths' own (the reveal, the
	 * events' multiplier / totalMultiplier); counts in between are only for show.
	 */
	import { Container, Sprite, Text, Rectangle } from 'pixi-svelte';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';

	import { getContext } from '../game/context';
	import { fx } from '../game/stateFx.svelte';
	import { clock, progress, easeInQuart, easeOutQuart, keyed } from '../game/clock.svelte';
	import { TIMING, paced } from '../game/refTiming';
	import { kickOffset } from '../game/impact';
	import { BONUS, UPPER_KEY, LOWER_KEY, GREY, bonusColX, bonusRowY } from '../game/constants';
	import { GAME_FONT, NUMBER_FONT } from '../game/fonts';
	import { gameText } from '../game/i18nText';
	import type { BonusCell } from '../game/types';
	import FxLayer from './FxLayer.svelte';
	import PaintedPlate from './PaintedPlate.svelte';
	import KotanukiSprite from './KotanukiSprite.svelte';
	import KeyTurn from './KeyTurn.svelte';
	import { ink, fitInk, PLATE_FIELDS, type Ink } from '../game/inkCentre';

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
		const age = (now - cell.at) / 1000;
		const rebound = paced(TIMING.bonus.coinRebound);
		if (age >= rebound) return 1;
		const p = age / rebound;
		return 1 + (cell.pop ? 0.3 : 0.18) * Math.sin(p * Math.PI) * (1 - p);
	};
	/** a silver / gold coin shows copper until upgradeAt, then flips to its metal */
	const lowerKey = (cell: BonusCell) => {
		if (cell.upgradeAt && now < cell.upgradeAt + (TIMING.bonus.coinUpgrade * 1000) / 2) return LOWER_KEY.BRONZE!;
		return LOWER_KEY[cell.name] ?? LOWER_KEY.EMPTY!;
	};
	const upgradeScaleX = (cell: BonusCell) => {
		if (!cell.upgradeAt) return 1;
		const p = progress(now, cell.upgradeAt, cell.upgradeAt + TIMING.bonus.coinUpgrade * 1000);
		return p <= 0 || p >= 1 ? 1 : Math.max(0.05, Math.abs(Math.cos(p * Math.PI)));
	};
	const vaultValue = (v: (typeof b.vaults)[number]) => {
		if (v.target === undefined || v.countFrom === undefined || v.countTo === undefined) return v.value;
		const p = progress(now, v.countFrom, v.countTo);
		return Math.round(v.value + (v.target - v.value) * p);
	};
    const upperAlpha=(col:number)=>fx.potBeat?.reel===col?1:b.dim[col]?1-0.7*progress(now,fx.dimAt,fx.dimAt+TIMING.bonus.dim*1000):1;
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
		const p = (now - cell.at) / 1000 / paced(TIMING.bonus.coinRebound);
		return p >= 1 ? 0 : keyed([[0, -0.35], [0.3, 0.07], [0.6, -0.02], [1, 0]], p) * C;
	};
	const showsNumber = (cell: BonusCell) => cell.numberAt === undefined || now >= cell.numberAt;
	const numberPop = (cell: BonusCell) => (cell.numberAt && Number.isFinite(cell.numberAt) ? keyed([[0, 1.6], [0.12, 0.9], [0.24, 1.08], [0.36, 1]], (now - cell.numberAt) / 1000) : 1);
	const givingScale = (col: number) => {
		let s = 1;
		for (const g of fx.giving) if (g.col === col && now >= g.start) s = Math.max(s, 1 + 0.28 * Math.sin(Math.min(1, (now - g.start) / 450) * Math.PI));
		return s;
	};
    const potValue=()=>{let value=0;for(const step of fx.potBeat?.steps??[])if(now>=step.at)value=step.value;return value;};
    const upperScale=(col:number)=>fx.potBeat?.reel===col && fx.potBeat.phase!=='drop'?1.24+Math.sin((now-fx.potBeat.start)/95)*0.055:givingScale(col);
	/** multiplier tags: the display face's own × is a dot at this size, so the tags use the title face */
	const tag = (size: number) => ({ fontFamily: GAME_FONT, fontWeight: '800' as const, fontSize: size, fill: GREY.ink });
	const respinsLit = $derived(Math.max(0, Math.min(3, b.respins)));
	const label = (size: number, fill = GREY.paper) => ({ fontFamily: GAME_FONT, fontWeight: '800' as const, fontSize: size, fill });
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
	/** the walking Teller (Tanuki Tally): slides one column per step with a little hop */
	type Walker = NonNullable<typeof b.walker>;
	const walkP = (w: Walker) => (w.moveStart === undefined || w.moveEnd === undefined ? 1 : progress(now, w.moveStart, w.moveEnd));
	const walkerX = (w: Walker) => {
		const p = walkP(w);
		if (p >= 1 || w.fromReel === undefined) return bonusColX(w.reel);
		const e = p < 0.5 ? 2 * p * p : 1 - 2 * (1 - p) * (1 - p);
		return bonusColX(w.fromReel) + (bonusColX(w.reel) - bonusColX(w.fromReel)) * e;
	};
	const walkerValue = (w: Walker) => {
		let v = w.value;
		for (const s of w.steps ?? []) if (now >= s.at) v = s.value;
		return v;
	};
	const walkerPop = (w: Walker) => {
		if (!w.at || now < w.at) return 1;
		const p = (now - w.at) / 1000 / paced(TIMING.bonus.coinRebound);
		return p >= 1 ? 1 : 1 + 0.2 * Math.sin(p * Math.PI) * (1 - p);
	};
	const WALKER = 84;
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
		<!-- the RESPINS lamps lit / dark (12-03: were code dots on a code ink pill) -->
		{#each [0, 1, 2] as i (i)}
			<Sprite key={i < respinsLit ? 'ttUiLampOn' : 'ttUiLampOff'} anchor={0.5} x={50 + i * 26} y={0} width={24} height={24} />
		{/each}
		{@const rl = put(gameText('respins'), label(18), 112, 40)}
		{@const rn = put(`${b.respins}`, num(34, GREY.paper))}
		<Text anchor={{ x: 0, y: 0.5 }} x={-114} y={rl.y} scale={rl.k} text={gameText('respins')} style={label(18)} />
		<Text anchor={0.5} x={18 + rn.x} y={rn.y} text={`${b.respins}`} style={num(34, GREY.paper)} />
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
				<Container x={bonusColX(col)} y={BONUS.upperY} alpha={fx.spentUpper.includes(col)?0:upperAlpha(col)} scale={upperScale(col)}>
					<!-- Always mount the backlight before the icon: pixi children are
					     appended when conditional components mount. -->
                    <Sprite key="ttFxSparkle" anchor={0.5} width={C*1.45} height={C*1.45} rotation={now/1100} alpha={fx.potBeat?.reel===col && fx.potBeat.phase!=='drop'?0.35:0} />
					{#if cell.name === 'KEY'}
						<!-- the key turns once as the row comes to rest, a beat apart per column -->
						<KeyTurn start={fx.upperSlide?.phase === 'in' && Number.isFinite(fx.upperSlide.end) ? fx.upperSlide.end + col * 60 : undefined} {now} size={C * 0.96} />
					{:else}
						<Sprite key={UPPER_KEY[cell.name] ?? 'ttUpCOINS'} anchor={0.5} width={C * 0.96} height={C * 0.96} />
					{/if}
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

	<!-- Kotanuki, the walker (Tanuki Tally), on the walkway over the vaults: drawn frame by frame (KotanukiSprite) -->
	{#if b.walker}
		{@const w = b.walker}
		{@const wv = put(`×${walkerValue(w)}`, tag(24), C * 0.86, TAG_H - 8)}
		<!-- the drawn walk carries its own bob: no code hop under it -->
		<Container x={walkerX(w)} y={BONUS.walkY - WALKER * 0.42} scale={walkerPop(w)}>
			<KotanukiSprite walker={w} {now} size={WALKER * 1.19} footY={WALKER * 0.5} />
			<Container y={WALKER * 0.36}>
				<PaintedPlate key="ttUiTicket" centred width={Math.min(C * 0.94, tagW(wv) - 8)} height={TAG_H} border={0.12} />
				<Text anchor={0.5} x={wv.x} y={wv.y} scale={wv.k} text={`×${walkerValue(w)}`} style={tag(24)} />
			</Container>
		</Container>
	{/if}

	<FxLayer space="bonus" />
</Container>
