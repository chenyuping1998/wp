<script lang="ts">
	// HOT LAP board features (2026-12-22 math), drawn over the reels from game/bloomBoard.svelte.ts:
	//   Red Light Respin   a red-lit lane drops over each held reel while the others spin again; the five lamps on the
	//                      frame's crest light one by one (CrestLamps.svelte)
	//   Roxy               two tyre tracks burn up a reel (each cell turns WILD as the fire reaches it); in her free
	//                      spins sticky Wilds keep a scorched corner frame and send a trail into a neighbour
	//   Full Burn          a reel of five WILDS catches fire once and keeps its 2x / 3x plate
	//   Jade               nitro bottles are thrown onto cells and vent; the bottle stays with its multiplier.
	//                      Overheat: a cell reaching 10x jets 2x into a neighbour
	// Painted props and cels: design/build_hotlap_fx.py. Short, then still: nothing loops while idle.
	import { onDestroy, onMount } from 'svelte';
	import { Container, Graphics, Sprite, Text } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import SkillImpact from './SkillImpact.svelte';
	import { impactDuration, POTION_FALL_MS } from '../game/skillTiming';

	import { SYMBOL_SIZE, BOARD_DIMENSIONS } from '../game/constants';
	import { getSymbolX } from '../game/utils';
	import { GAME_FONT, GAME_FONT_WEIGHT } from '../game/fonts';
	import { bloomBoard, needsStickyWildOverlay, parseKey, potionArt, type CastPoint, type Cell, SEED_FLIGHT_MS, VINE_CELL_MS, SPREAD_MS, FULL_BURN_MS, SPILL_MS } from '../game/bloomBoard.svelte';
	import { stateGame } from '../game/stateGame.svelte';
	import { getContext } from '../game/context';
	import BoardContainer from './BoardContainer.svelte';
	import Cel from './Cel.svelte';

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
		const k = bloomBoard.skillScale;
		for (const hit of Object.values(bloomBoard.impacts)) t = Math.max(t, hit.at + impactDuration(k));
		for (const v of bloomBoard.vines) t = Math.max(t, v.at + v.cells.length * VINE_CELL_MS * k + 760);
		if (bloomBoard.vineFadeAt) t = Math.max(t, bloomBoard.vineFadeAt + 600);
		for (const s of bloomBoard.spreads) t = Math.max(t, s.at + SPREAD_MS + 700);
		for (const at of Object.values(bloomBoard.stickyAt)) t = Math.max(t, at + 600);
		for (const f of bloomBoard.falls) t = Math.max(t, f.at + POTION_FALL_MS + 600);
		for (const at of Object.values(bloomBoard.burnedAt)) t = Math.max(t, at + FULL_BURN_MS + 200);
		for (const s of bloomBoard.spills) t = Math.max(t, s.at + SPILL_MS + 500);
		if (bloomBoard.locked.length) t = Math.max(t, (bloomBoard.lockFadeAt || Infinity) + 700, bloomBoard.lockedAt + 400);
		return t;
	};
	const tick = (t: number) => {
		now = t;
		if (Object.keys(bloomBoard.impacts).length) bloomBoard.impactTime = t;
		raf = t < busyUntil() ? requestAnimationFrame(tick) : 0;
	};
	$effect(() => {
		// any change to the layer's state wakes the clock
		void bloomBoard.vines;
		void Object.keys(bloomBoard.impacts).length;
		void bloomBoard.vineFadeAt;
		void bloomBoard.spreads;
		void bloomBoard.falls.length;
		void bloomBoard.spills;
		void Object.keys(bloomBoard.burnedAt).length;
		void bloomBoard.locked;
		void bloomBoard.lockFadeAt;
		void Object.keys(bloomBoard.stickyAt).length;
		if (!raf) raf = requestAnimationFrame(tick);
	});
	onDestroy(() => cancelAnimationFrame(raf));

	const turbo = $derived(bloomBoard.skillScale);

	const toBoard = (p: CastPoint) => {
		const b = context.stateGameDerived.boardLayout();
		return { x: (p.x - b.x) / b.scale + b.pivot.x, y: (p.y - b.y) / b.scale + b.pivot.y };
	};
	// Throw over Jade's goggles even when a bottle is heading for the bottom
	// row. Both parabolas share a horizontal tangent at the crest. The nose,
	// plume and trailing vapour all follow the same path and landing time.
	function arc(from: CastPoint, to: CastPoint, t: number) {
		const dx=from.x-to.x;
		const x=from.x-dx*t;
		if (from.x <= S*(BOARD_DIMENSIONS.x+1) || dx <= S)
			return {x, y:from.y+(to.y-from.y)*t-S*1.2*t*(1-t)};
		const peak=Math.min(.48,2.06*S/dx);
		const top=Math.min(from.y,to.y,S*(.03+.044*to.x/S));
		const q = t < peak ? (peak-t)/peak : (t-peak)/(1-peak);
		return {x,y:top+((t<peak ? from.y : to.y)-top)*q*q};
	}
	const BOARD_H = S * BOARD_DIMENSIONS.y;

	// ---- fire: painted flame cels standing on (x, y); `life` 0..1 rises quickly, holds, burns down -----------------
	type Fire = { x: number; y: number; h: number; frame: number; alpha: number; flip: boolean };
	const fire = (x: number, y: number, h: number, seed: number, life: number): Fire => ({
		x, y, flip: Math.floor(seed) % 2 === 1,
		h: h * (.45 + .55 * easeOut(clamp(life * 4))) * (1 - .45 * clamp((life - .55) / .45)),
		frame: (Math.floor(now / 62) + Math.floor(seed * 5)) % 16,
		alpha: clamp(life * 9) * (1 - clamp((life - .6) / .4) ** 1.6),
	});
	const track = (x: number, y: number, angle: number, alpha: number, grown: number) => ({ x, y, angle, alpha, grown });

	// the wheels: two embers race from her hand along the ground, under the reel, and bite at its foot
	const seedFlights = $derived(bloomBoard.vines.flatMap((vine) => {
		if (!vine.from || !vine.cells.length || reduced) return [];
		const t = (now - vine.from.at) / (vine.at - vine.from.at);
		if (t < 0 || t > 1.35) return [];
		const from = toBoard(vine.from);
		return [{ reel: vine.reel, from, to: { x: cx(vine.reel), y: cy(vine.cells[0].row) + S * .5 }, t }];
	}));
	const drift = (from: CastPoint, to: CastPoint, t: number) => {
		// drops to the ground first, then slides across: a quadratic with its control under the hand
		const u = 1 - t, qx = from.x + (to.x - from.x) * .12, qy = Math.max(from.y, to.y) + S * .3;
		return { x: u * u * from.x + 2 * u * t * qx + t * t * to.x, y: u * u * from.y + 2 * u * t * qy + t * t * to.y };
	};
	function drawDrift(g: PixiGraphics) {
		for (const f of seedFlights) {
			const head = Math.min(1, f.t), tail = Math.max(0, f.t - .34);
			for (const side of [-1, 1]) {
				for (let i = 0; i < 9; i++) {
					const a = tail + (head - tail) * i / 9, b = tail + (head - tail) * (i + 1) / 9;
					if (b <= a) continue;
					const p = drift(f.from, f.to, a), q = drift(f.from, f.to, b);
					const o = side * S * .23;
					g.moveTo(p.x + o * a, p.y).lineTo(q.x + o * b, q.y)
						.stroke({ color: i > 6 ? 0xffe2a0 : 0xff6a1c, width: S * (.015 + .055 * (i / 9)), alpha: (.15 + .8 * i / 9) * clamp((1.35 - f.t) * 4), cap: 'round' });
				}
			}
		}
	}
	// Carry the ignition source all the way to the two tyre marks. Use the
	// same tangent and time as the ground streaks, even on a turbo spin.
	const ignition = $derived(seedFlights.map(f => {
		const t = Math.min(1,f.t), p = drift(f.from,f.to,t);
		const q = drift(f.from,f.to,t-.025);
		return {...p, t:f.t, angle:Math.atan2(p.y-q.y,p.x-q.x)};
	}));

	// ---- Roxy: burn trails (base game) and their spread (free spins) -------------------------------------
	const vineAlpha = $derived(bloomBoard.vineFadeAt ? 1 - clamp((now - bloomBoard.vineFadeAt) / 550) : 1);
	// rubber laid cell by cell, sinking back once the Wild it left is readable; the strip is revealed from the foot by its mask, not stretched
	const rubber = $derived([
		...bloomBoard.vines.flatMap((v) => v.cells.map((c, n) =>
			track(cx(c.reel), cy(c.row) + S / 2, 0, 1 - .7 * clamp(((now - v.at) / (VINE_CELL_MS * turbo) - n - 1.4) / 2), clamp((now - v.at) / (VINE_CELL_MS * turbo) - n)))),
		...bloomBoard.spreads.map((s) => {
			const t = (now - s.at) / (SPREAD_MS * turbo);
			return track(cx(s.from.reel), cy(s.from.row), Math.atan2(s.to.reel - s.from.reel, s.from.row - s.to.row), 1 - clamp((t - 1.3) / 1), easeOut(clamp(t)));
		}),
	].filter((r) => r.grown > 0 && r.alpha > 0));
	const trailFire = $derived.by(() => {
		const out: Fire[] = [];
		if (reduced) return out;
		for (const s of bloomBoard.spreads) {
			const dx = cx(s.to.reel) - cx(s.from.reel), dy = cy(s.to.row) - cy(s.from.row);
			for (let i = 0; i < 7; i++) {
				const a = i / 6, life = (now - s.at - a * SPREAD_MS * turbo) / 560;
				if (life > 0 && life < 1) out.push(fire(cx(s.from.reel) + dx * a + (i % 2 ? 1 : -1) * S * .14, cy(s.from.row) + dy * a + S * .3, S * .6, i, life));
			}
		}
		return out.sort((a, b) => a.y - b.y);
	});
	// the trail itself: one twin column of fire per cell (hl_burnout, its two feet .305 of the cel apart, on the two
	// tyre tracks), lit in turn from the foot of the reel; the lower cell burns in front of the one above it
	const BURNOUT_MS = 640, BURNOUT_W = S * .44 / .305;
	const burnouts = $derived(reduced ? [] : bloomBoard.vines.flatMap((v) => v.cells.map((c, n) => ({
		id: `${c.reel},${c.row}`, x: cx(c.reel), y: cy(c.row) + S * .5, flip: n % 2 === 1,
		frame: Math.floor((now - v.at - n * VINE_CELL_MS * turbo) / (BURNOUT_MS * (.5 + .5 * turbo)) * 16),
	}))).filter((b) => b.frame >= 0 && b.frame < 16).sort((a, b) => a.y - b.y));
	// tyre smoke rolls off the last cell of a finished trail
	const smoke = $derived(reduced ? [] : bloomBoard.vines.filter((v) => v.cells.length).map((v) => {
		const top = v.cells[v.cells.length - 1];
		return { x: cx(top.reel), y: cy(top.row) - S * .1, frame: Math.floor((now - v.at - (v.cells.length - .4) * VINE_CELL_MS * turbo) / 46) };
	}).filter((p) => p.frame >= 0 && p.frame < 16));
	const vineFlashes = $derived.by(() => {
		const out: { x: number; y: number; a: number; s: number }[] = [];
		if (reduced) return out;
		for (const v of bloomBoard.vines)
			v.cells.forEach((cell, n) => {
				const since = now - (v.at + (n + 1) * VINE_CELL_MS * turbo);
				if (since < 0 || since > 420) return;
				const t = since / 420;
				out.push({ x: cx(cell.reel), y: cy(cell.row), a: 0.74 * (1 - t) ** 2, s: S * (0.9 + 0.4 * easeOut(t)) });
			});
		return out;
	});

	// ---- sticky Wilds: a scorched edge, hot when they lock and dull once settled -------------------------
	const stickyCells = $derived(bloomBoard.sticky.map(parseKey));
	const wildKey = $derived(stateGame.hostess === 'jade' ? 'gbWJade' : 'gbW');
	// the burnt edge snaps in from outside the cell, glowing, then only smoulders
	const scorches = $derived(stickyCells.map((cell) => {
		const at = bloomBoard.stickyAt[`${cell.reel},${cell.row}`], t = at ? clamp((now - at) / 460) : 1;
		return { id: `${cell.reel},${cell.row}`, x: cx(cell.reel), y: cy(cell.row), size: S * (1.3 - .33 * backOut(t)), alpha: clamp(t * 4), hot: 1 - t };
	}));

	// ---- Full Burn ----------------------------------------------------------------------------------------
	const burns = $derived(Object.entries(bloomBoard.burned).map(([reel, value]) => ({
		reel: Number(reel), value, t: (now - (bloomBoard.burnedAt[Number(reel)] ?? 0)) / FULL_BURN_MS,
	})).filter((b) => b.t > 0));
	function drawBurns(g: PixiGraphics) {
		for (const b of burns) {
			const x = cx(b.reel), h = BOARD_H * easeOut(clamp(b.t * 2.2)), w = S * .485;
			// the settled look: one hot edge each side of the reel
			for (const side of [-1, 1]) {
				g.moveTo(x + side * w, BOARD_H - 3).lineTo(x + side * w, BOARD_H - h + 3).stroke({ color: 0xff5a14, width: S * .04, alpha: .85 });
				g.moveTo(x + side * w, BOARD_H - 3).lineTo(x + side * w, BOARD_H - h + 3).stroke({ color: 0xffdf9a, width: S * .013, alpha: .95 });
			}
		}
	}
	const burnFire = $derived.by(() => {
		const out: Fire[] = [];
		if (reduced) return out;
		for (const b of burns) for (let i = 0; i < 16; i++) {
			const up = Math.floor(i / 2) / 8, life = (b.t - up * .38) / .78;
			if (life > 0 && life < 1) out.push(fire(cx(b.reel) + (i % 2 ? 1 : -1) * S * (.34 - .1 * (i % 3)), BOARD_H * (1 - up), S * (.95 + .16 * (i % 4)), i * 1.7, life));
		}
		return out.sort((a, b) => a.y - b.y);
	});

	// ---- Red Light Respin ---------------------------------------------------------------------------------
	const lockAlpha = $derived.by(() => {
		if (!bloomBoard.locked.length) return 0;
		const into = clamp((now - bloomBoard.lockedAt) / 220);
		const out = bloomBoard.lockFadeAt ? 1 - clamp((now - bloomBoard.lockFadeAt) / 450) : 1;
		return into * out;
	});
	const laneDrop = (index: number) => reduced ? 1 : easeOut(clamp((now - bloomBoard.lockedAt - index * 70) / 260));

	// ---- Jade: bottles, vents, overheat --------------------------------------------------------------------
	const POTION_W = S * 0.72; // square texture, the bottle fills a third of its width
	const potionAt = (cell: Cell) => ({ x: cx(cell.reel) + S * 0.31, y: cy(cell.row) + S * 0.12 });
	const settled = $derived(Object.entries(bloomBoard.potions).map(([key, value]) => ({ cell: parseKey(key), value, key })));
	const falling = $derived.by(() =>
		bloomBoard.falls.map((f) => {
			const cell = parseKey(f.key), to = potionAt(cell);
			const origin = !reduced ? f.from : undefined;
			const from = origin ? toBoard(origin) : { x: to.x + S * .6, y: to.y - S * 1.9 };
			const t = (now - f.at) / (POTION_FALL_MS * turbo);
			const p = arc(from, to, t), q = arc(from, to, Math.min(1, t + .03));
			return { value: f.value, t, at: f.at, from, to, p, angle: Math.atan2(q.y - p.y, q.x - p.x) };
		}).filter((f) => f.t >= 0 && f.t < 1),
	);
	function drawExhaust(g: PixiGraphics) {
		for (const f of falling) {
			const ux = Math.cos(f.angle), uy = Math.sin(f.angle), L = S * (.35 + .5 * f.t) * (1 + .12 * Math.sin(now / 23));
			for (const [color, k, a] of [[0x1b6fd0, 1, .55], [0x62c8ff, .66, .75], [0xf0fbff, .34, .95]] as const) {
				const w = S * .1 * k;
				g.moveTo(f.p.x - uy * w, f.p.y + ux * w).lineTo(f.p.x - ux * L * k - 0, f.p.y - uy * L * k).lineTo(f.p.x + uy * w, f.p.y - ux * w).closePath().fill({ color, alpha: a });
			}
		}
	}
	// on landing the valve opens: two flat jets left and right, frost hanging at their ends
	const vents = $derived(bloomBoard.falls
		.map((f) => ({ id: f.at, at: potionAt(parseKey(f.key)), t: (now - f.at - POTION_FALL_MS * turbo) / 560, big: f.value >= 5 }))
		.filter((s) => s.t >= 0 && s.t < 1 && !reduced));
	function jet(g: PixiGraphics, x: number, y: number, angle: number, length: number, t: number) {
		const ux = Math.cos(angle), uy = Math.sin(angle), front = length * easeOut(t), back = length * easeOut(clamp(t * 1.6 - .55));
		for (const [color, k, a] of [[0x2f8fe0, 1, .4], [0x9fe2ff, .55, .7], [0xffffff, .22, .9]] as const) {
			const w = S * .16 * k;
			g.moveTo(x + ux * back, y + uy * back)
				.quadraticCurveTo(x + ux * front * .7 - uy * w, y + uy * front * .7 + ux * w, x + ux * front, y + uy * front)
				.quadraticCurveTo(x + ux * front * .7 + uy * w, y + uy * front * .7 - ux * w, x + ux * back, y + uy * back)
				.closePath().fill({ color, alpha: a * (1 - t) ** .7 });
		}
	}
	const strikes = $derived(reduced ? [] : Object.entries(bloomBoard.impacts).flatMap(([id, hit]) => {
		const t = (now-hit.at)/impactDuration(turbo);
		if (t < 0 || t >= 1) return [];
		const cell = parseKey(id);
		const point = hit.nitro ? potionAt(cell) : { x: cx(cell.reel), y: cy(cell.row) };
		return [{ id, ...hit, ...point, t }];
	}));

	// Overheat: the valve of the cell that reached 10x blows, under the bottles so their numbers stay readable
	const OVERHEAT_MS = 720;
	const blows = $derived(reduced ? [] : bloomBoard.spills.map((s) => ({ ...potionAt(s.from), frame: Math.floor((now - s.at) / (OVERHEAT_MS * (.5 + .5 * turbo)) * 16) }))
		.filter((b) => b.frame >= 0 && b.frame < 16));
	function drawVents(g: PixiGraphics) {
		// Valve jets at the bottle neck. Keep the centre clear for the value.
		for(const v of vents) {
			for(const side of [-1,1])
				jet(g,v.at.x,v.at.y-POTION_W*.33,side>0 ? -.17 : Math.PI+.17,
					S*(v.big ? 1.05 : .73),Math.min(1,v.t*1.28));
		}
		for (const s of bloomBoard.spills) {
			const t = (now - s.at) / (SPILL_MS * turbo * 1.5);
			if (t < 0 || t >= 1 || reduced) continue;
			const a = potionAt(s.from), b = potionAt(s.to);
			jet(g, a.x, a.y, Math.atan2(b.y - a.y, b.x - a.x), Math.hypot(b.x - a.x, b.y - a.y) * 1.1, t);
		}
	}
	const label = (v: number) => `${v}×`;
	const labelStyle = (v: number) => ({
		fontFamily: GAME_FONT, fontWeight: GAME_FONT_WEIGHT, fontSize: S * (v >= 10 ? 0.15 : 0.19),
		fill: 0xffffff, stroke: { color: 0x0b2747, width: S * 0.035 },
	});
	const frostAt = (key: string) => {
		const hit = bloomBoard.impacts[key];
		if (!hit || reduced) return 0;
		const t = clamp((now - hit.at) / impactDuration(turbo));
		return Math.sin(Math.PI * Math.min(1, t / .72)) ** 2;
	};
