<script lang="ts">
	import { stateUrlDerived } from 'state-shared';
	import PaintedPlate from './PaintedPlate.svelte';
	/**
	 * The big-win screen (BIG / SUPER / MEGA / EPIC), as the reference stages it: it opens on a
	 * screen-wide flash, the tier's plate punches in at the middle of the screen (not the board's width),
	 * and the figure counts up from zero, easing out through each tier (presentationTiers: the same
	 * schedule the handler and the sound use). Passing a threshold flashes again and swaps in the next
	 * plate. It holds on the final figure, then the plate punches small and drops off the screen inside
	 * TIMING.bigWin.end. A BONUS that ends on a big win leads in with the end flash (fx.flash): its white
	 * hands straight over to this one.
	 *
	 * Polish 2026-12-04 (game/bigWinFx.ts): the painted ray burst turns behind the plate (a second,
	 * larger one the other way from MEGA), a fountain of painted nuggets and coins thickens tier by tier
	 * behind the plate (never over a figure), glints twinkle round its rim, the scene shakes as each
	 * tier arrives (Game.svelte shakes the stage with the same numbers), and the board's scrim deepens
	 * per tier so the board does not read through. The title is woodcut print type: a flat fill, a thick
	 * ink edge and a hard ink offset (no gradient).
	 *
	 * A tap anywhere, Space or Enter during the count skips it (stateFx pressBigWinSkip): the count jumps
	 * to the final figure on the last tier's plate, which arrives again (punch, flash, shake), and the
	 * hold and the end run from there. A held key (OS repeat, Space-hold play) never skips.
	 */
	import { Container, Sprite, Text, Rectangle } from 'pixi-svelte';
	import { MainContainer } from 'components-layout';
	import { stateBet, stateConfig, stateModal } from 'state-shared';
	import { bookEventAmountToCountUpString } from 'utils-shared/amount';
	import { getContext } from '../game/context';
	import { fx, bigWinSkip, pressBigWinSkip } from '../game/stateFx.svelte';
	import { clock, keyed } from '../game/clock.svelte';
	import { presentationTiers, bigWinTime } from '../game/winLevelMap';
	import { tierFx, tierNow, bigWinShake, bigWinScrim, fountain, glints, exitStep, exitPos, exitRead, EXIT_GONE, EXIT_PLATE, EXIT_RAYS } from '../game/bigWinFx';
	import { beatAt, beatPos, onBeat, burstKey, drawnTable, drawnCycle } from '../game/drawnTime';
	import { GREY } from '../game/constants';
	import { NUMBER_FONT, TITLE_FONT, spacingFor } from '../game/fonts';
	import { gameText } from '../game/i18nText';
	import BoardScrim from './BoardScrim.svelte';
	import { ink, fitInk } from '../game/inkCentre';

	const context = getContext();
	const win = $derived(fx.bigWin);
	const now = $derived(clock.now);
	const t = $derived(win ? bigWinTime(win, now) : 0);
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const main = $derived(context.stateLayoutDerived.mainLayout());

	const PLATE_W = 1000;
	const PLATE_H = 360;
	const fit = $derived(Math.min(1.2, (main.width * 0.8) / PLATE_W, (main.height * 0.62) / (PLATE_H + 80)));

	/** which tier is counting, how far, and the figure shown */
	const presentation = $derived.by(() => {
		if (!win) return null;
		const tiers = presentationTiers(win.level);
		let at = 0;
		for (let i = 0; i < tiers.length; i++) {
			const tier = tiers[i];
			const age = t - at;
			const from = i === 0 ? 0 : tier.from * 100;
			const to = i === tiers.length - 1 ? win.amount : Math.min(win.amount, tiers[i + 1].from * 100);
			if (age < tier.run) {
				const p = Math.min(1, Math.max(0, age / tier.run));
				return { tier, index: i, value: from + (to - from) * (1 - (1 - p) ** 2) };
			}
			at += tier.run;
		}
		// the final figure: the maths' own amount, never the running count
		return { tier: tiers[tiers.length - 1], index: tiers.length - 1, value: win.amount };
	});
	/** how long the plate on show has been there (a skip brings the last plate in again) */
	const age = $derived(win ? tierNow(win, now).age : 0);
	const level = $derived(presentation?.tier.level ?? 2);
	/** in portrait the miner stands right above the board: MEGA's and EPIC's big double burst keeps a little
	 *  smaller there (BIG / SUPER keep theirs, they barely clear the plate as it is) */
	const portrait = $derived(context.stateLayoutDerived.layoutType() === 'portrait');
	const look = $derived.by(() => {
		const f = tierFx(level);
		return portrait && f.rays2 > 0 ? { ...f, rays: f.rays * 0.88, rays2: f.rays2 * 0.85 } : f;
	});
	/**
	 * 12-14, hand-drawn pass: each tier arrives as drawings counted from its own age. Two white frames (the
	 * impact), then the plate is already most of the way in and overshoots on twos; the rays behind it turn a
	 * small step every third frame, the wheel steps round on twos, and nothing fades: things arrive and leave on a cut.
	 */
	const twos = $derived(onBeat(age, 2));
	/** the plate punching in at each tier's start (on twos) */
	const punch = $derived(keyed([[0, 0.35], [0.16, 1.14], [0.3, 0.96], [0.42, 1.02], [0.52, 1]], twos));
	/** the white at each tier's start: two frames of paper, then a cut. 12-21: the first tier after a BONUS used to
	 *  hold it one frame longer, carrying on from the BONUS end white; that white is now the drawn burst (below),
	 *  so every tier gets the same two frames */
	const flash = $derived.by(() => {
		if (!presentation || !win) return 0;
		return beatAt(age, 1) < 2 ? 1 : 0;
	});
	/** the exit, drawing by drawing (bigWinFx EXIT_PLATE): a wind-up, the plate punches small and the rays are
	 *  pulled in behind it, then it drops out of the bottom of the picture turning a little */
	const exitAt = $derived(exitStep(win, now));
	const gone = $derived(exitAt >= EXIT_GONE);
	// 12-16: size and drop glide between the exit drawings' values every frame (exitPos); the cuts stay on exitAt
	const exitP = $derived(exitPos(win, now));
	const exitPlate = $derived(
		exitAt < 0 ? { scale: 1, drop: 0 } : { scale: exitRead(EXIT_PLATE, exitP, 'scale'), drop: exitRead(EXIT_PLATE, exitP, 'drop') },
	);
	const exitRays = $derived(exitAt < 0 ? 1 : drawnTable(EXIT_RAYS, (exitP * 2) / 24, 2, 0));
	/** how far down (plate units) takes the whole plate, turned, past the bottom edge of the canvas */
	const dropFull = $derived((canvas.height / 2 + 0.03 * main.height * main.scale) / (main.scale * fit) + 320 * 0.6);
	const shake = $derived(bigWinShake(win, now, canvas));
	const scrim = $derived(bigWinScrim(win, now));
	/** 12-14 (Stone: draw the boil): the burst is four drawings of the same burst traced again, one every third
	 *  frame, so its lines live; it still turns its small step with each drawing.
	 *  The rays turn as drawings, not as a motor: a small step every third frame (the same average speed as
	 *  before), the outer ring the other way; a pose swapped whole every drawing would flash red and gold
	 *  across a third of the screen, so the step stays well inside one ray's width. Counted on the screen's
	 *  own clock so a new tier does not snap them back. The wheel steps round on twos. */
	// 12-16: the drawing of the burst still changes every third frame (rayStep); its turn and the ring's run every frame
	const rayStep = $derived(beatAt(t, 3));
	const rayTurn = $derived((beatPos(t, 3) * look.spin * 3) / 24);
	const ringTurn = $derived((-beatPos(t, 3) * look.spin * 0.6 * 3) / 24);
	const ringSize = $derived(drawnCycle([0.97, 1], t, 6));
	const wheelTurn = $derived(twos * 1.6 + Math.max(0, 0.6 - twos) * 6);
	const nuggets = $derived(fountain(win, now));
	const sparkles = $derived(win ? glints(level, t) : []);

	const title = $derived(
		presentation
			? gameText(presentation.tier.level === 2 ? 'bigWin' : presentation.tier.level === 3 ? 'superWin' : presentation.tier.level === 4 ? 'megaWin' : 'epicWin')
			: '',
	);
	/**
	 * Where the words go on each tier's plate (plate px, 1000 x 360, from the centre), measured on the art
	 * (2026-12-02, Stone: 「全面檢查各種框」): BIG and SUPER are a cream board, so the title and the figure stack
	 * inside it; MEGA and EPIC are a gold band / sunburst with a red ribbon below, so the figure takes the gold
	 * and the title the ribbon. Before, every tier used title -62 / figure +52: the figure ran into BIG's lower
	 * rope and onto MEGA's ribbon. Every box is centred on its INK (anchor 0.5 centres the font's line box).
	 */
	type Box = { y: number; w: number; h: number };
	const TIER_LAYOUT: Record<number, { title: Box; amount: Box; titleOnRibbon: boolean; amountPlate?: boolean }> = {
		2: { title: { y: -50, w: 660, h: 64 }, amount: { y: 36, w: 660, h: 80 }, titleOnRibbon: false },
		3: { title: { y: -42, w: 540, h: 64 }, amount: { y: 46, w: 540, h: 84 }, titleOnRibbon: false },
		4: { title: { y: 96, w: 520, h: 46 }, amount: { y: -3, w: 600, h: 84 }, titleOnRibbon: true },
		// EPIC's middle is a sunburst (art): the figure sits on its own paper plate (numbers never on art)
		5: { title: { y: 112, w: 520, h: 46 }, amount: { y: -44, w: 440, h: 88 }, titleOnRibbon: true, amountPlate: true },
	};
	const lay = $derived(TIER_LAYOUT[level] ?? TIER_LAYOUT[2]);
	/** woodcut print type: flat gold-ochre on the cream boards, cream on the red ribbons; a thick ink edge
	 *  and a hard ink offset (the press's second impression), no gradient */
	const DROP = { distance: 7, angle: Math.PI * 0.32 };
	const titleStyle = $derived({
		fontFamily: TITLE_FONT,
		fontWeight: '800' as const,
		fontSize: 92,
		fill: lay.titleOnRibbon ? GREY.paper : GREY.light,
		stroke: { color: GREY.ink, width: 11, join: 'round' as const },
		letterSpacing: spacingFor(stateUrlDerived.lang(), 4),
		dropShadow: { color: GREY.ink, alpha: 1, blur: 0, distance: DROP.distance, angle: DROP.angle },
	});
	const amountStyle = { fontFamily: NUMBER_FONT, fontSize: 118, fill: GREY.ink, stroke: { color: GREY.paper, width: 7, join: 'round' as const } };
	const titleInk = $derived.by(() => {
		const i = ink(title || ' ', titleStyle);
		const k = fitInk({ ...i, w: i.w + DROP.distance, h: i.h + DROP.distance }, lay.title.w, lay.title.h);
		// the glyphs and their offset print together are centred on the box
		return {
			x: (i.x - (DROP.distance * Math.cos(DROP.angle)) / 2) * k,
			y: lay.title.y + (i.y - (DROP.distance * Math.sin(DROP.angle)) / 2) * k,
			k,
		};
	});
	/** sized and centred on the FINAL figure, so the count-up does not breathe as digits are added */
	const amountInk = $derived.by(() => {
		const final = win ? bookEventAmountToCountUpString(win.amount, win.amount) : '0';
		const i = ink(final, amountStyle);
		const k = fitInk(i, lay.amount.w, lay.amount.h);
		return { x: i.x * k, y: i.y * k, k, w: i.w * k, h: i.h * k };
	});

	// ── the skip: a fresh press only (a held key repeats keyDown; Space-hold play never skips) ──
	const held = new Set<string>();
	context.eventEmitter.subscribeOnMount({
		hotKey: ({ key, action }) => {
			if (key !== 'Space' && key !== 'Enter') return;
			if (action === 'keyUp') {
				held.delete(key);
				return;
			}
			if (held.has(key)) return;
			held.add(key);
			// a jurisdiction that turns the spacebar off turns it off here too (a tap still skips)
			if (key === 'Space' && stateConfig.jurisdiction.disabledSpacebar) return;
			if (fx.bigWin && bigWinSkip.live && !stateBet.isSpaceHold && stateModal.modal === null) pressBigWinSkip();
		},
	});
