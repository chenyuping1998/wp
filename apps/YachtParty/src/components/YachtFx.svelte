<script lang="ts">
	/**
	 * The reel board's feature beats, board units (BoardContainer), drawn from the state the book
	 * handlers set with start times, on art batch B's painted parts (no code-drawn frames, D8):
	 *   - the trigger's scatters changing (fx.morph): love letters into balloons (FREE GAME); invitations turning
	 *     once round as themselves, growing, coming square in a gold burst, then flying into the board's middle
	 *     to burst (BONUS);
	 *   - the balloon pick before the FREE GAME (fx.balloons; a tap pops one, pressBalloon), the first
	 *     balloon's countdown on its own plate;
	 *   - the specials' titles and light: the spotlight (lamp and beam), fireworks, the reel-in column's
	 *     striped frame and, before its spin, the painted line and hook with the host's card dropping in (fx.special);
	 *   - the hosts' collect figure: guests' sum x level x hosts (fx.collect);
	 *   - the FREE GAME head-up strip (levelStrip.ts): spins, and the host ladder: a plate per level (x1 / x2 / x3 /
	 *     x10) with a painted dot for each host between them (art batch C); a light flies from every host as he lands to the next dot
	 *     (stateGame.fg.sparks), and the dot one short of the next plate blinks white; the level-up beat
	 *     (stateGame.fg.levelBeat: the next plate charges, then the stamp);
	 *   - a big reply card that got away (fx.plaqueMiss): her plaque drifting up and fading (the light behind her is
 *     PlaqueMissLight in Board.svelte).
	 * Numbers come from config (the ladder) and the events (spins, multipliers); none is typed here.
	 */
	import { Container, Sprite, Text, Rectangle } from 'pixi-svelte';
	import PaintedPlate from './PaintedPlate.svelte';
	import WinRope from './WinRope.svelte';

	import { getContext } from '../game/context';
	import { fx, pressBalloon, balloonButton } from '../game/stateFx.svelte';
	import { clock, keyed, easeOutCubic } from '../game/clock.svelte';
	import { BOARD_SIZES, SYMBOL_SIZE, SYMBOL_SCALE, SCATTER_REST_SCALE, GREY, PLAQUE, plaqueKey, presenceScale } from '../game/constants';
	import { STRIP, STEPS, DOTS, stripLayout, stripNow, nextThreshold } from '../game/levelStrip';
	import { GAME_FONT, NUMBER_FONT } from '../game/fonts';
	import { copy, type CopyKey } from '../game/copy';
	import { pick } from '../game/socialTerms';
	import { TIMING } from '../game/refTiming';
	import { ink } from '../game/inkCentre';
	import { featureArt } from '../game/featureArt.svelte';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';

	const context = getContext();
	const now = $derived(clock.now);
	const S = SYMBOL_SIZE;
	const label = (size: number, fill = GREY.paper) => ({ fontFamily: GAME_FONT, fontWeight: '800' as const, fontSize: size, fill, stroke: { color: GREY.ink, width: 4, join: 'round' as const } });
	const num = (size: number, fill = GREY.paper) => ({ fontFamily: NUMBER_FONT, fontSize: size, fill, stroke: { color: GREY.ink, width: 4, join: 'round' as const } });
	/** ink figures on the cream ticket (a light paper edge, no heavy ink stroke: bold type keeps its counters) */
	const inkNum = (size: number) => ({ fontFamily: NUMBER_FONT, fontSize: size, fill: GREY.ink, stroke: { color: GREY.paper, width: 3, join: 'round' as const } });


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
	/** the titles over the housing (the balloon pick, the FREE GAME specials): ink on a paper ticket (12-06: pale type
	 *  straight on the pale sky did not read); long translations shrink to the ticket, ink-centred on it */
	const TITLE_STYLE = { fontFamily: GAME_FONT, fontWeight: '800' as const, fontSize: 40, fill: GREY.ink };
	const TITLE_W = 560;
	/** over the housing; in portrait the cast stands right on the housing, so the title hangs under the board instead
	 *  (the bet bar is away during the pick and the specials, and the collect figure there comes after the special) */
	const portrait = $derived(context.stateLayoutDerived.layoutType() === 'portrait');
	const titleY = $derived(portrait ? BOARD_SIZES.height + S * 0.36 : -S * 0.34);
	const titleFit = (text: string) => {
		const i = ink(text || ' ', TITLE_STYLE);
		const k = Math.min(1, (TITLE_W - 110) / Math.max(1, i.w));
		return { k, x: i.x * k, y: i.y * k };
	};
	/**
	 * 12-13 (review: Low quality assets): the titles fly a painted swallowtail ribbon (art 2026-12-13-cards-transitions,
	 * 1000 x 154: its middle band x 113..885, y 27..106) instead of the plain paper ticket: coral for the FREE GAME's
	 * specials, teal for the balloon pick. Paper type with an ink edge on the band. A feature part: until it is in,
	 * the ticket stands in.
	 */
	const RIBBON = { w: TITLE_W + 220, k: (TITLE_W + 220) / 1000 };
	const RIBBON_STYLE = { ...TITLE_STYLE, fontSize: 44, fill: GREY.paper, stroke: { color: GREY.ink, width: 7, join: 'round' as const } };
	const ribbonFit = (text: string) => {
		const i = ink(text || ' ', RIBBON_STYLE);
		const k = Math.min(1, (772 * RIBBON.k - 60) / Math.max(1, i.w), (79 * RIBBON.k - 10) / Math.max(1, i.h));
		return { k, x: i.x * k, y: -10.5 * RIBBON.k + i.y * k };
	};
	/** the first balloon's countdown (SPEC: 10 s then it pops by itself), whole seconds left, on its own paper plate
	 *  at the title's end; gone with the first pick */
	const countdown = $derived.by(() => {
		const b = fx.balloons;
		if (!b?.countdownEnd || b.picks.length) return null;
		const left = Math.max(0, (b.countdownEnd - now) / 1000);
		const n = Math.ceil(left - 1e-3);
		return { n, tick: 1 - (left - Math.floor(left)) };
	});

	// ── the trigger's scatters changing (fx.morph): each comes back from edge-on as a balloon or a gold card ──
	const MORPH_TINT = 0xffd76a;
	/** an invitation at rest stands 1.2x out of its cell (Symbol.svelte presence) */
	const INVITE = S * SYMBOL_SCALE * SCATTER_REST_SCALE;
	const morphCells = $derived.by(() => {
		const m = fx.morph;
		if (!m) return [];
		const half = (m.flip / 2) * 1000;
		// a balloon floats off as the balloon pick opens; the gold cards fly into the board's middle and burst there
		const rise = m.riseAt ? Math.min(1, (now - m.riseAt) / 600) : 0;
		const flyP = m.kind === 'BONUS' ? Math.max(0, Math.min(1, (now - m.flyAt) / (m.fly * 1000))) : 0;
		const mid = { x: BOARD_SIZES.width / 2, y: BOARD_SIZES.height / 2 };
		const turnMs = m.turn * 1000;
		return m.cells
			.filter((c) => now >= c.at)
			.map((c, i) => {
				const t = now - c.at;
				const home = { x: S * (c.reel + 0.5), y: S * (c.row + 0.5) };
				const e = easeOutCubic(flyP);
				const bob = m.kind === 'FREE' ? Math.sin(now / 380 + i * 1.7) * 5 : 0;
				// an invitation turns on from edge-on once round (|cos|: its lettering never reads mirrored), growing
				const p = Math.min(1, t / turnMs);
				const card = m.kind === 'BONUS';
				return {
					k: `${c.reel},${c.row}`,
					x: home.x + (mid.x - home.x) * e,
					y: home.y + (mid.y - home.y) * e + bob - rise * S * 0.8,
					scaleX: card ? Math.abs(Math.cos(Math.PI / 2 + p * Math.PI * 1.5)) : Math.min(1, t / half),
					flash: card ? Math.max(0, 1 - Math.max(0, t - turnMs) / 400) * (p >= 1 ? 1 : 0) : Math.max(0, 1 - t / 350),
					size: (card ? 1 + (TIMING.yacht.triggerCardGrow - 1) * easeOutCubic(p) : 1) * (1 - 0.35 * e),
					alpha: (1 - rise) * (flyP >= 1 ? 0 : 1),
					slot: (c.reel + c.row) % 6,
				};
			});
	});
	/** the invitations meet in the middle: one big gold burst, 0.5 s */
	const ticketBurst = $derived(fx.morph?.kind === 'BONUS' ? (now - fx.morph.flyAt - fx.morph.fly * 1000) / 500 : -1);

	// ── specials ──
	const specialAge = $derived(fx.special ? (now - fx.special.start) / 1000 : 0);
	const specialTitle = $derived(fx.special ? copy(fx.special.kind === 'reelIn' ? 'reelIn' : fx.special.kind) : '');
	/** the spotlight beam sweeps the board left to right and back */
	const beamX = $derived(fx.special?.kind === 'spotlight' ? BOARD_SIZES.width * (0.5 - 0.42 * Math.cos(specialAge * 1.6)) : 0);
	/** the lamp over the first reel, its lens turned onto the beam's spot on the board's floor; the beam drawing is
	 *  616 x 204 (ypSpotBeam: its narrow end at the lens), laid from the lens to the floor; added warm and faint
	 *  (12-06: a white add at 0.2-0.34 read as a grey wash over the navy cells) */
	const LAMP = { x: S * 0.55, y: -S * 0.34, size: S * 0.62, lens: { x: 0.84, y: 0.41 } };
	const beam = $derived.by(() => {
		const dx = beamX - LAMP.x, dy = BOARD_SIZES.height + S * 0.1 - LAMP.y;
		const len = Math.hypot(dx, dy);
		return { angle: Math.atan2(dy, dx), len, width: (len * 204) / 616 };
	});

	/** the painted hook (ypHook 133 x 256, its eye at 0.758 / 0.12) 80 units tall; the card hangs from the bottom of
	 *  its bend (about 0.43 / 0.9 of the drawing), so the line stops `drop` short to keep the card on the middle cell */
	const HOOK = { w: (80 * 133) / 256, h: 80, bendX: (0.43 - 0.758) * ((80 * 133) / 256), bendY: (0.9 - 0.12) * 80, drop: (0.9 - 0.12) * 80 };
	/** the reel-in's line: it drops over the first 0.75 of the omen and hangs, its card on the middle cell; as the
	 *  reel starts to spin (spinAt) it is yanked back up over 0.28 s. From just above the housing (portrait: the
	 *  housing's own top edge, the cast stands right above it) */
	const reelLine = $derived.by(() => {
		const sp = fx.special;
		if (!sp || sp.kind !== 'reelIn' || sp.reel === undefined || !sp.spinAt) return null;
		const omen = (sp.spinAt - sp.start) / 1000;
		const p = specialAge < omen ? easeOutCubic(Math.min(1, specialAge / (omen * 0.75))) : Math.max(0, 1 - (specialAge - omen) / 0.28);
		return { x: S * (sp.reel + 0.5), top: portrait ? -S * 0.12 : -S * 0.55, bottom: S * 1.25, p, omen: specialAge < omen };
	});

	// ── FREE GAME strip ──
	const inFreeGame = $derived(context.stateGame.scene === 'freegame' && context.stateGame.feature === 'FREE');
	const fg = $derived(context.stateGame.fg);
	const steps = STEPS;
	/** the title and the ladder laid out for this title's width (long translations: the dots close up first) */
	/** the strip's name: the full feature name, or the language's short one when the full one would go under
	 *  STRIP.minText at the widest count (N/N); social play has its own copy of both (house rule E) */
	const stripName = $derived.by(() => {
		const full = pick(copy('freeGames'), copy('freeGamesSocial'));
		const widest = `${full} ${fg.total}/${fg.total}`;
		return stripLayout(ink(widest, label(STRIP.titleSize)).w).fits ? full : pick(copy('freeGamesStrip'), copy('freeGamesStripSocial'));
	});
	const stripTitle = $derived(`${stripName} ${fg.spin}/${fg.total}`);
	const strip = $derived(stripLayout(ink(stripTitle || ' ', label(STRIP.titleSize)).w));
	$effect(() => {
		stripNow.layout = strip;
	});
	/** hosts counted so far on the ladder: the dots lit for good and the lights that have arrived */
	const hostsLit = $derived(fg.dotBase + fg.sparks.filter((p) => p.end <= now).length);
	/** the dot one host short of the next plate blinks white until it lights */
	const blinkDot = $derived(hostsLit < DOTS && nextThreshold(hostsLit) - hostsLit === 1 ? hostsLit : -1);
	const blink = $derived(0.5 + 0.5 * Math.sin((now / 1000) * Math.PI * 4));
	/** a dot's drawn size: its ink (58 of the 64 px drawing) across STRIP.dotR * 2 */
	const DOT_D = (STRIP.dotR * 2 * 64) / 58;
	/** a light in flight from a host's cell to its dot (past the last dot: the top plate), on an arc */
	const sparkFlights = $derived(
		fg.sparks
			.filter((p) => now >= p.start && now < p.end)
			.map((p) => {
				const u = easeOutCubic((now - p.start) / (p.end - p.start));
				const from = { x: S * (p.reel + 0.5), y: S * (p.row + 0.5) };
				const to = { x: strip.dotX[p.dot] ?? strip.plateX[strip.plateX.length - 1], y: STRIP.y };
				return { k: p.start + p.dot, x: from.x + (to.x - from.x) * u, y: from.y + (to.y - from.y) * u - Math.sin(Math.PI * u) * S * 0.5, u };
			}),
	);
	/** the dot that has just lit pops (0.25 s) */
	const dotPop = (i: number) => {
		const sp = fg.sparks.find((p) => p.dot === i);
		if (!sp || now < sp.end) return 0;
		return Math.max(0, 1 - (now - sp.end) / 250);
	};
	/** the level beat (bookEventHandlerMap levelUp): the ladder's next step charges until stampAt, then the stamp */
	const levelStamped = $derived(!!fg.levelBeat && now >= fg.levelBeat.stampAt);
	const levelBeatAge = $derived(fg.levelBeat && levelStamped ? (now - fg.levelBeat.stampAt) / 1000 : 0);
	/** the stamp slams in: from 1.7x its size down to it over 0.16 s, a small rebound, then it stands */
	const levelBeatScale = $derived(
		fg.levelBeat && levelStamped
			? (fg.levelBeat.multiplier >= 10 ? 1.6 : fg.levelBeat.multiplier >= 3 ? 1.3 : 1.1) * keyed([[0, 1.7], [0.16, 0.94], [0.26, 1.04], [0.34, 1]], levelBeatAge)
			: 0,
	);
	/** the charge: the step about to light pulses faster and brighter until the stamp (0..1 of the charge) */
	const chargeStep = $derived(fg.levelBeat && !levelStamped ? steps.findIndex((s) => s.mult === fg.levelBeat!.multiplier) : -1);
	const chargeP = $derived(fg.levelBeat && !levelStamped ? Math.min(1, (now - fg.levelBeat.start) / Math.max(1, fg.levelBeat.stampAt - fg.levelBeat.start)) : 0);
	const chargePulse = $derived(chargeStep < 0 ? 0 : 0.5 + 0.5 * Math.sin(((now - fg.levelBeat!.start) / 1000) * Math.PI * (6 + 10 * chargeP)));
	const collectText = $derived.by(() => {
		const c = fx.collect;
		if (!c) return '';
		// the guests' figures are money on the symbols (Symbol.svelte tag), so their sum is money too (12-06: a bare
		// x502 read as a multiplier); then times the level and the hosts
		const head = bookEventAmountToCurrencyString(c.sum * 100);
		return c.doneAt ? `${head} × ${c.level} × ${c.hosts}` : head;
	});
	// ── a big reply card that got away (fx.plaqueMiss): her plaque drifting off ──
	const TILE = S * SYMBOL_SCALE;
	const missAge = $derived(fx.plaqueMiss ? (now - fx.plaqueMiss.start) / 1000 : -1);
	const missOn = $derived(!!fx.plaqueMiss && missAge >= 0 && missAge < Math.max(fx.plaqueMiss.hold, fx.plaqueMiss.float) + 0.2);
	/** her plaque: where Symbol.svelte hangs it (off the tile's foot, at her presence), rising a cell and fading */
	const missPlaque = (c: { reel: number; row: number; multiplier: number }) => {
		const size = TILE * presenceScale({ name: 'F', multiplier: c.multiplier }, false);
		const w = size * PLAQUE.width;
		const u = Math.min(1, missAge / fx.plaqueMiss!.float);
		return {
			x: S * (c.reel + 0.5),
			y: S * (c.row + 0.5) + size / 2 + size * PLAQUE.drop - w / 4 - S * 0.75 * easeOutCubic(u),
			w,
			alpha: 1 - u * u,
			rot: -0.12 * u,
			text: bookEventAmountToCurrencyString(c.multiplier * 100),
			style: { fontFamily: NUMBER_FONT, fontSize: size * 0.18, fill: GREY.paper, stroke: { color: GREY.ink, width: Math.max(2, size * 0.025), join: 'round' as const } },
		};
	};
	const COLLECT_W = 460;
	const collectFit = $derived.by(() => {
		const i = ink(collectText || ' ', inkNum(40));
		const k = Math.min(1, (COLLECT_W - 90) / Math.max(1, i.w));
		return { k, x: i.x * k, y: i.y * k };
	});
