<script lang="ts" module>
	type Cell = { reel: number; row: number };
	export type EmitterEventBanditCollect =
		| {
				type: 'banditCollect';
				collectors: Cell[];
				/** value in book units (100 = 1x bet) */
				sacks: (Cell & { value: number })[];
				perCollector: number;
				mult: number;
				amount: number;
		  }
		| { type: 'banditCollectClear' };
</script>

<script lang="ts">
	// Each prize travels to its collector before the amount is stamped.
	//
	// The band plays it (2026-12-26): the whole collection is planned on the running
	// music before it starts, and everything below reads performance.now() against
	// that plan.
	//   1. PICK   every record hops, so the player sees what is about to be taken
	//   2. CATCH  a copy of each record flies into the Bandleader on the next
	//             swung eighth, a chord tone higher each time, drawing a strip of
	//             sheet music behind it (CollectFx). He plays his own act, one jolt
	//             per record (SymbolFrameAct catch), and the bandleader beside the
	//             board conducts it (Mascot mascotConduct)
	//   3. BUTTON on the next beat the band closes the phrase: ink, a blare and the
	//             tags jump (with an "xN" stamp when the collection is multiplied)
	// The tags stay up through the spin's win (the setWin that follows carries
	// the total), then fade as that win is put away. They used to stay until the
	// next spin's reveal — through the whole idle, sitting on the Chefs' faces
	// long after the money had moved to the WIN box.
	import { onDestroy } from 'svelte';
	import { Container, Graphics, Sprite, Text } from 'pixi-svelte';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';

	import { getContext } from '../game/context';
	import { SYMBOL_SIZE, isBigPrize } from '../game/constants';
	import { getSymbolInfo, getSymbolX } from '../game/utils';
	import { beatMs, msToHeardBeat, musicSwing } from '../game/musicClock';
	import BoardContainer from './BoardContainer.svelte';
	import SackBadge from './SackBadge.svelte';
	import SymbolFrameAct from './SymbolFrameAct.svelte';
	import CollectFx, { flightPoint, type CollectFxPlan } from './CollectFx.svelte';
	import { stateBet } from 'state-shared';
	import PropMesh from './PropMesh.svelte';
	import { P_PICK, pPickLift } from '../game/meshWin';
	import { CANVAS } from '../game/meshWin/meshRig';
	import { NUMBER_FONT } from '../game/fonts';

	const context = getContext();

	const PAPER = 0xf3e9d2;
	const RED = 0xd9342b;
	const INK = 0x161412;

	const PICK_MS = 420;
	const FLY_MS = 470;
	const STAMP_MS = 520;
	const HOLD_MS = 450;

	// visible padded row r sits at (r - 0.5) * SYMBOL_SIZE
	const cellY = (row: number) => row * SYMBOL_SIZE - SYMBOL_SIZE / 2;
	const cellX = (reel: number) => getSymbolX(reel);

	type Tag = { x: number; y: number; shown: number; stamped: boolean; pop: number };
	type Flyer = { from: { x: number; y: number }; to: { x: number; y: number }; leave: number; catchAt: number };

	let sacks = $state<{ x: number; y: number; value: number; side: number }[]>([]);
	let tags = $state<Tag[]>([]);
	let flyers = $state<Flyer[]>([]);
	// the Bandleaders on the board while they catch: performance.now() of each record that reaches them
	let hats = $state<{ x: number; y: number; catches: number[] }[]>([]);
	let fx = $state<CollectFxPlan | null>(null);
	const hatInfo = getSymbolInfo({ rawSymbol: { name: 'W' }, state: 'static' });
	let mult = $state(1);
	let clock = $state(0);
	let pickStart = $state(-1);
	let stampStart = $state(-1);
	// 1 while the tags are up; eased to 0 once the spin's win is put away
	let tagAlpha = $state(1);
	let collected = false;
	const TAG_FADE_MS = 320;

	let raf = 0;
	let running = false;
	const loop = (now: number) => {
		clock = now;
		raf = requestAnimationFrame(loop);
	};
	const startClock = () => {
		if (running) return;
		running = true;
		clock = performance.now();
		raf = requestAnimationFrame(loop);
	};
	const stopClock = () => {
		running = false;
		cancelAnimationFrame(raf);
	};
	onDestroy(stopClock);

	// Wait on the frame clock, so a hidden tab holds the collection.
	const waitUntil = (at: number) =>
		new Promise<void>((resolve) => {
			const check = () => (performance.now() >= at ? resolve() : requestAnimationFrame(check));
			requestAnimationFrame(check);
		});

	/**
	 * When each record of one Bandleader is caught, in beats from the first: swung eighths while there are few enough
	 * to hear one by one, sixteenths and then a roll when there are many. Super turbo plays the next finer one. The
	 * collection is this game's centrepiece, so plain turbo leaves it alone.
	 */
	const phrase = (n: number) => {
		const s = musicSwing();
		const pace = (n <= 4 ? 0 : n <= 8 ? 1 : 2) + (stateBet.isTurbo && stateBet.turboLevel === 2 ? 1 : 0);
		return Array.from({ length: n }, (_, i) => (pace === 0 ? Math.floor(i / 2) + (i % 2 ? s : 0) : i / [0, 4, 6, 8][pace]));
	};

	const easeOutCubic = (t: number) => 1 - (1 - t) ** 3;

	// ms into prize i's pick act, or -1 outside it (the prizes go 40ms apart)
	const pickAge = (i: number) => {
		if (pickStart < 0) return -1;
		const t = clock - pickStart - i * 40;
		return t > 0 && t < PICK_MS ? t : -1;
	};
	const CUP_SIZE = SYMBOL_SIZE * 0.88;

	// THE RECORDS PLAY while they are collected (user, 2026-10-18): once a
	// record's hop is over it starts turning like a record on a turntable —
	// spun up over SPIN_UP_MS to SPIN_RPS — and keeps playing until the
	// collection is put away; the copies in flight turn faster (FLY_RPS).
	// SackBadge draws the turning (groove glints, label print).
	const SPIN_RPS = 1.25;
	const FLY_RPS = 2.4;
	const SPIN_UP_MS = 380;
	// set when the last hold begins: the records wind down (fade) through it
	let spinEndAt = $state(-1);
	const playing = (i: number) => {
		if (pickStart < 0) return null;
		const fade = spinEndAt < 0 ? 1 : Math.max(0, 1 - (clock - spinEndAt) / HOLD_MS);
		if (fade <= 0) return null;
		const t = clock - pickStart - i * 40 - PICK_MS;
		if (t <= 0) return null;
		const w = 2 * Math.PI * SPIN_RPS / 1000;
		// eased spin-up: angle of a constant acceleration to full speed, then linear
		const angle = t < SPIN_UP_MS ? (w * t * t) / (2 * SPIN_UP_MS) : w * (t - SPIN_UP_MS / 2);
		return { angle, alpha: Math.min(1, t / 160) * fade };
	};

	const flyerPos = (f: Flyer) => {
		const t = (clock - f.leave) / (f.catchAt - f.leave);
		return {
			...flightPoint(f, Math.min(1, Math.max(0, t))),
			// off the card, large in the air, and into the horn
			scale: t < 0.75 ? 0.62 + 0.2 * Math.sin((Math.max(0, t) / 0.75) * Math.PI) : 0.62 - 0.3 * ((t - 0.75) / 0.25) ** 2,
			visible: t > 0 && t < 1,
		};
	};

	const stampScale = () => {
		if (stampStart < 0) return 0;
		const t = Math.min(1, (clock - stampStart) / STAMP_MS);
		if (t <= 0) return 0;
		// slams in oversized and settles, like a rubber stamp hitting paper
		return t < 0.35 ? 2.2 - 1.3 * easeOutCubic(t / 0.35) : 0.9 + 0.1 * easeOutCubic((t - 0.35) / 0.65);
	};

	context.eventEmitter.subscribeOnMount({
		banditCollect: async (event) => {
			startClock();
			collected = false;
			tagAlpha = 1;
			mult = event.mult;
			stampStart = -1;
			// each prize tips toward the first collector to take it
			const first = event.collectors[0];
			sacks = event.sacks.map((s) => ({
				x: cellX(s.reel),
				y: cellY(s.row),
				value: s.value,
				side: first && cellX(first.reel) < cellX(s.reel) ? -1 : 1,
			}));
			tags = event.collectors.map((c) => ({
				x: cellX(c.reel),
				y: cellY(c.row) - SYMBOL_SIZE * 0.36,
				shown: 0,
				stamped: false,
				pop: 0,
			}));

			// ── the plan ──
			const now = performance.now(), beat = beatMs(), firstBeat = now + msToHeardBeat();
			const nextBeat = (from: number) => firstBeat + Math.max(0, Math.ceil((from - firstBeat) / beat - 1e-3)) * beat;
			const offsets = phrase(sacks.length);
			// one Bandleader at a time: with two or three collecting at once, every record
			// flying everywhere at the same moment is unreadable
			let from = now + PICK_MS * 0.8 + FLY_MS;
			const phrases = event.collectors.map(() => {
				const first = nextBeat(from);
				const catches = offsets.map((o) => first + o * beat);
				from = catches[catches.length - 1] + FLY_MS * 0.8;
				return catches;
			});
			const last = phrases[phrases.length - 1][offsets.length - 1];
			// the band's last chord, on the beat after the last record (with the xN stamp where there is one)
			const stampAt = nextBeat(last + 170);
			const done = stampAt + HOLD_MS + 60;
			hats = event.collectors.map((c, i) => ({ x: cellX(c.reel), y: cellY(c.row), catches: phrases[i] }));
			flyers = hats.flatMap((hat) => hat.catches.map((catchAt, i) => ({ from: { x: sacks[i].x, y: sacks[i].y }, to: { x: hat.x, y: hat.y - SYMBOL_SIZE * 0.08 }, leave: catchAt - FLY_MS, catchAt })));
			const size = SYMBOL_SIZE * 1.35;
			fx = {
				flights: flyers,
				splashes: [
					...hats.flatMap((hat, h) => hat.catches.map((at, i) => ({ at, x: hat.x, y: hat.y - 8, size: size * (0.86 + 0.24 * (i / Math.max(1, offsets.length - 1))), kind: i + h }))),
					...hats.map((hat, h) => ({ at: stampAt, x: hat.x, y: hat.y - 8, size: size * 1.5, kind: h, tint: 0xe9a93a })),
				],
				blares: hats.map((hat) => ({ at: stampAt, x: hat.x, y: hat.y })),
			};
			pickStart = now;
			context.eventEmitter.broadcast({ type: 'mascotConduct', catches: phrases.flat(), stamp: stampAt, done });

			for (let b = 0; b < tags.length; b++) {
				const tag = tags[b];
				await waitUntil(phrases[b][0] - FLY_MS);
				context.eventEmitter.broadcast({ type: 'soundCollectGrab' });
				for (let i = 0; i < sacks.length; i++) {
					// told a little ahead, so the sound can be laid on the beat itself
					await waitUntil(phrases[b][i] - 40);
					context.eventEmitter.broadcast({ type: 'soundCoinIn', index: i, count: sacks.length, at: phrases[b][i] });
					await waitUntil(phrases[b][i]);
					tag.shown += sacks[i].value;
					tag.pop = performance.now();
					context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength: 0.22 + 0.3 * (i / sacks.length) });
				}
			}

			if (mult > 1) stampStart = stampAt - STAMP_MS * 0.35;
			await waitUntil(stampAt - 40);
			context.eventEmitter.broadcast({ type: 'soundCollectStamp', at: stampAt });
			await waitUntil(stampAt);
			for (const tag of tags) {
				tag.stamped = mult > 1;
				tag.shown = event.perCollector * mult;
				tag.pop = performance.now();
			}
			context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength: 1.1 });
			spinEndAt = done - HOLD_MS;
			await waitUntil(done);
			pickStart = -1;
			spinEndAt = -1;
			hats = [];
			flyers = [];
			fx = null;
			collected = true;
			stopClock();
		},
		// The setWin after a collection shows the spin's total; when it is put
		// away, the tags have done their job.
		winHide: async () => {
			if (!collected || tags.length === 0) return;
			collected = false;
			const t0 = performance.now();
			await new Promise<void>((resolve) => {
				const step = (now: number) => {
					tagAlpha = Math.max(0, 1 - (now - t0) / TAG_FADE_MS);
					if (tagAlpha > 0) requestAnimationFrame(step);
					else resolve();
				};
				requestAnimationFrame(step);
			});
			tags = [];
			stampStart = -1;
			tagAlpha = 1;
		},
		banditCollectClear: () => {
			collected = false;
			tagAlpha = 1;
			sacks = [];
			tags = [];
			flyers = [];
			hats = [];
			fx = null;
			stampStart = -1;
			pickStart = -1;
			spinEndAt = -1;
			stopClock();
		},
	});

	const tagPop = (tag: Tag) => {
		const t = (clock - tag.pop) / 220;
		return t >= 0 && t < 1 ? 1 + 0.25 * Math.sin(t * Math.PI) : 1;
	};