</script>

{#if win && presentation}
	<!-- the whole screen is the skip button while the count runs (and swallows taps until the screen goes) -->
	<Rectangle
		width={canvas.width}
		height={canvas.height}
		backgroundColor={GREY.ink}
		alpha={0.001}
		eventMode="static"
		cursor={bigWinSkip.live ? 'pointer' : 'default'}
		onpointerup={() => pressBigWinSkip()}
	/>
	<!-- shaken with the stage (Game.svelte), over-scaled just enough to keep the edges covered -->
	<Container pivot={{ x: canvas.width / 2, y: canvas.height / 2 }} x={canvas.width / 2 + shake.x} y={canvas.height / 2 + shake.y} scale={1 + shake.k}>
		<BoardScrim alpha={scrim} />
		<MainContainer>
			<Container x={main.width / 2} y={main.height * 0.47} scale={fit}>
				<!-- the painted ray burst (and from MEGA a larger one turning the other way) and the wheel -->
				<Container scale={exitRays || 1} visible={exitRays > 0}>
					<Sprite key="ttBgHalo" anchor={0.5} width={(look.rays2 || 1) * ringSize} height={(look.rays2 || 1) * ringSize} rotation={ringTurn} tint={look.rays2Tint} visible={look.rays2 > 0} />
					<Sprite key={burstKey(rayStep)} anchor={0.5} width={look.rays * (0.92 + 0.08 * punch)} height={look.rays * (0.92 + 0.08 * punch)} rotation={rayTurn} tint={look.rayTint} />
					<Sprite key="ttObjWheel" anchor={0.5} y={-40} width={look.rays * 0.8} height={look.rays * 0.8} rotation={wheelTurn} />
				</Container>
				<!-- the fountain: thrown up from behind the plate, falling past it (never over a figure) -->
				<Container y={110} visible={!gone}>
					{#each nuggets as n (n.id)}
						<Sprite key={n.key} anchor={0.5} x={n.x} y={n.y} rotation={n.rot} scale={n.s} />
					{/each}
				</Container>
				<Container y={exitPlate.drop * dropFull} scale={exitPlate.scale} rotation={0.14 * exitPlate.drop} visible={exitAt < EXIT_PLATE.length}>
					<Container scale={punch}>
						<Sprite key={presentation.tier.art} anchor={0.5} width={PLATE_W} height={PLATE_H} />
						<Text anchor={0.5} x={titleInk.x} y={titleInk.y} scale={titleInk.k} text={title} style={titleStyle} />
					</Container>
					<!-- the figure pops around its own ink centre, riding the plate's punch (never larger than its plate) -->
					<Container y={lay.amount.y * punch} scale={keyed([[0, 1.25], [0.2, 1]], twos) * Math.min(1, punch)}>
						<!-- always mounted (a conditional child would be appended over the figure); empty off EPIC -->
						<!-- EPIC's figure on the painted cream ticket (12-03: was a code-drawn paper rect with an ink stroke) -->
						<PaintedPlate key="ttUiTicket" centred width={amountInk.w + 96} height={amountInk.h + 56} border={0.5} visible={!!lay.amountPlate} />
						<Text
							anchor={0.5}
							x={amountInk.x}
							y={amountInk.y}
							scale={amountInk.k}
							text={bookEventAmountToCountUpString(Math.round(presentation.value), win.amount)}
							style={amountStyle}
						/>
					</Container>
				</Container>
				<!-- glints twinkling round the plate's rim -->
				<Container visible={exitAt < 2}>
					{#each sparkles as g (g.i)}
						<Sprite key={g.key} anchor={0.5} x={g.x} y={g.y} rotation={g.rot} scale={(g.key === 'ttBgGlint1' ? 0.55 : 0.72) * (g.s || 1)} visible={g.s > 0} />
					{/each}
				</Container>
			</Container>
		</MainContainer>
	</Container>
	{#if flash > 0}
		<Rectangle width={canvas.width} height={canvas.height} backgroundColor={GREY.paper} alpha={flash} />
	{/if}
{/if}

<!-- the BONUS end flash on its own (no big win after it, or before the big win starts).
     12-21 (front v38, Stone 「可以修」): it was a flat paper fill faded up over 0.25 s and then held, so the screen
     stood blank paper for ~0.36 s before the big win cut in (filmed: 70.82-71.18 s of book 1 at 1024x768, v37 the
     same). The reference (彩虹寶庫 clip 06, 4.83-5.37 s) never holds a flat white: a light blooms from the middle
     and the plate comes out of it. Now the light is drawn: the painted burst (the four traced ttBurst drawings,
     boiling on twos) blooms out of the spot where the plate will stand, to the plate's own ray size (it becomes
     the rays behind the plate), and the woodcut halo (ttBgHalo) is thrown outward round it, turning the other way.
     Both are held to the scale the big win already draws them at (a first try blew the 385 px burst up to fill
     the screen, 5x and more: its ink went soft). The big win's own impact frames (`flash` above) cut in on top.
     Same TIMING.bonus.endFlash / endFlashOut; with no big win the burst is pulled back in on twos and the halo is
     cut, as the FxLayer bursts leave (an alpha fade left the rays ghosting over the board). -->
{#if fx.flash && !win}
	{@const ft = Math.max(0, now - fx.flash.start) / 1000}
	{@const out = fx.flash.fadeOut ? Math.max(0, now - fx.flash.end) / 1000 : -1}
	{@const burst = 600 * drawnTable([0.14, 0.42, 0.78, 0.98, 1.04, 1.08], ft, 2) * (out < 0 ? 1 : drawnTable([1, 0.72, 0.44, 0.2], out, 2, 0))}
	{@const halo = 1146 * drawnTable([0, 0.34, 0.62, 0.86, 1.06, 1.22, 1.34], ft, 2)}
	<MainContainer>
		<Container x={main.width / 2} y={main.height * 0.47} scale={fit}>
			<Sprite key="ttBgHalo" anchor={0.5} width={halo} height={halo} rotation={-0.03 * beatPos(ft, 2)} visible={halo > 0 && (out < 0 || beatAt(out, 2) < 1)} />
			<Sprite key={burstKey(beatAt(ft, 2))} anchor={0.5} width={burst} height={burst} rotation={0.05 * beatPos(ft, 2)} tint={0xf3e4c6} visible={burst > 0} />
		</Container>
	</MainContainer>
{/if}
