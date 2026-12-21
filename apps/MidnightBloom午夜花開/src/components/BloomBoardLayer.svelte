<script lang="ts">
	// Midnight Bloom board features (2026-12-20 math), drawn over the reels from game/bloomBoard.svelte.ts:
	//   Moon Respin   a moonlight column stands over each held reel while the others spin again
	//   Vesper        vines climb from the bottom of a reel (base game, each cell turns WILD as the tip reaches it);
	//                 in her free spins sticky Wilds carry a vine wreath and send a vine into a neighbour each spin
	//   Isolde        potions fall onto cells and splash; the bottle stays in the cell's corner with its multiplier
	// Motion is short and then still (memory: motion restraint) — nothing here loops while idle.
	import { onDestroy, onMount } from 'svelte';
	import { Container, Graphics, Sprite, Text } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { stateBet } from 'state-shared';

	import { SYMBOL_SIZE, BOARD_DIMENSIONS } from '../game/constants';
	import { getSymbolX } from '../game/utils';
	import { GAME_FONT, GAME_FONT_WEIGHT } from '../game/fonts';
	import { bloomBoard, needsStickyWildOverlay, parseKey, potionArt, type CastPoint, type Cell, SEED_FLIGHT_MS, VINE_CELL_MS, SPREAD_MS, POTION_FALL_MS } from '../game/bloomBoard.svelte';
	import { stateGame } from '../game/stateGame.svelte';
	import { getContext } from '../game/context';
	import BoardContainer from './BoardContainer.svelte';

	const context = getContext();
	let reduced = $state(false);
	onMount(() => {
		const preference = matchMedia('(prefers-reduced-motion: reduce)');
		const update = () => { reduced = preference.matches; };
		update();
		preference.addEventListener('change', update);
		return () => preference.removeEventListener('change', update);
	});
	const S = SYMBOL_SIZE;
	// padded row r is centred at (r - 0.5) * S (same as the reels and the win lines)
	const cx = (reel: number) => getSymbolX(reel);
	const cy = (row: number) => row * S - S / 2;
	const clamp = (v: number) => Math.max(0, Math.min(1, v));
	const easeOut = (t: number) => 1 - (1 - t) ** 3;
	const backOut = (t: number) => {
		const c = 1.6;
		return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2;
	};

	// one clock, running only while something on the layer is still moving
	let now = $state(performance.now());
	let raf = 0;
	const busyUntil = () => {
		let t = 0;
		const k = stateBet.isTurbo ? 0.55 : 1;
		for (const v of bloomBoard.vines) t = Math.max(t, v.at + (v.cells.length + 1) * VINE_CELL_MS * k);
		if (bloomBoard.vineFadeAt) t = Math.max(t, bloomBoard.vineFadeAt + 600);
		for (const s of bloomBoard.spreads) t = Math.max(t, s.at + SPREAD_MS + 700);
		for (const at of Object.values(bloomBoard.stickyAt)) t = Math.max(t, at + 600);
		for (const f of bloomBoard.falls) t = Math.max(t, f.at + POTION_FALL_MS + 600);
		if (bloomBoard.locked.length) t = Math.max(t, (bloomBoard.lockFadeAt || Infinity) + 700, bloomBoard.lockedAt + 400);
		return t;
	};
	const tick = (t: number) => {
		now = t;
		raf = t < busyUntil() ? requestAnimationFrame(tick) : 0;
	};
	$effect(() => {
		// any change to the layer's state wakes the clock
		void bloomBoard.vines;
		void bloomBoard.vineFadeAt;
		void bloomBoard.spreads;
		void bloomBoard.falls;
		void bloomBoard.locked;
		void bloomBoard.lockFadeAt;
		void Object.keys(bloomBoard.stickyAt).length;
		if (!raf) raf = requestAnimationFrame(tick);
	});
	onDestroy(() => cancelAnimationFrame(raf));

	const turbo = $derived(stateBet.isTurbo ? 0.55 : 1);

	const toBoard = (p: CastPoint) => {
		const b = context.stateGameDerived.boardLayout();
		return { x: (p.x - b.x) / b.scale + b.pivot.x, y: (p.y - b.y) / b.scale + b.pivot.y };
	};
	const arc = (from: CastPoint, to: CastPoint, t: number, height: number) => ({
		x: from.x + (to.x - from.x) * t,
		y: from.y + (to.y - from.y) * t - height * 4 * t * (1 - t),
	});
	const seedFlights = $derived(bloomBoard.vines.flatMap((vine) => {
		if (!vine.from || !vine.cells.length || reduced) return [];
		const t = now < vine.at ? (now - vine.from.at) / (vine.at - vine.from.at)
			: 1 + (now - vine.at) / (SEED_FLIGHT_MS * turbo);
		if (t < 0 || t > 1.55) return [];
		const from = toBoard(vine.from);
		const to = { x: cx(vine.reel), y: cy(vine.cells[0].row) + S * .43 };
		return [{ reel: vine.reel, from, to, t }];
	}));

	// ---- Moon Respin: the held reels in moonlight -------------------------------------------------------
	const lockAlpha = $derived.by(() => {
		if (!bloomBoard.locked.length) return 0;
		const into = clamp((now - bloomBoard.lockedAt) / 320);
		const out = bloomBoard.lockFadeAt ? 1 - clamp((now - bloomBoard.lockFadeAt) / 650) : 1;
		return easeOut(into) * out;
	});
	function moonGlassHeight(index: number) {
		const h = S * BOARD_DIMENSIONS.y - 4;
		if (reduced) return h;
		const forming = clamp((now - bloomBoard.lockedAt - index * 55) / 425);
		const releasing = bloomBoard.lockFadeAt ? clamp((now - bloomBoard.lockFadeAt - index * 40) / 560) : 0;
		return h * easeOut(forming) * (1 - releasing * releasing * releasing);
	}
	function drawMoonGlass(g: PixiGraphics, reel: number, h: number) {
		if (h < 34) return;
		const x = cx(reel) - S / 2 + 2;
		const w = S - 4;
		const y = 2;
		const fill = 0xb7b4ec;
		g.roundRect(x, y, w, h, 11).fill({ color: fill, alpha: .095 });
		g.roundRect(x, y, w, h, 11).stroke({ color: 0xb7c5ff, alpha: .76, width: 2.2 });
		g.roundRect(x + 5, y + 5, w - 10, h - 10, 8).stroke({ color: 0xf1eeff, alpha: .35, width: 1.15 });
		g.poly([x + 5, y + 12, x + 13, y + 5, x + 24, y + 5, x + 14, y + h - 11,
			x + 7, y + h - 17]).fill({ color: 0xeeeaff, alpha: .19 });
		g.poly([x + w - 12, y + 10, x + w - 5, y + 16, x + w - 6, y + h - 17,
			x + w - 14, y + h - 8]).fill({ color: 0x8987db, alpha: .21 });
		g.roundRect(x + 11, y + 4, w - 22, 5, 2).fill({ color: 0xf5f2ff, alpha: .36 });
		g.roundRect(x + 11, y + h - 8, w - 22, 5, 2).fill({ color: 0xc9b9ff, alpha: .26 });
	}

	// ---- Vesper's climbing vines (base game) -------------------------------------------------------------
	type Piece = { key: string; x: number; y: number; h: number; w: number };
	const VINE_ASPECT: Record<string, number> = { bloomVineRoot: 237 / 256, bloomVineSeg: 243 / 256, bloomVineTop: 104 / 256 };
	const vinePieces = $derived.by(() => {
		const out: Piece[] = [];
		for (const v of bloomBoard.vines) {
			const grown = (now - v.at) / (VINE_CELL_MS * turbo);
			v.cells.forEach((cell, n) => {
				const part = clamp(grown - n);
				if (part <= 0) return;
				const key = n === 0 ? 'bloomVineRoot' : n === v.cells.length - 1 ? 'bloomVineTop' : 'bloomVineSeg';
				const h = S * part;
				// grows from the bottom edge of its cell
				out.push({ key, x: cx(cell.reel), y: cy(cell.row) + S / 2, h, w: S * VINE_ASPECT[key] });
			});
		}
		return out;
	});
	const vineAlpha = $derived(bloomBoard.vineFadeAt ? 1 - clamp((now - bloomBoard.vineFadeAt) / 550) : 1);
	// a soft bloom of light on each cell the moment it turns WILD
	const vineFlashes = $derived.by(() => {
		const out: { x: number; y: number; a: number; s: number }[] = [];
		for (const v of bloomBoard.vines)
			v.cells.forEach((cell, n) => {
				const since = now - (v.at + (n + 1) * VINE_CELL_MS * turbo);
				if (since < 0 || since > 420) return;
				const t = since / 420;
				out.push({ x: cx(cell.reel), y: cy(cell.row), a: 0.55 * (1 - t), s: S * (0.9 + 0.5 * easeOut(t)) });
			});
		return out;
	});

	// ---- Vesper's free spins: vines spreading between cells, sticky Wilds -------------------------------
	const spreadPieces = $derived.by(() =>
		bloomBoard.spreads
			.map((s) => {
				const t = clamp((now - s.at) / (SPREAD_MS * turbo));
				const fade = 1 - clamp((now - s.at - SPREAD_MS * turbo - 150) / 450);
				const dx = s.to.reel - s.from.reel;
				const dy = s.to.row - s.from.row;
				return {
					x: cx(s.from.reel),
					y: cy(s.from.row),
					// the vine art grows upwards: turn "up" onto the direction of the new cell
					rotation: Math.atan2(dx, -dy),
					h: S * easeOut(t),
					a: fade,
				};
			})
			.filter((p) => p.a > 0 && p.h > 0),
	);
	const stickyCells = $derived(bloomBoard.sticky.map(parseKey));
	const ringScale = (cell: Cell) => {
		const at = bloomBoard.stickyAt[`${cell.reel},${cell.row}`];
		if (!at) return 1;
		const t = clamp((now - at) / 420);
		return 0.55 + 0.45 * backOut(t);
	};
	const wildKey = $derived(stateGame.hostess === 'isolde' ? 'gbWIsolde' : 'gbW');

	// ---- Isolde's potions --------------------------------------------------------------------------------
	const POTION_W = S * 0.5;
	const potionAt = (cell: Cell) => ({ x: cx(cell.reel) + S * 0.27, y: cy(cell.row) + S * 0.24 });
	const settled = $derived(
		Object.entries(bloomBoard.potions).map(([key, value]) => ({ cell: parseKey(key), value, key })),
	);
	const falling = $derived.by(() =>
		bloomBoard.falls
			.map((f) => {
				const cell = parseKey(f.key);
				const to = potionAt(cell);
				const origin = !reduced ? f.from : undefined;
				const from = origin ? toBoard(origin) : null;
				const end = f.at + POTION_FALL_MS * turbo;
				const launch = origin?.at ?? f.at;
				const t = (now - launch) / (end - launch);
				const p = from ? arc(from, to, t, S * .82) : { x: to.x, y: to.y - S * 1.7 * (1 - t * t) };
				return { cell, value: f.value, t, key: f.key, from, to, p };
			})
			.filter((f) => f.t >= 0 && f.t < 1),
	);
	const splashes = $derived.by(() =>
		bloomBoard.falls
			.map((f) => ({ cell: parseKey(f.key), t: (now - f.at - POTION_FALL_MS * turbo) / 460 }))
			.filter((s) => s.t >= 0 && s.t < 1),
	);
	const label = (v: number) => `${v}×`;
	const labelStyle = (v: number) => ({
		fontFamily: GAME_FONT,
		fontWeight: GAME_FONT_WEIGHT,
		fontSize: S * (v >= 10 ? 0.15 : 0.18),
		fill: 0x3a1430,
		stroke: { color: 0xfff1d6, width: S * 0.02 },
	});