</script>


<!-- the trigger's scatters changed: balloons (FREE GAME) or gold cards (BONUS), under the balloon pick's dim -->
{#each morphCells as c (c.k)}
	<Container x={c.x} y={c.y} alpha={c.alpha}>
		<Sprite key="ypBurst" anchor={0.5} width={S * 1.5 * (1 + 0.4 * (1 - c.flash))} height={S * 1.5 * (1 + 0.4 * (1 - c.flash))} alpha={0.9 * c.flash} tint={fx.morph?.kind === 'BONUS' ? MORPH_TINT : 0xffffff} />
		<Container scale={{ x: c.scaleX * c.size, y: c.size }}>
			{#if fx.morph?.kind === 'FREE'}
				<Sprite key={`ypBalloon${c.slot + 1}`} anchor={{ x: 0.5, y: 0.36 }} width={S * 0.95} height={S * 0.95} />
			{:else}
				<!-- the invitation itself (its own drawing, at the size a scatter rests at), lit gold as it comes square -->
				<Sprite key="ypS2" anchor={0.5} width={INVITE} height={INVITE} />
				<Sprite key="ypS2" anchor={0.5} width={INVITE} height={INVITE} blendMode="add" tint={MORPH_TINT} alpha={0.55 * c.flash} />
			{/if}
		</Container>
	</Container>
{/each}
{#if ticketBurst >= 0 && ticketBurst < 1}
	<Sprite key="ypBurst" anchor={0.5} x={BOARD_SIZES.width / 2} y={BOARD_SIZES.height / 2} width={S * (2.2 + 1.6 * ticketBurst)} height={S * (2.2 + 1.6 * ticketBurst)} rotation={ticketBurst} tint={MORPH_TINT} alpha={1 - ticketBurst} />
	<Sprite key="ypStar" anchor={0.5} x={BOARD_SIZES.width / 2} y={BOARD_SIZES.height / 2} width={S * (0.6 + 0.8 * ticketBurst)} height={S * (0.6 + 0.8 * ticketBurst)} rotation={ticketBurst * 1.5} alpha={1 - ticketBurst} />
{/if}

{#if fx.special}
	{#if fx.special.kind === 'spotlight'}
		<Sprite key="ypSpotBeam" anchor={{ x: 0, y: 0.5 }} x={LAMP.x} y={LAMP.y} rotation={beam.angle} width={beam.len} height={beam.width} blendMode="add" tint={0xffc860} alpha={0.15 * Math.min(1, specialAge / 0.3)} />
		<Sprite key="ypSpotLamp" anchor={LAMP.lens} x={LAMP.x} y={LAMP.y} rotation={beam.angle} width={LAMP.size} height={LAMP.size} />
	{:else if fx.special.kind === 'reelIn' && fx.special.reel !== undefined}
		<!-- the reel's rope frame lights first (brighter during the omen), then breathes while the reel spins -->
		<Sprite key="ypTeaseFrame" anchor={0.5} x={S * (fx.special.reel + 0.5)} y={BOARD_SIZES.height / 2} width={S - 4} height={BOARD_SIZES.height - 4} alpha={Math.min(1, specialAge / 0.15)} />
		<Sprite key="ypTeaseFrame" anchor={0.5} x={S * (fx.special.reel + 0.5)} y={BOARD_SIZES.height / 2} width={S - 4} height={BOARD_SIZES.height - 4} blendMode="add" alpha={reelLine && reelLine.omen ? 0.45 + 0.4 * Math.sin(specialAge * 18) : 0.25 + 0.25 * Math.sin(specialAge * 12)} />
		{#if reelLine}
			<!-- the painted line (ypLine) dropping in over the reel, the painted hook (ypHook) tied on by its eye and the
			     host's card hanging from the hook's bend, yanked up as the reel spins (art batch C: feature art, loaded
			     with the FREE GAME) -->
			{#if featureArt.ready}
				{#key fx.special.start}
					<WinRope points={[{ x: reelLine.x, y: reelLine.top }, { x: reelLine.x, y: reelLine.bottom - HOOK.drop }]} color={0xffffff} progress={reelLine.p} thickness={8} textureKey="ypLine" />
				{/key}
				<Container x={reelLine.x} y={reelLine.top + (reelLine.bottom - HOOK.drop - reelLine.top) * reelLine.p} rotation={0.12 * Math.sin(specialAge * 7)} visible={reelLine.p > 0.02}>
					<!-- 12-08 Stone (pick B of hookcard_ABC.png): the card at 3/4 of a cell, not 1/2 (at 390x844 the half
					     card was ~30x20 px and the glasses did not read). Anchored on its painted top edge (the card's
					     alpha starts at 51/256 = 0.2 of the canvas) a hair below it, so the hook's bend sits in the card's
					     edge at any size instead of floating above it. -->
					<Sprite key="ypFlyHostCard" anchor={{ x: 0.5, y: 0.22 }} x={HOOK.bendX} y={HOOK.bendY} width={S * 0.75} height={S * 0.75} rotation={0.1 * Math.sin(specialAge * 5 + 1)} />
					<Sprite key="ypHook" anchor={{ x: 0.758, y: 0.12 }} width={HOOK.w} height={HOOK.h} />
				</Container>
			{/if}
		{/if}
	{:else if fx.special.kind === 'fireworks'}
		{#each [0, 1, 2, 3, 4] as i (i)}
			<Sprite
				key="ypFirework"
				anchor={0.5}
				x={BOARD_SIZES.width * (0.15 + 0.175 * i)}
				y={S * (0.4 + ((i * 7) % 3) * 0.8)}
				width={S * 1.4 * ((specialAge * 1.3 + i * 0.37) % 1)}
				height={S * 1.4 * ((specialAge * 1.3 + i * 0.37) % 1)}
				alpha={1 - ((specialAge * 1.3 + i * 0.37) % 1)}
			/>
		{/each}
	{/if}
	<Container x={BOARD_SIZES.width / 2} y={titleY} scale={Math.min(1, specialAge / 0.25)}>
		{#if featureArt.ready}
			{@const fit = ribbonFit(specialTitle)}
			<Sprite key="ypRibbonCoral" anchor={0.5} width={RIBBON.w} height={154 * RIBBON.k} />
			<Text anchor={0.5} x={fit.x} y={fit.y} scale={fit.k} text={specialTitle} style={RIBBON_STYLE} />
		{:else}
			{@const fit = titleFit(specialTitle)}
			<PaintedPlate key="ypUiTicket" centred width={TITLE_W} height={84} border={0.5} />
			<Text anchor={0.5} x={fit.x} y={fit.y} scale={fit.k} text={specialTitle} style={TITLE_STYLE} />
		{/if}
	</Container>
{/if}

{#if fx.collect}
	<!-- the strip appears with the first guest's figure, not as a bare x0; it leaves when the amount plate lands
	     (12-23, Stone: WinLines' plate stands in the same place, and one plate there at a time) -->
	<Container x={BOARD_SIZES.width / 2} y={BOARD_SIZES.height + S * 0.3} visible={fx.collect.sum > 0 && !fx.cellPrize}>
		<PaintedPlate key="ypUiTicket" centred width={COLLECT_W} height={76} border={0.5} />
		<Text anchor={0.5} x={collectFit.x} y={collectFit.y} scale={collectFit.k} text={collectText} style={inkNum(40)} />
	</Container>
	{#if fx.collect.hold}
		<!-- a tier-4 guest: the board is dimmed (winLit) and a pool of light falls on her before she is taken -->
		<Sprite
			key="ypRing"
			anchor={0.5}
			x={S * (fx.collect.hold.reel + 0.5)}
			y={S * (fx.collect.hold.row + 0.5)}
			width={S * 1.35}
			height={S * 1.35}
			rotation={(now - fx.collect.hold.at) / 900}
			alpha={0.75 + 0.25 * Math.sin((now - fx.collect.hold.at) / 60)}
		/>
	{/if}
{/if}

{#if missOn && fx.plaqueMiss}
	<!-- the reply card that got away: her plaque lifting off and fading (the pool of light behind her is
	     PlaqueMissLight in Board.svelte, under the lit cells) -->
	{#each fx.plaqueMiss.cells as c (`${c.reel},${c.row}`)}
		{@const pl = missPlaque(c)}
		<Container x={pl.x} y={pl.y} rotation={pl.rot} alpha={pl.alpha}>
			<Sprite key={plaqueKey(c.multiplier)} anchor={0.5} width={pl.w} height={pl.w * 0.5} />
			<Text anchor={0.5} text={pl.text} style={pl.style} scale={Math.min(1, (pl.w * 0.8) / Math.max(1, ink(pl.text, pl.style).w))} />
		</Container>
	{/each}
{/if}

{#if inFreeGame}
	<Container y={STRIP.y}>
		<PaintedPlate key="ypUiHeader" x={0} y={-STRIP.height / 2} width={BOARD_SIZES.width} height={STRIP.height} border={STRIP.height / 127} visible={!fx.special} />
		{#if !fx.special}
			<Text anchor={{ x: 0, y: 0.5 }} x={STRIP.titleX} scale={strip.titleScale} text={stripTitle} style={label(STRIP.titleSize)} />
			<!-- the dots between the plates (art batch C, feature art): navy and empty (ypDot), sun yellow once a host has
			     lit them (ypDotOn); the next one short of a plate blinks white (ypDotNext, its glow the same dot added);
			     a dot just lit pops, its light the lit dot drawn again additively, growing and fading -->
			{#if featureArt.ready}
				{#each strip.dotX as x, i (i)}
					{@const on = i < hostsLit}
					{@const pop = on ? dotPop(i) : 0}
					{@const d = DOT_D * (1 + 0.3 * pop)}
					{@const next = !on && i === blinkDot}
					<Container {x}>
						{#if pop > 0}
							<Sprite key="ypDotOn" anchor={0.5} width={d + 8 * pop} height={d + 8 * pop} blendMode="add" alpha={0.45 * pop} />
						{/if}
						{#if next}
							<Sprite key="ypDotNext" anchor={0.5} width={d + 6} height={d + 6} blendMode="add" alpha={0.12 + 0.3 * blink} />
						{/if}
						<Sprite key={on ? 'ypDotOn' : next ? 'ypDotNext' : 'ypDot'} anchor={0.5} width={d} height={d} />
						{#if next}
							<!-- the blink: the empty dot fades in and out over the white one -->
							<Sprite key="ypDot" anchor={0.5} width={d} height={d} alpha={0.65 * (1 - blink)} />
						{/if}
					</Container>
				{/each}
			{/if}
			{#each steps as step, i (step.wilds)}
				{@const charging = i === chargeStep}
				<Container x={strip.plateX[i]} scale={charging ? 1 + 0.1 * chargeP + 0.06 * chargePulse : 1}>
					{#if charging}
						<!-- the charge: the painted ring turning behind the plate, the lit plate breathing in over it -->
						<Sprite key="ypRing" anchor={0.5} width={80 + 30 * chargeP} height={80 + 30 * chargeP} rotation={(now - fg.levelBeat!.start) / 300} alpha={0.45 + 0.5 * chargePulse} />
					{/if}
					<PaintedPlate key={fg.level === step.mult ? 'ypUiOptOn' : 'ypUiOpt'} centred width={STRIP.plateW} height={STRIP.plateH} border={0.28} />
					{#if charging}
						<PaintedPlate key="ypUiOptOn" centred width={STRIP.plateW} height={STRIP.plateH} border={0.28} alpha={chargeP * (0.35 + 0.55 * chargePulse)} />
					{/if}
					<Text anchor={0.5} y={1} text={`×${step.mult}`} style={inkNum(22)} />
				</Container>
			{/each}
			<!-- the lights flying in from the hosts as they land -->
			{#each sparkFlights as f (f.k)}
				<Sprite key={featureArt.ready ? 'ypDotSpark' : 'ypSparkle'} anchor={0.5} x={f.x} y={f.y - STRIP.y} rotation={f.u * 6} width={44} height={44} />
				<Sprite key={featureArt.ready ? 'ypDotSpark' : 'ypSparkle'} anchor={0.5} x={f.x} y={f.y - STRIP.y} width={70} height={70} blendMode="add" alpha={0.5} />
			{/each}
		{/if}
	</Container>
	{#if fg.levelBeat && levelStamped}
		<Container x={BOARD_SIZES.width / 2} y={BOARD_SIZES.height / 2} scale={levelBeatScale}>
			<Sprite key="ypBurst" anchor={0.5} width={560} height={560} rotation={levelBeatAge * 0.8} alpha={0.85} />
			<PaintedPlate key="ypUiTicket" centred width={520} height={160} border={0.6} />
			<Text anchor={0.5} y={-32} text={copy('levelUp')} style={TITLE_STYLE} />
			<Text anchor={0.5} y={30} text={`×${fg.levelBeat.multiplier}`} style={inkNum(64)} />
		</Container>
	{/if}
{/if}

{#if fx.balloons}
	<!-- the reels darkened under the pick (exactly the opening: a dim, not a drawn panel) -->
	<Rectangle x={0} y={0} width={BOARD_SIZES.width} height={BOARD_SIZES.height} backgroundColor={GREY.ink} alpha={0.78} />
	<!-- the title goes with the balloons once the last pick is made (the FREE GAME card follows) -->
	<Container x={BOARD_SIZES.width / 2} y={titleY} alpha={1 - driftOff}>
		{#if featureArt.ready}
			{@const fit = ribbonFit(copy('balloonTitle'))}
			<Sprite key="ypRibbonTeal" anchor={0.5} width={RIBBON.w} height={154 * RIBBON.k} />
			<Text anchor={0.5} x={fit.x} y={fit.y} scale={fit.k} text={copy('balloonTitle')} style={RIBBON_STYLE} />
		{:else}
			{@const fit = titleFit(copy('balloonTitle'))}
			<PaintedPlate key="ypUiTicket" centred width={TITLE_W} height={84} border={0.5} />
			<Text anchor={0.5} x={fit.x} y={fit.y} scale={fit.k} text={copy('balloonTitle')} style={TITLE_STYLE} />
		{/if}
	</Container>
	{#if countdown}
		<!-- the seconds left to pick (10 -> 0, a jump each second), on its own plate at the title's end -->
		<!-- 12-14 QA (390 x 844 ru): in portrait the ribbon is nearly screen-wide and a plate at its end fell off the
		     screen's right edge; there it hangs under the ribbon's middle instead (band bottom 29/154 below its centre,
		     the plate's half height 35 and a gap that the 1.22 tick pulse does not close) -->
		<Container
			x={BOARD_SIZES.width / 2 + (portrait ? 0 : featureArt.ready ? RIBBON.w / 2 + 58 : TITLE_W / 2 + 50)}
			y={titleY + (portrait ? (featureArt.ready ? 29 * RIBBON.k : 42) + 35 + 14 : 0)}
			scale={1 + 0.22 * Math.max(0, 1 - countdown.tick / 0.18)}
		>
			<PaintedPlate key="ypUiOptOn" centred width={84} height={70} border={0.3} />
			<Text anchor={0.5} text={`${countdown.n}`} style={inkNum(40)} />
		</Container>
	{/if}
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
				<!-- the balloon drawing (300 px box: its round body about the upper 70 %), the question on its body -->
				<Sprite key={`ypBalloon${(slot % 6) + 1}`} anchor={{ x: 0.5, y: 0.36 }} width={232} height={232} />
				<Text anchor={0.5} y={-6} text="?" style={label(64)} />
			{:else}
				{@const popAge = (now - pick.at) / 1000}
				{#if popAge < 0.35}
					<Sprite key="ypBalloonPop" anchor={0.5} width={220 * (0.7 + popAge)} height={220 * (0.7 + popAge)} alpha={1 - popAge / 0.35} />
				{/if}
				<Container scale={Math.min(1, (now - pick.at) / 200)}>
					<PaintedPlate key="ypUiTicket" centred width={224} height={96} border={0.4} tint={pick.prize === 'end' ? 0xb8b0a0 : 0xffffff} />
					<Text anchor={0.5} text={prizeText(pick.prize)} style={{ fontFamily: GAME_FONT, fontWeight: '800', fontSize: 26, fill: GREY.ink, wordWrap: true, wordWrapWidth: 180, align: 'center' }} />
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
				<PaintedPlate key="ypUiTicket" centred width={S * 3.2} height={S * 0.5} border={0.5} />
				<!-- ink on paper, no ink stroke: a heavy stroke on bold type closes the counters -->
				<Text anchor={0.5} text={prizeText(prize.prize)} style={{ fontFamily: GAME_FONT, fontWeight: '800', fontSize: 30, fill: GREY.ink }} />
			</Container>
		{/if}
	{/each}
{/if}
