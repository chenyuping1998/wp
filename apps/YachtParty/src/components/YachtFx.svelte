<script lang="ts">
	/**
	 * The reel board's feature beats (greybox), board units (BoardContainer), drawn from the
	 * state the book handlers set with start times:
	 *   - the respin / reel-in cells spinning until their stop (fx.respin);
	 *   - the balloon pick before the FREE GAME (fx.balloons; a tap pops one, pressBalloon);
	 *   - the specials' titles and light: spotlight beam, fireworks bursts, the reel-in column (fx.special);
	 *   - the hosts' collect figure: guests' sum x level x hosts (fx.collect);
	 *   - the FREE GAME head-up strip: spins and the host ladder 4 / 8 / 12 -> x2 / x3 / x10, and the
	 *     level-up beat (stateGame.fg).
	 * Numbers come from config (the ladder) and the events (spins, multipliers); none is typed here.
	 */
	import { Container, Sprite, Text, Rectangle } from 'pixi-svelte';

	import { getContext } from '../game/context';
	import { fx, pressBalloon, balloonButton } from '../game/stateFx.svelte';
	import { clock } from '../game/clock.svelte';
	import { BOARD_SIZES, SYMBOL_SIZE, SYMBOL_SCALE, SYMBOL_KEY, GREY } from '../game/constants';
	import { GAME_FONT, NUMBER_FONT } from '../game/fonts';
	import { copy, type CopyKey } from '../game/copy';
	import config from '../game/config';
	import { TIMING } from '../game/refTiming';

	const context = getContext();
	const now = $derived(clock.now);
	const S = SYMBOL_SIZE;
	const TILE = S * SYMBOL_SCALE;
	/** a spinning cell blurs through the plain symbols only (a scatter flashing by would read as a landing) */
	const SPIN_KEYS = (['H1', 'H2', 'H3', 'H4', 'L1', 'L2', 'L3', 'L4', 'L5'] as const).map((n) => SYMBOL_KEY[n]);
	const label = (size: number, fill = GREY.paper) => ({ fontFamily: GAME_FONT, fontWeight: '800' as const, fontSize: size, fill, stroke: { color: GREY.ink, width: 4, join: 'round' as const } });
	const num = (size: number, fill = GREY.paper) => ({ fontFamily: NUMBER_FONT, fontSize: size, fill, stroke: { color: GREY.ink, width: 4, join: 'round' as const } });

	// ── respin cells ──
	const spinningCells = $derived.by(() => {
		const r = fx.respin;
		if (!r) return [];
		return r.cells
			.filter((k) => now >= r.start && now < (r.stops[k] ?? Infinity))
			.map((k) => {
				const [reel, row] = k.split(',').map(Number);
				return { k, reel, row, key: SPIN_KEYS[(Math.floor(now / 55) + reel * 3 + row * 5) % SPIN_KEYS.length] };
			});
	});

	// ── balloons: two even rows over the board ──
	const balloonAt = (slot: number, count: number) => {
		const per = Math.ceil(count / 2);
		return { x: (BOARD_SIZES.width * ((slot % per) + 0.5)) / per, y: S * (0.85 + Math.floor(slot / per) * 1.3) };
	};
	const prizeText = (prize: string) => copy(`prize_${prize}` as CopyKey);
	const pickOf = (slot: number) => fx.balloons?.picks.find((p) => p.slot === slot);
	/** after the last pick: seconds since, the balloons' drift-off (0..1) and the prizes won, in pick order */
	const balloonsDoneAge = $derived(fx.balloons?.doneAt ? (now - fx.balloons.doneAt) / 1000 : 0);
	const driftOff = $derived(Math.min(1, balloonsDoneAge / 1.2));
	const wonPrizes = $derived(fx.balloons?.doneAt ? fx.balloons.picks.filter((p) => p.prize !== 'end') : []);
	const summaryAt = (i: number) => TIMING.yacht.balloonSummaryLead + i * TIMING.yacht.balloonSummaryGap;

	// ── specials ──
	const specialAge = $derived(fx.special ? (now - fx.special.start) / 1000 : 0);
	const specialTitle = $derived(fx.special ? copy(fx.special.kind === 'reelIn' ? 'reelIn' : fx.special.kind) : '');
	/** the spotlight beam sweeps the board left to right and back */
	const beamX = $derived(fx.special?.kind === 'spotlight' ? BOARD_SIZES.width * (0.5 - 0.42 * Math.cos(specialAge * 1.6)) : 0);

	// ── FREE GAME strip ──
	const inFreeGame = $derived(context.stateGame.scene === 'freegame' && context.stateGame.feature === 'FREE');
	const fg = $derived(context.stateGame.fg);
	const steps = Object.entries(config.levels).map(([wilds, mult]) => ({ wilds: Number(wilds), mult }));
	const levelBeatAge = $derived(fg.levelBeat ? (now - fg.levelBeat.start) / 1000 : 0);
	const levelBeatScale = $derived(fg.levelBeat ? (fg.levelBeat.multiplier >= 10 ? 1.6 : fg.levelBeat.multiplier >= 3 ? 1.3 : 1.1) * Math.min(1, levelBeatAge / 0.2) : 0);
	const collectText = $derived.by(() => {
		const c = fx.collect;
		if (!c) return '';
		const head = `×${c.sum}`;
		return c.doneAt ? `${head}  ×${c.level}  ×${c.hosts}` : head;
	});