</script>

{#snippet ink(text: string, size: number, fill: number)}
	<Text
		anchor={0.5}
		{text}
		style={{ fontFamily: NUMBER_FONT, fontSize: size, fontWeight: '400', letterSpacing: 1, fill }}
	/>
{/snippet}

<BoardContainer>
	<!-- Each layer is a Container that is always there: a block that mounts later is added on top of everything otherwise -->
	<!-- 1. the Plates hop in place before they are taken -->
	<Container>
	{#each sacks as sack, i (i)}
		{@const age = pickAge(i)}
		{#if age >= 0}
			<PropMesh spec={P_PICK} env={{ t: age, side: sack.side }} x={sack.x} y={sack.y} width={CUP_SIZE} height={CUP_SIZE} anchor={0.5} />
			<!-- the copy lies over the reel's sack, so it carries the value too -->
			<SackBadge
				prize={sack.value / 100}
				x={sack.x}
				y={sack.y - pPickLift(age) * (CUP_SIZE / CANVAS)}
			/>
		{/if}
	{/each}

	<!-- 1b. after the hop, each record on the reel plays (turns in its own
	     plane) until the collection is put away -->
	{#each sacks as sack, i (i)}
		{@const play = playing(i)}
		{#if play}
			<SackBadge prize={sack.value / 100} x={sack.x} y={sack.y} spin={play.angle} spinAlpha={play.alpha} />
		{/if}
	{/each}

	</Container>

	<!-- 2. the Bandleaders catching, each on his own card -->
	<Container>
	{#each hats as hat, i (i)}
		<Container x={hat.x} y={hat.y}>
			<Sprite key="gbSymbolPaper" anchor={0.5} width={SYMBOL_SIZE} height={SYMBOL_SIZE} />
		</Container>
	{/each}
	</Container>
	<Container>
	{#if fx}
		<CollectFx plan={fx} />
	{/if}
	</Container>
	<Container>
	{#each hats as hat, i (i)}
		<Container x={hat.x} y={hat.y}>
			<SymbolFrameAct symbolName="W" symbolInfo={hatInfo} mode="catch" catches={hat.catches} showWinFrame={false} />
		</Container>
	{/each}
	</Container>

	<!-- 2b. copies in flight -->
	<Container>
	{#each flyers as flyer, i (i)}
		{@const p = flyerPos(flyer)}
		{#if p.visible}
			<Sprite
				key="gbP"
				anchor={0.5}
				x={p.x}
				y={p.y}
				width={SYMBOL_SIZE * p.scale}
				height={SYMBOL_SIZE * p.scale}
			/>
			<!-- the value it carries, so the count-up on the tag can be followed -->
			<SackBadge
				prize={(sacks[i % sacks.length]?.value ?? 0) / 100}
				x={p.x}
				y={p.y}
				scale={p.scale / 0.88}
				spin={(clock - flyer.leave) * 2 * Math.PI * FLY_RPS / 1000}
			/>
		{/if}
	{/each}

	</Container>

	<!-- 3. each Chef's tag: a paper ticket with a red offset print, the way
	     the screenprint plates are built (flat inks, no glow) -->
	<Container alpha={tagAlpha}>
	{#each tags as tag, i (i)}
		{#if tag.shown > 0}
			{@const s = tagPop(tag)}
			{@const amountText = bookEventAmountToCurrencyString(tag.shown)}
			<Container x={tag.x} y={tag.y} scale={s}>
				<Graphics
					draw={(g) => {
						g.clear();
						const w = SYMBOL_SIZE * 0.92;
						const h = SYMBOL_SIZE * 0.34;
						g.roundRect(-w / 2 + 4, -h / 2 + 4, w, h, 8).fill(RED);
						g.roundRect(-w / 2, -h / 2, w, h, 8).fill(PAPER).stroke({ width: 3, color: INK });
					}}
				/>
				{@render ink(amountText, Math.min(30, 180 / Math.max(6, amountText.length)), isBigPrize(tag.shown) ? RED : INK)}
			</Container>
			{#if tag.stamped || stampStart >= 0}
				{@const st = stampScale()}
				{#if st > 0}
					<Container x={tag.x + SYMBOL_SIZE * 0.38} y={tag.y - SYMBOL_SIZE * 0.22} scale={st} rotation={-0.18}>
						<Graphics
							draw={(g) => {
								g.clear();
								g.circle(0, 0, SYMBOL_SIZE * 0.2).fill(RED).stroke({ width: 3, color: INK });
							}}
						/>
						{@render ink(`×${mult}`, 30, PAPER)}
					</Container>
				{/if}
			{/if}
		{/if}
	{/each}
	</Container>
</BoardContainer>
