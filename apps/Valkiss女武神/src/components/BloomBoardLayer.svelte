<script lang="ts">
	// VALKISS board features (2026-12-22 math), drawn over the reels from game/bloomBoard.svelte.ts:
	//   Gate Respin    a gateway drops over each held reel: two pillars, an arch, light rising from the threshold
	//   Sigrun         a slit of light opens at the left end of a row and a molten spear runs out of it, cell by cell;
	//                  every cell it passes turns WILD. In her free spins the Wilds stay in a poured gold setting
	//   Freya          round shields spin down edge-on and slam flat with their multiplier. Three or more side by side
	//                  close into a Shield Wall: a clasp snaps shut between each pair and each counts 1x more
	// Painted props and cels: design/build_valkiss_fx.py. Short, then still: nothing loops while idle.
	import { onDestroy, onMount } from 'svelte';
	import { Container, Graphics, Sprite, Text } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { stateBet } from 'state-shared';

	import { SYMBOL_SIZE, BOARD_DIMENSIONS } from '../game/constants';
	import { getSymbolX } from '../game/utils';
	import { GAME_FONT, GAME_FONT_WEIGHT } from '../game/fonts';
	import { bloomBoard, needsStickyWildOverlay, parseKey, potionArt, shieldValue, wallSince, type CastPoint, type Cell, SEED_FLIGHT_MS, SPEAR_CELL_MS, SPEAR_SLIT_MS, POTION_FALL_MS, WALL_MS } from '../game/bloomBoard.svelte';
	import { stateGame } from '../game/stateGame.svelte';
	import { getContext } from '../game/context';
	import BoardContainer from './BoardContainer.svelte';
	import Cel from './Cel.svelte';
	import SpearSprite from './SpearSprite.svelte';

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
		for (const s of bloomBoard.spears) t = Math.max(t, s.at + (s.reach + 4) * SPEAR_CELL_MS * k + 1000);
		if (bloomBoard.spearFadeAt) t = Math.max(t, bloomBoard.spearFadeAt + 600);
		for (const at of Object.values(bloomBoard.stickyAt)) t = Math.max(t, at + 700);
		for (const f of bloomBoard.falls) t = Math.max(t, f.at + POTION_FALL_MS + 900);
		for (const at of Object.values(bloomBoard.wallAt)) t = Math.max(t, at + WALL_MS + 1500);
		if (bloomBoard.locked.length) t = Math.max(t, (bloomBoard.lockFadeAt || Infinity) + 700, bloomBoard.lockedAt + 400);
		return t;
	};
	const tick = (t: number) => {
		now = t;
		raf = t < busyUntil() ? requestAnimationFrame(tick) : 0;
	};
	$effect(() => {
		// any change to the layer's state wakes the clock
		void bloomBoard.spears;
		void bloomBoard.spearFadeAt;
		void bloomBoard.falls;
		void bloomBoard.wallAt;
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
	const BOARD_H = S * BOARD_DIMENSIONS.y;
	const LEFT = getSymbolX(0) - S * .5;

	// ---- the spear ----------------------------------------------------------------------------------------
	const SPEAR = S * 2.5, CEL_MS = 45;
	// from her hand it leaves up and away over the board's corner; the slit then opens where it comes back in
	const throws = $derived(bloomBoard.spears.flatMap((s) => {
		if (!s.from || reduced) return [];
		const end = s.at - SPEAR_SLIT_MS * turbo, t = (now - s.from.at) / Math.max(1, end - s.from.at);
		if (t < 0 || t >= 1) return [];
		const from = toBoard(s.from), to = { x: from.x - S * 5.2, y: Math.min(from.y, 0) - S * 3.1 };
		return [{ row: s.row, x: from.x + (to.x - from.x) * t * (.4 + .6 * t), y: from.y + (to.y - from.y) * easeOut(t), angle: Math.atan2(to.y - from.y, to.x - from.x) - .35 * (1 - t), a: Math.min(1, t * 8) * (1 - t ** 4) }];
	}));
	const spearAlpha = $derived(bloomBoard.spearFadeAt ? 1 - clamp((now - bloomBoard.spearFadeAt) / 520) : 1);
	const runs = $derived(bloomBoard.spears.map((s) => ({ ...s, t: (now - s.at) / (SPEAR_CELL_MS * turbo) })));
	function drawSpears(g: PixiGraphics) {
		for (const r of runs) {
			const y = cy(r.row), right = cx(r.reach) + S * .5;
			// the slit: a thin upright lens of light at the row's left end
			const open = clamp((r.t * SPEAR_CELL_MS + SPEAR_SLIT_MS) / SPEAR_SLIT_MS) * (1 - clamp((r.t - r.reach - 1.5) / 3));
			if (open > 0) {
				for (const [color, k, a] of [[0xc8322b, 1, .5], [0xf2b544, .6, .85], [0xfff6dc, .26, 1]] as const)
					g.ellipse(LEFT + S * .04, y, S * .085 * k * open, S * .44 * open * (.7 + .3 * k)).fill({ color, alpha: a });
			}
			if (r.t <= 0) continue;
			const head = Math.min(right + S * .06, LEFT + r.t * S);
			// the score it leaves: a dark groove whose core cools from white to deep ember
			const cool = clamp((r.t - r.reach) / 7);
			g.moveTo(LEFT, y).lineTo(head - S * .1, y).stroke({ color: 0x1a0806, width: S * .075, alpha: .7 * spearAlpha, cap: 'butt' });
			g.moveTo(LEFT, y).lineTo(head - S * .1, y).stroke({ color: cool > .6 ? 0xc8522b : 0xf2a03c, width: S * .034, alpha: .95 * spearAlpha, cap: 'butt' });
			g.moveTo(LEFT, y).lineTo(head - S * .1, y).stroke({ color: 0xfff0c8, width: S * .013, alpha: (1 - cool) * spearAlpha, cap: 'butt' });
		}
	}
	// the spear in flight: it stops buried in the last cell, shivers twice and dissolves with the score
	const flying = $derived(reduced ? [] : runs.flatMap((r) => {
		if (r.t <= 0) return [];
		const head = Math.min(cx(r.reach) + S * .56, LEFT + r.t * S), stuck = r.t - (r.reach + 1.06), gone = clamp((stuck - 3.4) / 2.6);
		if (gone >= 1) return [];
		return [{ row: r.row, x: head, y: cy(r.row), shown: (head - LEFT) / SPEAR, a: (1 - gone) * spearAlpha, turn: stuck > 0 ? Math.sin(stuck * 4.6) * .03 * Math.exp(-stuck * .8) : 0 }];
	}));
	// fire torn off the shaft in every cell it passes, and the hit where it stops
	const trails = $derived(reduced ? [] : runs.flatMap((r) => r.cells.map((cell) => ({ key: `${r.row}:${cell.reel}`, x: cx(cell.reel) - S * .1, y: cy(cell.row), frame: ((r.t - cell.reel - .5) * SPEAR_CELL_MS * turbo) / CEL_MS }))));
	const hits = $derived(reduced ? [] : runs.map((r) => ({ row: r.row, x: cx(r.reach) + S * .34, y: cy(r.row), frame: ((r.t - r.reach - 1) * SPEAR_CELL_MS * turbo) / CEL_MS })));
	const cellFlash = $derived.by(() => runs.flatMap((r) => r.cells.map((cell) => {
		const since = (r.t - cell.reel - .7) / 5;
		return since < 0 || since > 1 ? null : { x: cx(cell.reel), y: cy(cell.row), a: .55 * (1 - since), w: S * (1 + .25 * since) };
	})).filter((f) => f !== null));

	// ---- sticky Wilds: gold poured round the cell ----------------------------------------------------------
	// The metal runs in from the left (the way the spear came), closes the frame, then cools to a dull rim.
	const stickyCells = $derived(bloomBoard.sticky.map(parseKey));
	const wildKey = $derived(stateGame.hostess === 'freya' ? 'gbWFreya' : 'gbW');
	function drawSticky(g: PixiGraphics) {
		for (const cell of stickyCells) {
			const at = bloomBoard.stickyAt[`${cell.reel},${cell.row}`];
			const t = at ? clamp((now - at) / 600) : 1, run = easeOut(clamp(t / .7)), hot = 1 - t;
			const x = cx(cell.reel), y = cy(cell.row), r = S * .465, n = S * .1;
			// half the outline (left middle -> top -> right middle), mirrored for the bottom; the corners are notched
			const half = [[-r, 0], [-r, -r + n], [-r + n, -r + n], [-r + n, -r], [r - n, -r], [r - n, -r + n], [r, -r + n], [r, 0]];
			const lengths = half.slice(1).map((p, i) => Math.hypot(p[0] - half[i][0], p[1] - half[i][1]));
			const total = lengths.reduce((a, b) => a + b, 0);
			const trace = (flip: number) => {
				let left = total * run;
				g.moveTo(x + half[0][0], y);
				for (let i = 0; i < lengths.length && left > 0; i++) {
					const k = Math.min(1, left / lengths[i]);
					g.lineTo(x + half[i][0] + (half[i + 1][0] - half[i][0]) * k, y + flip * (half[i][1] + (half[i + 1][1] - half[i][1]) * k));
					left -= lengths[i];
				}
			};
			for (const [color, w, a] of [[0x1c0f0a, .07, .9], [hot > .25 ? 0xffd884 : 0xc98a2c, .036, 1], [0xfff3cf, .011, .35 + .65 * hot]] as const) {
				for (const flip of [1, -1]) { trace(flip); g.stroke({ color, width: S * w, alpha: a, join: 'miter' }); }
			}
		}
	}

	// ---- Gate Respin --------------------------------------------------------------------------------------
	const lockAlpha = $derived.by(() => {
		if (!bloomBoard.locked.length) return 0;
		const into = clamp((now - bloomBoard.lockedAt) / 220);
		const out = bloomBoard.lockFadeAt ? 1 - clamp((now - bloomBoard.lockFadeAt) / 450) : 1;
		return into * out;
	});
	/** the gateway comes down over the reel from above and sits; 200 px of the picture are one cell, 78 px stand above the board */
	const gates = $derived(bloomBoard.locked.map((reel, index) => {
		const t = reduced ? 1 : clamp((now - bloomBoard.lockedAt - index * 90) / 300), drop = t < .72 ? 1 - (t / .72) ** 2 : -.012 * Math.sin((Math.PI * (t - .72)) / .28);
		return { reel, y: -S * .39 - drop * S * 1.1, a: clamp(t * 3), glow: t >= .72 ? 1 : 0 };
	}));

	// ---- Freya: shields and the wall -----------------------------------------------------------------------
	const SHIELD = S * .6;
	// low in the cell and right of its middle, so a pay line through the cell never strikes out the number
	const shieldAt = (cell: Cell) => ({ x: cx(cell.reel) + S * .17, y: cy(cell.row) + S * .2 });
	const settled = $derived(Object.entries(bloomBoard.potions).map(([key, value]) => {
		const cell = parseKey(key);
		return { key, cell, value, shown: shieldValue(cell) };
	}));
	const falling = $derived(bloomBoard.falls.map((f) => {
		const to = shieldAt(parseKey(f.key));
		const origin = !reduced ? f.from : undefined;
		const from = origin ? toBoard(origin) : { x: to.x, y: to.y - S * 2.4 };
		const launch = origin?.at ?? f.at, end = f.at + POTION_FALL_MS * turbo, t = (now - launch) / (end - launch);
		// tossed high, then straight down onto the cell: the last third is the drop
		const top = Math.min(from.y, to.y) - S * 1.5, u = clamp(t / .62), v = clamp((t - .62) / .38);
		const x = from.x + (to.x - from.x) * easeOut(u), y = t < .62 ? from.y + (top - from.y) * easeOut(u) : top + (to.y - top) * v * v;
		return { key: f.key, value: f.value, t, x, y, turn: Math.abs(Math.cos(t * 13)), size: 1.35 - .35 * v };
	}).filter((f) => f.t >= 0 && f.t < 1));
	const landed = (key: string) => {
		const f = bloomBoard.falls.find((x) => x.key === key);
		return f && !reduced ? (now - f.at - POTION_FALL_MS * turbo) / 380 : 2;
	};
	/** dust thrown out all round the rim as a shield slams flat */
	const slams = $derived(reduced ? [] : bloomBoard.falls.map((f) => ({ key: f.key, ...shieldAt(parseKey(f.key)), frame: (now - f.at - POTION_FALL_MS * turbo) / CEL_MS })));
	/** one clasp between each pair of shields in a wall: two halves slide in from the rims, meet, and light runs through the joint once */
	const clasps = $derived(bloomBoard.walls.flatMap((w) => {
		const age = now - wallSince(w);
		return Array.from({ length: w.to - w.from }, (_, i) => {
			const t = reduced ? 1 : clamp((age - i * 60) / (WALL_MS * turbo * .5));
			return { key: `${w.row}:${w.from + i}`, x: (cx(w.from + i) + cx(w.from + i + 1)) / 2 + S * .17, y: cy(w.row) + S * .2, grow: t > 0 ? .55 + .45 * backOut(t) : 0, a: clamp(t * 4), frame: reduced ? -1 : (age - i * 60) / CEL_MS };
		});
	}));
	const wallPlates = $derived(bloomBoard.walls.map((w) => ({ w, t: (now - wallSince(w)) / (WALL_MS * turbo) })));
	const wallPulse = (cell: Cell) => {
		const w = bloomBoard.walls.find((x) => x.row === cell.row && cell.reel >= x.from && cell.reel <= x.to);
		return w && !reduced ? Math.sin(Math.PI * clamp((now - wallSince(w)) / (WALL_MS * turbo * .7))) : 0;
	};
	const labelStyle = (v: number) => ({
		fontFamily: GAME_FONT, fontWeight: GAME_FONT_WEIGHT, fontSize: S * (v >= 10 ? .22 : .26),
		fill: 0xfff6e2, stroke: { color: 0x2a120a, width: S * .045 },
	});
</script>

<BoardContainer>
	{#if lockAlpha > 0}
		{#each gates as gate (gate.reel)}
			<Container alpha={lockAlpha * gate.a} eventMode="none">
				<Sprite key="bloomGlow" anchor={{ x: .5, y: .72 }} x={cx(gate.reel)} y={BOARD_H * .98} width={S * 1.25} height={BOARD_H * 1.35}
					tint={0xffb648} alpha={.4 * gate.glow} blendMode="add" />
				<Sprite key="vkLane" anchor={{ x: .5, y: 0 }} x={cx(gate.reel)} y={gate.y} width={S * 1.35} height={S * 5.7} />
			</Container>
		{/each}
	{/if}

	{#each stickyCells as cell (`${cell.reel},${cell.row}`)}
		{#if needsStickyWildOverlay(cell)}
			<Sprite key={wildKey} anchor={0.5} x={cx(cell.reel)} y={cy(cell.row)} width={S * 0.9} height={S * 0.9} />
		{/if}
	{/each}
	<Graphics eventMode="none" draw={(g) => { g.clear(); drawSticky(g); }} />
	<Container label="spear" eventMode="none">
		{#each cellFlash as f, i (i)}
			<Sprite key="fxGlow" anchor={0.5} x={f.x} y={f.y} width={f.w * 1.2} height={f.w * .8} tint={0xffc864} alpha={f.a} blendMode="add" />
		{/each}
		{#if spearAlpha > 0}
			<Graphics draw={(g) => { g.clear(); drawSpears(g); }} />
		{/if}
		<Container>
			{#each trails as f (f.key)}
				<Cel key2="vkTrail" frame={f.frame} x={f.x} y={f.y} width={S * 1.7} />
			{/each}
		</Container>
		<Container>
			{#each flying as f (f.row)}
				<SpearSprite x={f.x} y={f.y} length={SPEAR} shown={f.shown} rotation={f.turn} alpha={f.a} />
			{/each}
			{#each throws as f (f.row)}
				<SpearSprite x={f.x} y={f.y} length={S * 1.9} rotation={f.angle} alpha={f.a} />
			{/each}
		</Container>
		<Container>
			{#each hits as h (h.row)}
				<Cel key2="vkImpact" frame={h.frame} x={h.x} y={h.y} width={S * 1.55} />
			{/each}
		</Container>
	</Container>

	<!-- layers of their own: whatever mounts late in one of them still stays under the next -->
	<Container label="shield dust" eventMode="none">
		{#each slams as f (f.key)}
			<Cel key2="vkSlam" frame={f.frame} x={f.x} y={f.y} width={S * 1.02} />
		{/each}
	</Container>
	<Container label="shields">
		{#each settled as p (p.key)}
			{@const t = landed(p.key)}
			{@const squash = t >= 0 && t < 1 ? Math.sin(Math.PI * clamp(t * 1.6)) * .16 : 0}
			<Container x={shieldAt(p.cell).x} y={shieldAt(p.cell).y} scale={1 + squash + .14 * wallPulse(p.cell)}>
				<Sprite key={potionArt(p.value)} anchor={0.5} width={SHIELD} height={SHIELD} />
				<Text anchor={0.5} text={`${p.shown}×`} style={labelStyle(p.shown)} />
			</Container>
		{/each}
	</Container>
	<Container label="clasps" eventMode="none">
		{#each clasps as c (c.key)}
			<Sprite key="vkLink" anchor={0.5} x={c.x} y={c.y} width={S * .66 * c.grow} height={S * .254 * c.grow} alpha={c.a} />
			<Cel key2="vkLock" frame={c.frame} x={c.x} y={c.y} width={S * 1.1} blendMode="add" />
		{/each}
	</Container>
	{#each wallPlates as { w, t } (`${w.row}:${w.from}-${w.to}`)}
		{#if t > .5 && t < 4}
			<Container x={(cx(w.from) + cx(w.to)) / 2} y={cy(w.row) - S * .2 - S * .08 * easeOut(clamp((t - .5) / .4))} alpha={clamp((t - .5) * 6) * (1 - clamp((t - 3) / 1))} eventMode="none">
				<Text anchor={0.5} text="SHIELD WALL" style={{ fontFamily: GAME_FONT, fontWeight: GAME_FONT_WEIGHT, fontSize: S * .2, letterSpacing: 2, fill: 0xffe3a1, stroke: { color: 0x2a120a, width: S * .04 } }} />
			</Container>
		{/if}
	{/each}
	{#each falling as f (f.key)}
		<Sprite key={potionArt(f.value)} anchor={0.5} x={f.x} y={f.y} width={SHIELD * f.size * Math.max(.12, f.turn)} height={SHIELD * f.size} alpha={clamp(f.t * 8)} />
	{/each}
</BoardContainer>
