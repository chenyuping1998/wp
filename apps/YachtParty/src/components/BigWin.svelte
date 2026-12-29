<script lang="ts">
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
	 * larger one the other way from MEGA), a fountain of painted coins, roses, stars, coupes and ribbons thickens tier by tier
	 * behind the plate (never over a figure), glints twinkle round its rim, the scene shakes as each
	 * tier arrives (Game.svelte shakes the stage with the same numbers), and the board's scrim deepens
	 * per tier so the board does not read through. The title is flat poster type: a flat fill, a thick
	 * ink edge and a hard ink offset (no gradient).
	 *
	 * A tap anywhere, Space or Enter during the count skips it (stateFx pressBigWinSkip): the count jumps
	 * to the final figure on the last tier's plate, which arrives again (punch, flash, shake), and the
	 * hold and the end run from there. A held key (OS repeat, Space-hold play) never skips.
	 */
	import { Container, Sprite, Text, Rectangle } from 'pixi-svelte';
	import { MainContainer } from 'components-layout';
	import { stateBet, stateConfig, stateModal, stateUrlDerived } from 'state-shared';
	import { bookEventAmountToCountUpString } from 'utils-shared/amount';
	import { getContext } from '../game/context';
	import { fx, bigWinSkip, pressBigWinSkip } from '../game/stateFx.svelte';
	import { clock, keyed, progress } from '../game/clock.svelte';
	import { presentationTiers, bigWinTime } from '../game/winLevelMap';
	import { tierFx, tierNow, bigWinShake, bigWinScrim, fountain, glints, exitProgress } from '../game/bigWinFx';
	import { GREY } from '../game/constants';
	import { NUMBER_FONT, GAME_FONT, spacingFor } from '../game/fonts';
	import { gameText } from '../game/i18nText';
	import BoardScrim from './BoardScrim.svelte';
	import { ink, fitInk } from '../game/inkCentre';
	import { featureArt } from '../game/featureArt.svelte';

	const context = getContext();
	const win = $derived(fx.bigWin);
	const now = $derived(clock.now);
	const t = $derived(win ? bigWinTime(win, now) : 0);
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	/** the painted firework wall (ypWipeInto, 1536 x 1024, opaque) covering the screen, never less than 1.36 x */
	const wallCover = $derived(Math.max(canvas.width / 1536, canvas.height / 1024));
	const main = $derived(context.stateLayoutDerived.mainLayout());

	const PLATE_W = 1000;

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
	/** in portrait the host stands right above the board: MEGA's and EPIC's big double burst keeps a little
	 *  smaller there (BIG / SUPER keep theirs, they barely clear the plate as it is) */
	const portrait = $derived(context.stateLayoutDerived.layoutType() === 'portrait');
	/** landscape: a little above the middle of the stage; portrait: on the board itself (12-06: at 0.44 of the tall
	 *  stage the plate sat over the host's legs, who stands right on the board there) */
	const plateY = $derived(portrait ? context.stateGameDerived.boardLayout().y : main.height * 0.44);
	const look = $derived.by(() => {
		const f = tierFx(level);
		return portrait && f.rays2 > 0 ? { ...f, rays: f.rays * 0.88, rays2: f.rays2 * 0.85 } : f;
	});
	/** the plate punching in at each tier's start */
	const punch = $derived(keyed([[0, 0.35], [0.16, 1.14], [0.3, 0.96], [0.42, 1.02], [0.52, 1]], age));
	/** the white at each tier's start (the first one carries on from the BONUS end flash) */
	const flash = $derived.by(() => {
		if (!presentation || !win) return 0;
		if (presentation.index === 0 && win.fromFlash && win.skippedAt === undefined) return keyed([[0, 0.95], [0.35, 0]], age);
		return keyed([[0, 0], [0.06, 0.85], [0.36, 0]], age);
	});
	const leaving = $derived(exitProgress(win, now));
	/** the exit: a wind-up, the plate punches small, then drops off the bottom turning a little */
	const drop = $derived(Math.max(0, (leaving - 0.38) / 0.62) ** 2);
	const exitScale = $derived(keyed([[0, 1], [0.16, 1.08], [0.38, 0.62], [1, 0.5]], leaving));
	const exitAlpha = $derived(leaving < 0.82 ? 1 : 1 - (leaving - 0.82) / 0.18);
	const shake = $derived(bigWinShake(win, now, canvas));
	const scrim = $derived(bigWinScrim(win, now) * (1 - leaving));
	const pieces = $derived(fountain(win, now));
	const sparkles = $derived(win ? glints(level, t) : []);

	const title = $derived(
		presentation
			? gameText(presentation.tier.level === 2 ? 'bigWin' : presentation.tier.level === 3 ? 'superWin' : presentation.tier.level === 4 ? 'megaWin' : 'epicWin')
			: '',
	);
	/**
	 * Where the words go on each tier's plate (plate px from the centre, the plate 1000 wide and `h` tall), measured
	 * on the art: 12-13 (review: Low quality assets) a new family of plates growing by tier (art
	 * 2026-12-13-cards-transitions: BIG pennants and a sunburst, SUPER bunting and life rings, MEGA the ship's wheel
	 * and champagne, EPIC the crown and a marquee of lights), each with one empty cream field. The title takes the
	 * field (inset from its rope) and the figure stands on the cream ticket hung under the plate (numbers never on
	 * art). Every box is centred on its INK (anchor 0.5 centres the font's line box). `fill`: the title's colour on
	 * the cream, a flat poster colour per tier.
	 */
	type Box = { y: number; w: number; h: number };
	const TIER_LAYOUT: Record<number, { h: number; title: Box; amount: Box; fill: number; titleOnRibbon: boolean; amountPlate?: boolean; darkBoard?: boolean }> = {
		2: { h: 345, title: { y: 27, w: 610, h: 92 }, amount: { y: 216, w: 560, h: 76 }, fill: 0xd2483c, titleOnRibbon: false, amountPlate: true },
		3: { h: 340, title: { y: 32, w: 560, h: 76 }, amount: { y: 214, w: 560, h: 76 }, fill: 0x1f8a8c, titleOnRibbon: false, amountPlate: true },
		4: { h: 365, title: { y: 17, w: 500, h: 66 }, amount: { y: 226, w: 560, h: 76 }, fill: 0xd2483c, titleOnRibbon: false, amountPlate: true },
		5: { h: 345, title: { y: 25, w: 530, h: 66 }, amount: { y: 216, w: 560, h: 76 }, fill: 0xf4c04a, titleOnRibbon: false, amountPlate: true },
	};
	const lay = $derived(TIER_LAYOUT[level] ?? TIER_LAYOUT[2]);
	/** the plate's own height (each tier's drawing keeps its proportions, 2000 x 679..730 px) */
	const PLATE_H = $derived(lay.h);
	/** the plate with the figure's ticket hanging under it */
	const fit = $derived(Math.min(1.2, (main.width * 0.8) / PLATE_W, (main.height * 0.62) / (PLATE_H + 150)));
	/** flat poster type (Riviera, SPEC §3 S2): a flat fill, a thick ink edge and a hard ink offset (a screen
	 *  print's second colour), no gradient */
	const DROP = { distance: 7, angle: Math.PI * 0.32 };
	const titleStyle = $derived({
		fontFamily: GAME_FONT,
		fontWeight: '800' as const,
		fontSize: 92,
		fill: lay.fill,
		stroke: { color: GREY.ink, width: 11, join: 'round' as const },
		letterSpacing: spacingFor(stateUrlDerived.lang(), 4),
		dropShadow: { color: GREY.ink, alpha: 1, blur: 0, distance: DROP.distance, angle: DROP.angle },
	});
	/** ink figures with a paper edge; cream ones with an ink edge on SUPER's teal board */
	const amountStyle = $derived({ fontFamily: NUMBER_FONT, fontSize: 118, fill: lay.darkBoard ? GREY.paper : GREY.ink, stroke: { color: lay.darkBoard ? GREY.ink : GREY.paper, width: lay.darkBoard ? 10 : 7, join: 'round' as const } });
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
			<Container x={main.width / 2} y={plateY} scale={fit}>
				<!-- the painted ray burst (and from MEGA a larger one turning the other way) and the wheel -->
				<Container scale={1 - 0.5 * leaving} alpha={Math.max(0, 1 - leaving * 1.6)}>
					<Sprite key="ypRing" anchor={0.5} width={(look.rays2 || 1) * (0.97 + 0.03 * Math.sin(t * 5))} height={(look.rays2 || 1) * (0.97 + 0.03 * Math.sin(t * 5))} rotation={-t * look.spin * 0.6} tint={look.rays2Tint} alpha={0.95} visible={look.rays2 > 0} />
					<Sprite key="ypBurst" anchor={0.5} width={look.rays * (0.92 + 0.08 * punch)} height={look.rays * (0.92 + 0.08 * punch)} rotation={t * look.spin} tint={look.rayTint} />
					<Sprite key="ypWheel" anchor={0.5} y={-40} width={look.rays * 0.8} height={look.rays * 0.8} alpha={0.9} rotation={t * 1.6 + Math.max(0, 0.6 - age) * 6} />
				</Container>
				<!-- the fountain: thrown up from behind the plate, falling past it (never over a figure) -->
				<Container y={110} alpha={1 - leaving}>
					{#each pieces as n (n.id)}
						<Sprite key={n.key} anchor={0.5} x={n.x} y={n.y} rotation={n.rot} scale={{ x: n.sx, y: n.sy }} />
					{/each}
				</Container>
				<Container y={drop * ((main.height * 0.8) / fit)} scale={exitScale} rotation={0.14 * drop} alpha={exitAlpha}>
					<Container scale={punch}>
						<Sprite key={presentation.tier.art} anchor={0.5} width={PLATE_W} height={PLATE_H} />
						<Text anchor={0.5} x={titleInk.x} y={titleInk.y} scale={titleInk.k} text={title} style={titleStyle} />
					</Container>
					<!-- the figure pops around its own ink centre, riding the plate's punch (never larger than its plate) -->
					<Container y={lay.amount.y * punch} scale={keyed([[0, 1.25], [0.2, 1]], age) * Math.min(1, punch)}>
						<!-- always mounted (a conditional child would be appended over the figure); empty off EPIC -->
						<!-- MEGA's and EPIC's figure on the painted cream ticket under the plate -->
						<PaintedPlate key="ypUiTicket" centred width={amountInk.w + 96} height={amountInk.h + 56} border={0.5} visible={!!lay.amountPlate} />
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
				<Container alpha={Math.max(0, 1 - leaving * 2)}>
					{#each sparkles as g (g.i)}
						<Sprite key={g.key} anchor={0.5} x={g.x} y={g.y} rotation={g.rot} scale={0.6 * g.s} alpha={g.s} />
					{/each}
				</Container>
			</Container>
		</MainContainer>
	</Container>
	{#if flash > 0}
		{#if featureArt.ready && presentation.index === 0 && win.fromFlash && win.skippedAt === undefined}
			<!-- out of the BONUS end's firework wall (below), blowing outward as the first plate punches in -->
			<Sprite key="ypWipeInto" anchor={0.5} x={canvas.width / 2} y={canvas.height / 2} width={1536 * wallCover * (1.36 + 0.4 * (1 - flash))} height={1024 * wallCover * (1.36 + 0.4 * (1 - flash))} alpha={flash} />
		{:else}
			<!-- paint-ok: the camera flash at each tier's start (0.3 s) -->
			<Rectangle width={canvas.width} height={canvas.height} backgroundColor={GREY.paper} alpha={flash} />
		{/if}
	{/if}
{/if}

<!-- the BONUS end on its own (no big win after it, or before the big win starts): 12-13 the screen fills with the
     painted firework wall of the BONUS entry (Transition.svelte), not a flat paper white.
     12-22 (front v20, Stone picked A): the wall used to stand dead still for ~0.27 s once it was up (filmed 44.26-44.52 s
     of book 32177 at 1024x768) and dissolve almost in place. It now moves the way the transition's wall does: rolls in
     shrinking and rising, drifts sideways with a slow push while it covers the board, and blows outward and up as it
     clears. Same TIMING.bonus.endFlash / endFlashOut; never under 1.36 x the cover, so its edges stay off screen. -->
{#if fx.flash && !win}
	{@const up = keyed([[0, 0], [0.55, 1], [1, 1]], progress(now, fx.flash.start, fx.flash.end))}
	{@const out = fx.flash.fadeOut ? progress(now, fx.flash.end, fx.flash.end + 350) : 0}
	{@const a = up * (1 - out)}
	{#if featureArt.ready}
		{@const ft = Math.max(0, now - fx.flash.start) / 1000}
		{@const grow = wallCover * (1.36 + 0.18 * (1 - up) + 0.22 * Math.max(0, ft - 0.275) + 0.32 * out)}
		<Sprite
			key="ypWipeInto"
			anchor={0.5}
			x={canvas.width / 2 + Math.sin(ft * 1.3) * canvas.width * 0.02}
			y={canvas.height / 2 + (1 - up) * canvas.height * 0.05 - out * canvas.height * 0.06}
			width={1536 * grow}
			height={1024 * grow}
			alpha={Math.min(1, a * 1.15)}
		/>
	{:else}
		<!-- paint-ok: a slow link before the feature's parts are in -->
		<Rectangle width={canvas.width} height={canvas.height} backgroundColor={GREY.paper} alpha={a} />
	{/if}
{/if}
