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
	import { onDestroy } from 'svelte';
	import { Container, Graphics, Sprite, Text } from 'pixi-svelte';
	import { stateBet } from 'state-shared';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';

	import { getContext } from '../game/context';
	import { BOARD_DIMENSIONS, SYMBOL_SIZE, JAR_SIZE, JAR_LABEL_Y, jarPresentationTier } from '../game/constants';
	import { getSymbolX } from '../game/utils';
	import BoardContainer from './BoardContainer.svelte';
	import InkNumber from './InkNumber.svelte';
	import NineSliceArt from './NineSliceArt.svelte';
	import SackBadge from './SackBadge.svelte';
	import { GAME_FONT, NUMBER_FONT } from '../game/fonts';
	import { gameText } from '../game/i18nText';

	const context = getContext();

	const PAPER = 0xf5e6be;
	const RED = 0xc45240;
	const GOLD = 0xe8ad45;
	const INK = 0x171c1a;

	const PICK_MS = 320;
	const FLY_MS = 410;
	const STAGGER_MS = 88;
	const STAMP_MS = 520;
	const TAG_FADE_MS = 240;
	const TAG_W = SYMBOL_SIZE * 0.94;
	const TAG_H = SYMBOL_SIZE * 0.39;
	const TOTAL_W = SYMBOL_SIZE * 2.1;
	const TOTAL_H = SYMBOL_SIZE * 0.73;

	// visible padded row r sits at (r - 0.5) * SYMBOL_SIZE
	const cellY = (row: number) => row * SYMBOL_SIZE - SYMBOL_SIZE / 2;
	const cellX = (reel: number) => getSymbolX(reel);

	type Tag = { x: number; y: number; cookY: number; shown: number; pop: number; hitTier: number };
	type Flyer = { fromX: number; fromY: number; toX: number; toY: number; start: number; duration: number; tier: number };

	let sacks = $state<{ x: number; y: number; value: number; tier: number }[]>([]);
	let tags = $state<Tag[]>([]);
	let activeCells = $state(new Set<number>());
	let flyers = $state<Flyer[]>([]);
	let mult = $state(1);
	let largestTier = $state(0);
	let clock = $state(0);
	let pickStart = $state(-1);
	let pickDuration = $state(PICK_MS);
	let stampStart = $state(-1);
	let tagAlpha = $state(1);
	let focusAlpha = $state(0);
	let cappedAmount = $state<number | null>(null);
	let collected = false;
	let generation = 0;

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
	onDestroy(() => {
		generation += 1;
		stopClock();
	});

	const waitUntil = (until: number, run: number) =>
		new Promise<boolean>((resolve) => {
			const check = (now: number) => {
				if (run !== generation) resolve(false);
				else if (now >= until) resolve(true);
				else requestAnimationFrame(check);
			};
			requestAnimationFrame(check);
		});

	const easeOutCubic = (t: number) => 1 - (1 - t) ** 3;
	const easeInOut = (t: number) => (t < 0.5 ? 2 * t * t : 1 - (-2 * t + 2) ** 2 / 2);

	const pickHop = (i: number) => {
		if (pickStart < 0) return 0;
		const t = (clock - pickStart - i * 18) / pickDuration;
		if (t <= 0 || t >= 1) return 0;
		return Math.sin(t * Math.PI);
	};

	const flyerPos = (f: Flyer) => {
		const t = Math.min(1, Math.max(0, (clock - f.start) / f.duration));
		const e = easeInOut(t);
		// a lob, not a straight line: sacks are thrown, and the arc keeps crossing
		// paths readable when several Cooks collect at once
		const arc = Math.sin(t * Math.PI);
		const lift = arc * Math.min(SYMBOL_SIZE * 0.65, Math.min(f.fromY, f.toY) * 0.6);
		return {
			x: f.fromX + (f.toX - f.fromX) * e,
			y: f.fromY + (f.toY - f.fromY) * e - lift,
			scale: 0.46 + (0.18 + 0.16 * f.tier) * arc,
			visible: t > 0 && t < 1,
		};
	};

	const stampScale = () => {
		if (stampStart < 0) return 0;
		const t = Math.min(1, (clock - stampStart) / STAMP_MS);
		// slams in oversized and settles, like a rubber stamp hitting paper
		return t < 0.35 ? 2.2 - 1.3 * easeOutCubic(t / 0.35) : 0.9 + 0.1 * easeOutCubic((t - 0.35) / 0.65);
	};

	context.eventEmitter.subscribeOnMount({
		banditCollect: async (event) => {
			if (!event.sacks.length || !event.collectors.length) return;
			const run = ++generation;
			const tempo = stateBet.isTurbo ? 0.76 : 1;
			const cellKey = (cell: Cell) => cell.reel * BOARD_DIMENSIONS.y + cell.row - 1;
			startClock();
			collected = false;
			tagAlpha = 1;
			focusAlpha = 1;
			cappedAmount = null;
			mult = event.mult;
			stampStart = -1;
			activeCells = new Set([...event.sacks, ...event.collectors].map(cellKey));
			sacks = event.sacks
				.map((s) => ({ x: cellX(s.reel), y: cellY(s.row), value: s.value, tier: jarPresentationTier(s.value / 100) }))
				.sort((a, b) => a.value - b.value);
			largestTier = sacks[sacks.length - 1].tier;
			tags = event.collectors.map((c) => ({
				x: cellX(c.reel),
				y: Math.max(TAG_H * 0.6, cellY(c.row) - SYMBOL_SIZE * 0.34),
				cookY: cellY(c.row),
				shown: 0,
				pop: -Infinity,
				hitTier: 0,
			}));
			flyers = [];

			pickDuration = PICK_MS * tempo;
			pickStart = performance.now();
			context.eventEmitter.broadcast({ type: 'mascotCollectStart' });
			if (!(await waitUntil(pickStart + pickDuration + (sacks.length - 1) * 18, run))) return;

			// Each Cook gets every Jar. Stagger the flights and let the most
			// valuable Jar land last so its value and impact have a clear beat.
			for (const [cookIndex, tag] of tags.entries()) {
				const base = performance.now();
				flyers = sacks.map((s, i) => ({
					fromX: s.x,
					fromY: s.y,
					toX: tag.x,
					toY: tag.cookY,
					start: base + i * STAGGER_MS * tempo,
					duration: (FLY_MS + 65 * s.tier) * tempo,
					tier: s.tier,
				}));
				context.eventEmitter.broadcast({ type: 'soundCollectGrab' });
				for (let i = 0; i < sacks.length; i++) {
					const flight = flyers[i];
					if (!(await waitUntil(flight.start + flight.duration, run))) return;
					const sack = sacks[i];
					context.eventEmitter.broadcast({ type: 'soundCoinIn', index: i });
					tag.shown += sack.value;
					tag.hitTier = sack.tier;
					tag.pop = performance.now();
					if (sack.tier > 0) {
						context.eventEmitter.broadcast({ type: 'boardFrameImpact', strength: sack.tier === 2 ? 1.15 : 0.65 });
					}
					if (cookIndex === tags.length - 1 && i === sacks.length - 1) {
						context.eventEmitter.broadcast({ type: 'mascotCollectHit', tier: sack.tier });
					}
				}
				if (!(await waitUntil(performance.now() + 90 * tempo, run))) return;
				flyers = [];
			}

			if (mult > 1) {
				stampStart = performance.now();
				context.eventEmitter.broadcast({ type: 'soundCollectStamp' });
				if (!(await waitUntil(stampStart + STAMP_MS * 0.35, run))) return;
				for (const tag of tags) {
					tag.shown = event.perCollector * mult;
					tag.pop = performance.now();
				}
				if (!(await waitUntil(stampStart + STAMP_MS, run))) return;
			}
			if (!(await waitUntil(performance.now() + (220 + 135 * largestTier) * tempo, run))) return;
			// A capped round can still show each Cook's full basket. The book
			// provides only the paid total, so print it once for the whole board.
			if (event.amount < event.perCollector * event.mult * event.collectors.length) {
				cappedAmount = event.amount;
				if (!(await waitUntil(performance.now() + 640 * tempo, run))) return;
			}
			const release = performance.now();
			if (!(await new Promise<boolean>((resolve) => {
				const step = (now: number) => {
					if (run !== generation) return resolve(false);
					focusAlpha = Math.max(0, 1 - (now - release) / 150);
					if (focusAlpha > 0) requestAnimationFrame(step);
					else resolve(true);
				};
				requestAnimationFrame(step);
			}))) return;
			pickStart = -1;
			collected = true;
			stopClock();
		},
		// The setWin after a collection shows the spin's total; when it is put
		// away, the tags have done their job.
		winHide: async () => {
			if (!collected || tags.length === 0) return;
			collected = false;
			const run = generation;
			const t0 = performance.now();
			await new Promise<void>((resolve) => {
				const step = (now: number) => {
					if (run !== generation) return resolve();
					tagAlpha = Math.max(0, 1 - (now - t0) / TAG_FADE_MS);
					if (tagAlpha > 0) requestAnimationFrame(step);
					else resolve();
				};
				requestAnimationFrame(step);
			});
			if (run !== generation) return;
			tags = [];
			cappedAmount = null;
			stampStart = -1;
			tagAlpha = 1;
		},
		banditCollectClear: () => {
			generation += 1;
			collected = false;
			tagAlpha = 1;
			focusAlpha = 0;
			cappedAmount = null;
			sacks = [];
			tags = [];
			flyers = [];
			stampStart = -1;
			pickStart = -1;
			stopClock();
		},
	});

	const tagPop = (tag: Tag) => {
		const t = (clock - tag.pop) / 220;
		return t >= 0 && t < 1 ? 1 + (0.11 + 0.04 * tag.hitTier) * Math.sin(t * Math.PI) : 1;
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
	<Container alpha={focusAlpha} visible={focusAlpha > 0}>
		{#if focusAlpha > 0}
			<Graphics draw={(g) => {
				g.clear();
				for (let reel = 0; reel < BOARD_DIMENSIONS.x; reel++) {
					for (let row = 0; row < BOARD_DIMENSIONS.y; row++) {
						if (activeCells.has(reel * BOARD_DIMENSIONS.y + row)) continue;
						g.rect(reel * SYMBOL_SIZE, row * SYMBOL_SIZE, SYMBOL_SIZE, SYMBOL_SIZE)
							.fill({ color: INK, alpha: [0.39, 0.49, 0.57][largestTier] });
					}
				}
			}} />
		{/if}
	</Container>
	<!-- Jars hop in place before they are collected. -->
	{#each sacks as sack, i (i)}
		{@const hop = pickHop(i)}
		{#if hop > 0}
			<Sprite
				key="gbP"
				anchor={0.5}
				x={sack.x}
				y={sack.y - hop * SYMBOL_SIZE * 0.12}
				width={SYMBOL_SIZE * JAR_SIZE * (1 + hop * 0.12)}
				height={SYMBOL_SIZE * JAR_SIZE * (1 + hop * 0.12)}
			/>
			<!-- the copy lies over the reel's sack, so it carries the value too -->
			<SackBadge
				prize={sack.value / 100}
				x={sack.x}
				y={sack.y - hop * SYMBOL_SIZE * 0.12 + SYMBOL_SIZE * JAR_LABEL_Y * (1 + hop * 0.12)}
				scale={1 + hop * 0.12}
			/>
		{/if}
	{/each}

	<!-- 2. copies in flight -->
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
				prize={(sacks[i]?.value ?? 0) / 100}
				x={p.x}
				y={p.y + SYMBOL_SIZE * JAR_LABEL_Y * (p.scale / JAR_SIZE)}
				scale={p.scale / JAR_SIZE}
			/>
		{/if}
	{/each}

	<Container>
		{#each tags as tag, i (i)}
			{@const impact = (clock - tag.pop) / 340}
			{#if tag.hitTier > 0 && impact >= 0 && impact < 1}
				<Sprite key={tag.hitTier === 2 ? 'gbFxV2_0' : 'gbFxV2_9'} anchor={0.5}
					x={tag.x} y={tag.cookY} width={SYMBOL_SIZE * (0.75 + impact * 0.8)}
					height={SYMBOL_SIZE * (0.75 + impact * 0.8)} alpha={1 - impact} />
			{/if}
		{/each}
	</Container>
	<Container alpha={tagAlpha}>
	{#if cappedAmount !== null}
		{@const title = gameText('collect')}
		<Container x={SYMBOL_SIZE * BOARD_DIMENSIONS.x / 2} y={SYMBOL_SIZE * BOARD_DIMENSIONS.y / 2}>
			<NineSliceArt assetKey="gbUiTicketV2" x={-TOTAL_W / 2} y={-TOTAL_H / 2}
				width={TOTAL_W} height={TOTAL_H} inset={64} top={120} bottom={64} />
			<Text text={title} anchor={0.5} y={-TOTAL_H * 0.38}
				style={{ fontFamily: GAME_FONT, fontSize: Math.min(23, 290 / title.length), fill: PAPER }} />
			<InkNumber text={bookEventAmountToCurrencyString(cappedAmount)} y={TOTAL_H * 0.12}
				fontSize={48} maxWidth={TOTAL_W * 0.8} />
		</Container>
	{:else}
	{#each tags as tag, i (i)}
		{#if tag.shown > 0}
			{@const s = tagPop(tag)}
			<Container x={tag.x} y={tag.y} scale={s}>
				<NineSliceArt assetKey="gbUiTicketV2" x={-TAG_W / 2} y={-TAG_H / 2}
					width={TAG_W} height={TAG_H} inset={64} top={120} bottom={64} />
				<InkNumber text={bookEventAmountToCurrencyString(tag.shown)}
					fontSize={34} maxWidth={TAG_W * 0.83} fill={tag.hitTier ? 0x772d24 : INK} />
				{#if tag.hitTier}
					<Graphics draw={(g) => {
						g.clear();
						g.roundRect(-TAG_W * 0.43, TAG_H * 0.36, TAG_W * 0.86, 4, 2)
							.fill(tag.hitTier === 2 ? RED : GOLD);
					}} />
				{/if}
			</Container>
			{#if stampStart >= 0}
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
	{/if}
	</Container>
</BoardContainer>