</script>

<BoardContainer>
	<!-- Transparent face and refracted edges enclose the entire held column. -->
	{#if lockAlpha > 0}
		{#each bloomBoard.locked as reel, index (reel)}
			{@const h = moonGlassHeight(index)}
			{@const formingGlint = reduced ? 0 : 1 - clamp((h - S * 3.35) / (S * 1.6))}
			{#if h >= 34}
				<Sprite
					key="bloomMoonlock"
					anchor={0.5}
					x={cx(reel)}
					y={2 + h / 2}
					width={S * .95}
					height={h}
					alpha={0.2 * lockAlpha}
					blendMode="add"
				/>
				<Graphics draw={(g) => drawMoonGlass(g, reel, h)} alpha={lockAlpha} eventMode="none" />
				{#if formingGlint > .001}
					<Sprite key="bloomGlow" anchor={.5} x={cx(reel)} y={Math.min(h + 1, S * BOARD_DIMENSIONS.y - S * .15)}
						width={S * .99} height={Math.min(S * .34, h * .5)}
						tint={0xded7ff} alpha={lockAlpha * formingGlint * .57} blendMode="add" eventMode="none" />
				{/if}
			{/if}
		{/each}
	{/if}

	{#each seedFlights as shot (shot.reel)}
		{#if shot.t < 1}
			{#each [6, 5, 4, 3, 2, 1, 0] as i (i)}
				{@const p = arc(shot.from, shot.to, Math.max(0, shot.t - i * .047), S * .55)}
				{@const d = S * (.44 - i * .047)}
				<Sprite key="bloomGlow" anchor={.5} x={p.x} y={p.y} width={d} height={d}
					tint={i === 0 ? 0xeaffb1 : 0x7bfc93} alpha={(1 - i / 8) * clamp(shot.t * 10)} blendMode="add" />
			{/each}
		{:else}
			{@const t = (shot.t - 1) / .55}
			<Sprite key="bloomGlow" anchor={.5} x={shot.to.x} y={shot.to.y} width={S * (.48 + t)}
				height={S * (.26 + t * .4)} tint={0xd7ff94} alpha={.82 * (1 - t)} blendMode="add" />
			{#each [0, 1, 2, 3, 4] as i (i)}
				<Sprite key="bloomGlow" anchor={.5} x={shot.to.x + (i - 2) * S * .18 * t}
					y={shot.to.y - Math.sin((i + 1) * Math.PI / 6) * S * .56 * t} width={S * .16} height={S * .21}
					tint={0xaeff94} alpha={.8 * (1 - t)} blendMode="add" />
			{/each}
		{/if}
	{/each}

	<!-- Vesper: vines climbing a reel -->
	{#if vineAlpha > 0}
		{#each vineFlashes as f, i (i)}
			<Sprite key="fxGlow" anchor={0.5} x={f.x} y={f.y} width={f.s} height={f.s} tint={0xd8ffb0} alpha={f.a} blendMode="add" />
		{/each}
		{#each vinePieces as p, i (i)}
			<Sprite key={p.key} anchor={{ x: 0.5, y: 1 }} x={p.x} y={p.y} width={p.w} height={p.h} alpha={vineAlpha} />
		{/each}
	{/if}

	<!-- Vesper's free spins: sticky Wilds (drawn whole while the reels turn under them), their wreaths, new vines -->
	{#each stickyCells as cell (`${cell.reel},${cell.row}`)}
		{#if needsStickyWildOverlay(cell)}
			<Sprite key={wildKey} anchor={0.5} x={cx(cell.reel)} y={cy(cell.row)} width={S * 0.9} height={S * 0.9} />
		{/if}
		<Sprite
			key="bloomStickyRing"
			anchor={0.5}
			x={cx(cell.reel)}
			y={cy(cell.row)}
			width={S * .95 * ringScale(cell)}
			height={S * .93 * ringScale(cell)}
			alpha={.66}
		/>
	{/each}
	{#each spreadPieces as p, i (i)}
		<Sprite key="bloomVineSeg" anchor={{ x: 0.5, y: 1 }} x={p.x} y={p.y} rotation={p.rotation} width={S * 0.8} height={p.h} alpha={p.a} />
	{/each}

	<!-- Isolde: potions in the cells' corners, falling ones, splashes -->
	{#each settled as p (p.key)}
		<Container x={potionAt(p.cell).x} y={potionAt(p.cell).y}>
			<Sprite key={potionArt(p.value)} anchor={0.5} width={POTION_W} height={POTION_W * 0.96} />
			<Text anchor={0.5} y={POTION_W * 0.07} text={label(p.value)} style={labelStyle(p.value)} />
		</Container>
	{/each}
	{#each falling as f (f.key)}
		{#if f.from}
			{#each [4, 3, 2, 1] as i (i)}
				{@const t = f.t - i * .061}
				{#if t > 0}
					{@const p = arc(f.from, f.to, t, S * .82)}
					<Sprite key="bloomBubble1" anchor={.5} x={p.x} y={p.y + Math.sin(i * 4 + t * 18) * S * .11}
						width={S * (.23 - i * .027)} height={S * (.23 - i * .027)} tint={0xceffa2}
						alpha={.85 - i * .13} blendMode="add" />
				{/if}
			{/each}
		{/if}
		<Container x={f.p.x} y={f.p.y} rotation={(1 - f.t) * (f.from ? -.8 : .5)}
			scale={f.from ? .55 + easeOut(f.t) * .45 : 1} alpha={clamp(f.t * 7)}>
			<Sprite key={potionArt(f.value)} anchor={0.5} width={POTION_W * 1.15} height={POTION_W * 1.1} />
			<Text anchor={0.5} y={POTION_W * 0.08} text={label(f.value)} style={labelStyle(f.value)} />
		</Container>
	{/each}
	{#each splashes as s, i (i)}
		{#if !reduced}
			<Sprite key="bloomGlow" anchor={.5} x={potionAt(s.cell).x} y={potionAt(s.cell).y}
				width={S * (.48 + s.t * .76)} height={S * (.28 + s.t * .44)}
				tint={0xccff81} alpha={.67 * (1 - s.t) ** 2} blendMode="add" />
			{#each [0, 1, 2, 3, 4] as i (i)}
				<Sprite key="bloomBubble2" anchor={.5}
					x={potionAt(s.cell).x + (i - 2) * S * .17 * easeOut(s.t)}
					y={potionAt(s.cell).y - Math.sin((i + 1) * Math.PI / 6) * S * .64 * easeOut(s.t)}
					width={S * (.16 - .025 * (i % 3))} height={S * (.16 - .025 * (i % 3))}
					alpha={.84 * (1 - s.t)} />
			{/each}
		{/if}
		<Sprite
			key="bloomSplash"
			anchor={0.5}
			x={potionAt(s.cell).x - S * 0.12}
			y={potionAt(s.cell).y - S * 0.1}
			width={S * (0.45 + 0.75 * easeOut(s.t))}
			height={S * (0.45 + 0.75 * easeOut(s.t))}
			alpha={0.85 * (1 - s.t)}
		/>
	{/each}
</BoardContainer>