</script>

{#each spinningCells as c (c.k)}
	<Container x={S * (c.reel + 0.5)} y={S * (c.row + 0.5) + ((now / 9) % 24) - 12}>
		<Sprite key={c.key} anchor={0.5} width={TILE * 0.9} height={TILE * 1.05} alpha={0.5} />
	</Container>
{/each}

{#if fx.special}
	{#if fx.special.kind === 'spotlight'}
		<Rectangle x={beamX - S * 0.6} y={-S * 0.2} width={S * 1.2} height={BOARD_SIZES.height + S * 0.4} backgroundColor={0xffffff} borderRadius={60} alpha={0.22} />
	{:else if fx.special.kind === 'reelIn' && fx.special.reel !== undefined}
		<Rectangle x={S * fx.special.reel + 6} y={6} width={S - 12} height={BOARD_SIZES.height - 12} backgroundColor={0xffffff} borderRadius={20} alpha={0.18 + 0.1 * Math.sin(specialAge * 12)} />
	{:else if fx.special.kind === 'fireworks'}
		{#each [0, 1, 2, 3, 4] as i (i)}
			<Sprite
				key="ttBurst"
				anchor={0.5}
				x={BOARD_SIZES.width * (0.15 + 0.175 * i)}
				y={S * (0.4 + ((i * 7) % 3) * 0.8)}
				width={S * 1.4 * ((specialAge * 1.3 + i * 0.37) % 1)}
				height={S * 1.4 * ((specialAge * 1.3 + i * 0.37) % 1)}
				alpha={1 - ((specialAge * 1.3 + i * 0.37) % 1)}
			/>
		{/each}
	{/if}
	<Container x={BOARD_SIZES.width / 2} y={-S * 0.32} scale={Math.min(1, specialAge / 0.25)}>
		<Text anchor={0.5} text={specialTitle} style={label(54)} />
	</Container>
{/if}

{#if fx.collect}
	<!-- the strip appears with the first guest's figure, not as a bare x0 -->
	<Container x={BOARD_SIZES.width / 2} y={BOARD_SIZES.height + S * 0.3} visible={fx.collect.sum > 0}>
		<Rectangle anchor={0.5} width={460} height={70} backgroundColor={GREY.ink} borderRadius={18} alpha={0.85} />
		<Text anchor={0.5} text={collectText} style={num(40)} />
	</Container>
	{#if fx.collect.hold}
		<!-- a tier-4 guest: the board is dimmed (winLit) and a pool of light falls on her before she is taken -->
		<Rectangle
			anchor={0.5}
			x={S * (fx.collect.hold.reel + 0.5)}
			y={S * (fx.collect.hold.row + 0.5)}
			width={S * 1.15}
			height={S * 1.15}
			backgroundColor={0xffffff}
			borderRadius={S * 0.3}
			alpha={0.18 + 0.12 * Math.sin((now - fx.collect.hold.at) / 60)}
		/>
	{/if}
{/if}

{#if inFreeGame}
	<Container y={-S * 0.36}>
		<Rectangle x={0} y={-30} width={BOARD_SIZES.width} height={60} backgroundColor={GREY.ink} borderRadius={16} alpha={fx.special ? 0 : 0.85} />
		{#if !fx.special}
			<Text anchor={{ x: 0, y: 0.5 }} x={18} text={`${copy('freeGames')} ${fg.spin}/${fg.total}`} style={label(26)} />
			<Text anchor={{ x: 0, y: 0.5 }} x={300} text={`${copy('hosts')} ${fg.wilds}`} style={label(24, GREY.light)} />
			{#each steps as step, i (step.wilds)}
				<Container x={470 + i * 82}>
					<Rectangle anchor={0.5} width={74} height={46} backgroundColor={fg.level === step.mult ? GREY.paper : GREY.dark} borderRadius={10} />
					<Text anchor={0.5} y={-8} text={`×${step.mult}`} style={num(22, fg.level === step.mult ? GREY.ink : GREY.paper)} />
					<Text anchor={0.5} y={13} text={`${step.wilds}`} style={{ fontFamily: GAME_FONT, fontSize: 13, fill: fg.level === step.mult ? GREY.ink : GREY.light }} />
				</Container>
			{/each}
		{/if}
	</Container>
	{#if fg.levelBeat}
		<Container x={BOARD_SIZES.width / 2} y={BOARD_SIZES.height / 2} scale={levelBeatScale}>
			<Rectangle anchor={0.5} width={520} height={150} backgroundColor={GREY.ink} borderRadius={24} alpha={0.88} />
			<Text anchor={0.5} y={-30} text={copy('levelUp')} style={label(40)} />
			<Text anchor={0.5} y={28} text={`×${fg.levelBeat.multiplier}`} style={num(64)} />
		</Container>
	{/if}
{/if}

{#if fx.balloons}
	<Rectangle x={-S * 0.1} y={-S * 0.1} width={BOARD_SIZES.width + S * 0.2} height={BOARD_SIZES.height + S * 0.2} backgroundColor={GREY.ink} borderRadius={24} alpha={0.82} />
	<Container x={BOARD_SIZES.width / 2} y={-S * 0.05}>
		<Text anchor={0.5} text={copy('balloonTitle')} style={label(40)} />
	</Container>
	{#each Array.from({ length: fx.balloons.count }) as _b, slot (slot)}
		{@const pick = pickOf(slot)}
		{@const at = balloonAt(slot, fx.balloons.count)}
		<Container
			x={at.x}
			y={at.y + (pick ? 0 : Math.sin(now / 400 + slot) * 6) - driftOff * S * 0.6}
			alpha={1 - driftOff}
			eventMode={balloonButton.live && !pick ? 'static' : 'none'}
			cursor="pointer"
			onpointertap={() => pressBalloon(slot)}
		>
			{#if !pick}
				<Rectangle anchor={0.5} width={110} height={130} backgroundColor={GREY.light} borderRadius={55} borderColor={GREY.paper} borderWidth={4} />
				<Text anchor={0.5} text="?" style={label(54, GREY.ink)} />
			{:else}
				<Container scale={Math.min(1, (now - pick.at) / 200)}>
					<Rectangle anchor={0.5} width={170} height={74} backgroundColor={pick.prize === 'end' ? GREY.dark : GREY.paper} borderRadius={14} />
					<Text anchor={0.5} text={prizeText(pick.prize)} style={{ fontFamily: GAME_FONT, fontWeight: '800', fontSize: 20, fill: pick.prize === 'end' ? GREY.paper : GREY.ink, wordWrap: true, wordWrapWidth: 160, align: 'center' }} />
				</Container>
			{/if}
		</Container>
	{/each}
	{#each wonPrizes as prize, i (prize.slot)}
		{@const age = balloonsDoneAge - summaryAt(i)}
		{#if age > 0}
			<Container
				x={BOARD_SIZES.width / 2}
				y={BOARD_SIZES.height / 2 + (i - (wonPrizes.length - 1) / 2) * S * 0.55}
				scale={age < 0.25 ? 0.6 + 1.8 * age : 1 + 0.08 * Math.max(0, 1 - (age - 0.25) / 0.3)}
			>
				<Rectangle anchor={0.5} width={S * 3.2} height={S * 0.45} backgroundColor={GREY.paper} borderRadius={16} />
				<!-- ink on paper, no ink stroke: a heavy stroke on bold type closes the counters -->
				<Text anchor={0.5} text={prizeText(prize.prize)} style={{ fontFamily: GAME_FONT, fontWeight: '800', fontSize: 30, fill: GREY.ink }} />
			</Container>
		{/if}
	{/each}
{/if}