</script>

<BoardContainer>
	{#if lockAlpha > 0}
		{#each bloomBoard.locked as reel, index (reel)}
			<Container alpha={lockAlpha} eventMode="none">
				<Sprite key="bloomGlow" anchor={{ x: .5, y: .3 }} x={cx(reel)} y={S * .1} width={S * 1.5} height={BOARD_H * 1.25}
					tint={0xff2a1f} alpha={.3} blendMode="add" />
				<Sprite key="hlLane" anchor={{ x: .5, y: 0 }} x={cx(reel)} y={-S * .5 * (1 - laneDrop(index))} width={S * 1.03} height={BOARD_H} />
			</Container>
		{/each}
	{/if}

	{#if vineAlpha > 0}
		<Container alpha={vineAlpha} eventMode="none">
			{#each rubber as r, i (i)}
				<Container x={r.x} y={r.y} rotation={r.angle} alpha={r.alpha}>
					<Sprite key="hlTrack" anchor={{ x: .5, y: 1 }} width={S} height={S} />
					<Graphics isMask draw={(g) => { g.clear(); g.rect(-S / 2, -S * r.grown, S, S * r.grown).fill(0xffffff); }} />
				</Container>
			{/each}
			{#each vineFlashes as f, i (i)}
				<Sprite key="fxGlow" anchor={0.5} x={f.x} y={f.y} width={f.s} height={f.s} tint={0xffa24a} alpha={f.a} blendMode="add" />
			{/each}
		</Container>
	{/if}

	{#each stickyCells as cell (`${cell.reel},${cell.row}`)}
		{#if needsStickyWildOverlay(cell)}
			<Sprite key={wildKey} anchor={0.5} x={cx(cell.reel)} y={cy(cell.row)} width={S * 0.9} height={S * 0.9} />
		{/if}
	{/each}
	{#each scorches as s (s.id)}
		<Sprite key="hlScorch" anchor={0.5} x={s.x} y={s.y} width={s.size} height={s.size} alpha={s.alpha} />
		{#if s.hot > .02}
			<Sprite key="hlScorch" anchor={0.5} x={s.x} y={s.y} width={s.size} height={s.size} tint={0xffb060} alpha={s.hot} blendMode="add" />
		{/if}
	{/each}
	<Graphics eventMode="none" draw={(g) => { g.clear(); drawDrift(g); drawBurns(g); }} />
	{#each ignition as f}
		{@const intensity = clamp(f.t*6)*clamp((1.35-f.t)*3)}
		<Sprite key="fxGlow" x={f.x} y={f.y} anchor={.5} width={S*1.68} height={S*.86}
			alpha={intensity*.83} tint={0xff6312} blendMode="add"/>
		{#each [-1,1] as side}
			<Cel key2="hlIgnition" x={f.x+side*S*.23*Math.min(1,f.t)} y={f.y}
				frame={Math.floor(f.t*14)%16} width={S*(.52+f.t*.91)} height={S*.5}
				anchor={{x:.96,y:.5}} rotation={f.angle} alpha={intensity} blendMode="add"/>
		{/each}
		<Cel key2="hlSparks" frame={f.t*11} x={f.x} y={f.y} width={S*1.54}
			rotation={f.angle+Math.PI} alpha={intensity} blendMode="add"/>
	{/each}
	{#each burnouts as b, i (i)}
		<Cel key2="hlBurnout" frame={b.frame} x={b.x} y={b.y} width={BURNOUT_W} alpha={1-.65*clamp((b.frame-4)/6)} anchor={{ x: .4955, y: .911 }} flip={b.flip} />
		{#if b.frame<11}
			<Cel key2="hlSparks" frame={b.frame*1.45} x={b.x} y={b.y-S*.49} width={S*1.48}
				rotation={b.flip ? -2.55 : -.54} alpha={.84} blendMode="add"/>
			<Sprite key="hlLightTrail" x={b.x} y={b.y-S*.49} anchor={.5}
				width={S*(1+b.frame*.08)} height={S*.22} tint={0xffbb52}
				alpha={Math.sin(Math.PI*b.frame/11)} blendMode="add"/>
		{/if}
	{/each}
	{#each trailFire as f, i (i)}
		<Cel key2="hlFlame" frame={f.frame} x={f.x} y={f.y} width={f.h * .9} height={f.h} anchor={{ x: .5, y: .955 }} flip={f.flip} alpha={f.alpha} />
	{/each}
	{#each smoke as p, i (i)}
		<Cel key2="hlSmoke" frame={p.frame} x={p.x} y={p.y} width={S * 1.15} tint={0xd9c7b6} alpha={.6} />
	{/each}
	{#each burnFire as f, i (i)}
		<Cel key2="hlFlame" frame={f.frame} x={f.x} y={f.y} width={f.h * .9} height={f.h} anchor={{ x: .5, y: .955 }} flip={f.flip} alpha={f.alpha} />
	{/each}

	{#each burns as b (b.reel)}
		{@const pop = reduced ? 1 : backOut(clamp((b.t - .25) / .35))}
		{#if b.t > .25}
			<Container x={cx(b.reel)} y={S * .24} scale={pop} eventMode="none">
				<!-- the blank panel sits low on the plate and leans 8 degrees -->
				<Sprite key="hlBurnPlate" anchor={{ x: .49, y: .66 }} width={S * 1.12} height={S * 1.12 * 192 / 400} />
				<Text anchor={0.5} rotation={-.14} text={label(b.value)} style={{ fontFamily: GAME_FONT, fontWeight: GAME_FONT_WEIGHT, fontSize: S * .24, fill: 0xffe2b0, stroke: { color: 0x1a0d05, width: S * .03 } }} />
			</Container>
		{/if}
	{/each}

	<Graphics eventMode="none" draw={(g) => { g.clear(); drawExhaust(g); }} />
	{#if !reduced}
		{#each falling as f (f.at)}
			{@const strength=clamp(f.t*6)}
			<Cel key2="hlCoolant" x={f.p.x} y={f.p.y} frame={f.t*15}
				anchor={{x:.97,y:.5}} width={S*(.7+1.18*f.t)} height={S*.61}
				rotation={f.angle} alpha={strength*.95} blendMode="add" />
			{#each [1,2,3,4] as i}
				{@const t = f.t - i*.049}
				{#if t>0}
					{@const p = arc(f.from,f.to,t)}
					<Sprite key="fxGlow" x={p.x} y={p.y} anchor={.5} tint={0x32cfff}
						width={S*.91} height={S*.48} rotation={f.angle} alpha={(1-i*.18)*strength} blendMode="add" />
				{/if}
			{/each}
		{/each}
	{/if}
	<Container label="Impact" eventMode="none">
		{#each strikes as hit (hit.id)}
			<SkillImpact {...hit} size={S} />
		{/each}
	</Container>
	<!-- always mounted: pixi-svelte appends late children on top, and this has to stay under the bottles -->
	<Container label="Overheat">
		{#each vents as v (v.id)}
			<Sprite key="fxGlow" anchor={.5} x={v.at.x} y={v.at.y-POTION_W*.28}
				width={S*(v.big?2.32:1.78)} height={S*1.18} tint={0x39beff} alpha={(1-v.t)**1.8} blendMode="add" />
			{#each [-1,1] as side}
				<Cel key2="hlSmoke" x={v.at.x+S*side*.53*easeOut(v.t)} y={v.at.y-S*(.21+.4*v.t)}
					width={S*(.45+.55*v.t)} frame={v.t*15} flip={side<0}
					alpha={Math.sin(v.t*Math.PI)*.58} tint={0x97ebff} blendMode="add" />
			{/each}
		{/each}
		{#each blows as b, i (i)}
			<Cel key2="hlOverheat" frame={b.frame} x={b.x} y={b.y} width={S * 1.9} alpha={.95} />
		{/each}
	</Container>
	<!-- Keep valve spray behind the multiplier even when the second bottle lands. -->
	<Container>
		{#each vents as v (v.id)}
			<Cel key2="hlNitro" frame={Math.floor(v.t * 15)} x={v.at.x} y={v.at.y - POTION_W * .36} width={S * (v.big ? 1.9 : 1.4)} />
		{/each}
		<Graphics eventMode="none" draw={(g) => { g.clear(); drawVents(g); }} />
	</Container>
	{#each settled as p (p.key)}
		{@const pop = frostAt(p.key)}
		<Container x={potionAt(p.cell).x - S*.095*pop} y={potionAt(p.cell).y - S*.105*pop} scale={1 + .34 * pop}>
			<Sprite key={potionArt(p.value)} anchor={0.5} width={POTION_W} height={POTION_W} />
			<Text anchor={0.5} y={POTION_W * 0.1} scale={1 + .23 * pop} text={label(p.value)} style={labelStyle(p.value)} />
		</Container>
	{/each}
	{#each falling as f (f.at)}
		<Sprite key={potionArt(f.value)} anchor={0.5} x={f.p.x} y={f.p.y} rotation={(f.angle + Math.PI / 2) * (1 - f.t ** 3)}
			width={POTION_W * (1 + .53*Math.sin(Math.PI*f.t))} height={POTION_W * (1 + .53*Math.sin(Math.PI*f.t))} alpha={clamp(f.t * 7)} />
	{/each}
</BoardContainer>
