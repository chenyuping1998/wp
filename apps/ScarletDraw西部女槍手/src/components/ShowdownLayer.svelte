<script lang="ts">
	// Scarlet Draw board features (2027-01-01 math), drawn over the reels from game/bloomBoard.svelte.ts:
	//   High Noon Respin  a shaft of low sun stands on each held reel inside a strap harness, while the others spin again
	//   Hired Gun         bounty posters drop and are nailed down, then the heroine lands on a cell as a Wild
	//   Bounty collect    a tracer from her gun hits each poster, it tears off and flies to a heroine, and the tally
	//                     plate adds the faces up and multiplies them one step at a time, each step in its own way:
	//                     the heroines' cells fire on it, the quick draw whips across it, the cylinder turns behind it;
	//                     the last stamp is the heavy one, and the pay then drops into the WIN at the foot
	//   Second Shot       Delilah's held cells sit in a rope frame, above the reels that spin again
	// Cause before effect, one move each, then still — nothing here loops while idle.
	import { onDestroy, onMount } from 'svelte';
	import { Container, Sprite, Text } from 'pixi-svelte';
	import { bookEventAmountToCurrencyString } from 'utils-shared/amount';

	import { SYMBOL_SIZE, BOARD_DIMENSIONS, BOARD_SIZES } from '../game/constants';
	import { getSymbolX, posterArt } from '../game/utils';
	import { GAME_FONT, GAME_FONT_WEIGHT } from '../game/fonts';
	import {
		bloomBoard, needsHeldOverlay, type CastPoint, type Cell,
		ARRIVE_MS, NAIL_DROP_MS, TALLY_FADE_MS, TEAR_MS, LANE_DROP_MS,
	} from '../game/bloomBoard.svelte';
	import { stateGame } from '../game/stateGame.svelte';
	import { getContext } from '../game/context';
	import { payFall, winFoot } from '../game/winFoot';
	import BoardContainer from './BoardContainer.svelte';
	import Cel from './Cel.svelte';
	import Debris from './Debris.svelte';
	import NoonLane from './NoonLane.svelte';
	import PosterValue from './PosterValue.svelte';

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
	const ART = S * 0.88;
	// padded row r is centred at (r - 0.5) * S (same as the reels and the win lines)
	const cx = (reel: number) => getSymbolX(reel);
	const cy = (row: number) => row * S - S / 2;
	const centre = (c: Cell) => ({ x: cx(c.reel), y: cy(c.row) });
	const clamp = (v: number) => Math.max(0, Math.min(1, v));
	const easeOut = (t: number) => 1 - (1 - clamp(t)) ** 3;
	const easeIn = (t: number) => clamp(t) ** 2;

	// one clock, running only while something on the layer is still moving
	let now = $state(performance.now());
	let raf = 0;
	const busy = () =>
		bloomBoard.spot !== null || bloomBoard.nails.length > 0 || bloomBoard.arrival !== null || bloomBoard.collect !== null ||
		now < bloomBoard.heldAt + 400 ||
		(bloomBoard.locked.length > 0 && (now < bloomBoard.lockedAt + 2200 || (bloomBoard.lockFadeAt > 0 && now < bloomBoard.lockFadeAt + 650)));
	const tick = (t: number) => {
		now = t;
		raf = busy() ? requestAnimationFrame(tick) : 0;
	};
	$effect(() => {
		// any change to the layer's state wakes the clock
		void bloomBoard.nails;
		void bloomBoard.spot;
		void bloomBoard.arrival;
		void bloomBoard.collect;
		void bloomBoard.held;
		void bloomBoard.locked;
		void bloomBoard.lockFadeAt;
		if (!raf) raf = requestAnimationFrame(tick);
	});
	onDestroy(() => cancelAnimationFrame(raf));

	const toBoard = (p: CastPoint) => {
		const b = context.stateGameDerived.boardLayout();
		return { x: (p.x - b.x) / b.scale + b.pivot.x, y: (p.y - b.y) / b.scale + b.pivot.y };
	};
	const arc = (from: CastPoint, to: CastPoint, t: number, height: number) => ({
		x: from.x + (to.x - from.x) * t,
		y: from.y + (to.y - from.y) * t - height * 4 * t * (1 - t),
	});

	// ---- High Noon Respin: the held reels ----------------------------------------------------------------
	const H = S * BOARD_DIMENSIONS.y;
	const lockAlpha = $derived.by(() => {
		if (!bloomBoard.locked.length) return 0;
		const out = bloomBoard.lockFadeAt ? 1 - clamp((now - bloomBoard.lockFadeAt) / 600) : 1;
		return easeOut((now - bloomBoard.lockedAt) / 320) * out;
	});
	// the strap harness drops over the reel and stops with a small bounce
	const laneDrop = $derived.by(() => {
		if (reduced) return 0;
		const u = (now - bloomBoard.lockedAt) / LANE_DROP_MS;
		return u >= 1 ? 0.018 * Math.cos((u - 1) * 9) * Math.exp(-(u - 1) * 4) : -(1 - easeOut(u)) * 0.9;
	});

	// what hangs from it goes on swinging after it has stopped
	const laneSwing = $derived.by(() => {
		const t = now - bloomBoard.lockedAt - LANE_DROP_MS;
		return reduced || t < 0 ? 0 : 0.13 * Math.exp(-t / 480) * Math.sin(t / 88);
	});

	// ---- Hired Gun ----------------------------------------------------------------------------------------
	const falling = $derived(bloomBoard.nails
		.map((n) => ({ ...n, t: (now - n.at) / (NAIL_DROP_MS * n.k) }))
		.filter((n) => n.t >= 0 && n.t < 1));
	const wildKey = $derived(stateGame.hostess === 'delilah' ? 'gbWDelilah' : 'gbW');
	const arriving = $derived.by(() => {
		const a = bloomBoard.arrival;
		if (!a) return null;
		const t = (now - a.at) / (ARRIVE_MS * a.k);
		return t >= 0 ? { ...centre(a.cell), t } : null;
	});

	// what she is about to shoot at: each poster lifts off the board in turn and hangs there, trembling a little, until
	// its bullet comes; the heroines they will go to warm up with the last of them
	const stirring = $derived.by(() => {
		const s = bloomBoard.spot;
		if (!s || reduced) return [];
		return s.posters.map((p) => {
			const age = now - p.at, hit = collect?.posters.find((q) => q.cell.reel === p.cell.reel && q.cell.row === p.cell.row)?.hitAt ?? Infinity;
			const up = easeOut(age / 170);
			return { ...p, show: age > 0 && now < hit, up, scale: 1 + 0.085 * up + 0.07 * Math.sin(Math.PI * clamp(age / 200)), r: 0.045 * Math.sin(age / 62) * Math.exp(-age / 260) + 0.008 * Math.sin(age / 48) * up };
		}).filter((p) => p.show);
	});
	const warming = $derived.by(() => {
		const s = bloomBoard.spot;
		if (!s || reduced) return 0;
		const t = now - s.at;
		return t <= 0 ? 0 : easeOut(t / 260) * (collect ? 1 - clamp((now - collect.sealAt) / 400) : 1);
	});

	// ---- Bounty collect -----------------------------------------------------------------------------------
	const collect = $derived(bloomBoard.collect);
	const gunAt = $derived(collect?.from ? toBoard(collect.from) : null);
	const shots = $derived.by(() => {
		if (!collect) return [];
		return collect.posters.map((p) => {
			const at = centre(p.cell);
			const to = centre(p.to);
			const tear = TEAR_MS * collect.k;
			const age = now - p.hitAt;
			const t = clamp((now - p.hitAt - tear) / (p.landAt - p.hitAt - tear));
			return {
				...p, at, from: gunAt ?? to,
				age: age / collect.k,
				flying: age >= 0 && now < p.landAt,
				t,
				pos: reduced ? at : arc(at, to, t * t * (3 - 2 * t), S * 0.5),
			};
		});
	});
	// a bullet's streak: the head reaches the poster after 50 ms, the tail follows
	const tracerAt = (s: { from: CastPoint; at: CastPoint; age: number }) => {
		const dx = s.at.x - s.from.x, dy = s.at.y - s.from.y, len = Math.hypot(dx, dy) || 1;
		const head = clamp(s.age / 50), tail = clamp((s.age - 30) / 90);
		return { x: s.from.x + dx * head, y: s.from.y + dy * head, angle: Math.atan2(dy, dx), width: Math.max(1, len * (head - tail)), alpha: 1 - tail };
	};
	// one flash per volley step is enough on the barrel: the newest shot owns it
	const lastShot = $derived(shots.reduce<(typeof shots)[number] | null>((best, s) => s.age >= 0 && s.age < 430 && (!best || s.age < best.age) ? s : best, null));
	// then one into the plate for every stamp: she is the one who multiplies
	const plateShot = $derived.by(() => {
		if (!collect || !gunAt || reduced) return null;
		const at = collect.steps.findLast((s) => now >= s.at)?.at ?? (!collect.steps.length && now >= collect.sealAt ? collect.sealAt : Infinity);
		const age = now - at;
		// the near end of the plate, under the brim: clear of the amount
		return age >= 0 && age < 560 ? { ...tracerAt({ from: gunAt, at: plateEnd, age }), age } : null;
	});
	const PLATE_W = S * 3.5;
	const PLATE_H = PLATE_W * 500 / 981;
	const PLATE_X = BOARD_SIZES.width / 2 + S * 0.03, PLATE_Y = BOARD_SIZES.height / 2;
	const plateEnd = { x: PLATE_X + PLATE_W * 0.45, y: PLATE_Y + PLATE_H * 0.02 };
	const plate = $derived.by(() => {
		if (!collect) return null;
		const caught = collect.posters.filter((p) => now >= p.landAt), first = collect.posters[0];
		// it is thrown down in time for the first poster, swinging a little from the throw
		const enterAt = Math.max(first.hitAt, first.landAt - 190), come = (now - enterAt) / 190;
		if (come < 0) return null;
		const sway = now - first.landAt;
		const face = caught.reduce((sum, p) => sum + p.value, 0);
		const step = collect.steps.findLast((s) => now >= s.at);
		const settled = !step && now >= collect.sealAt;
		const changedAt = step?.at ?? (settled ? collect.sealAt : caught.at(-1)?.landAt ?? first.landAt);
		const bump = now < changedAt ? 0 : clamp((now - changedAt) / (step || settled ? 260 : 150));
		return {
			text: face ? bookEventAmountToCurrencyString(step ? step.total : face) : ' ',
			drop: reduced || come >= 1 ? 0 : (1 - come) ** 2, sway: reduced || sway < 0 ? 0 : 0.055 * Math.exp(-sway / 210) * Math.sin(sway / 52),
			label: step?.label ?? 'BOUNTY',
			scale: 1 + (step?.final ? 0.2 : step || settled ? 0.14 : 0.06) * Math.sin(Math.PI * bump),
			step, age: step ? now - step.at : -1,
			alpha: clamp(come * 2.4) * (1 - clamp((now - collect.endAt) / (TALLY_FADE_MS * collect.k))),
		};
	});
	// the next factor comes down on the plate like a branding iron and is gone with the hit
	const STAMP_MS = 150;
	const stamp = $derived.by(() => {
		if (!collect || reduced) return null;
		const s = collect.steps.find((k) => now >= k.at - STAMP_MS && now < k.at + 420);
		if (!s) return null;
		const t = (now - s.at + STAMP_MS) / STAMP_MS;
		// the cylinder's own figure comes flying from the cylinder (Cylinder.svelte): here only what is left of the blow
		if (s.kind === 'cylinder' && t < 1) return null;
		return { text: `×${s.factor}`, final: s.final, scale: t < 1 ? 2.6 - 1.6 * t * t : 1 + 0.5 * easeOut((t - 1) / 2.8), alpha: t < 1 ? clamp(t * 2.5) : 1 - clamp((t - 1) / 2.4) };
	});
	// the amount off the plate, down to the WIN in the bar
	const pay = $derived.by(() => {
		if (!collect || now < collect.endAt || now > collect.paidAt + 60 || reduced) return null;
		const from = { x: PLATE_X, y: PLATE_Y + PLATE_H * 0.07 };
		const foot = toBoard(winFoot(context.stateLayoutDerived));
		const t = clamp((now - collect.endAt) / (collect.paidAt - collect.endAt));
		const u = payFall(t);
		return { x: from.x + (foot.x - from.x) * u, y: from.y + (foot.y - from.y) * u, scale: 1.12 - 0.5 * clamp(u), alpha: 1 - clamp((t - 0.9) / 0.1), fall: clamp(u) };
	});
	// a spent shell jumps out of her gun with every shot
	const shells = $derived(!gunAt || reduced ? [] : shots.filter((s) => s.age > 20 && s.age < 760).map((s, i) => {
		const t = s.age / 1000, k = (s.cell.reel * 5 + s.cell.row) % 7;
		return { key: `${s.cell.reel},${s.cell.row}`, x: gunAt.x + S * (0.35 + (1.1 + 0.16 * k) * t), y: gunAt.y - S * (4.2 + 0.3 * k) * t + S * 9 * t * t, r: t * (14 + 2 * k) + i, a: clamp((0.76 - t) * 6) };
	}));
	const fitFont = (text: string, base: number) => Math.min(base, (PLATE_W * 0.56) / (text.length * 0.58));

	// ---- Second Shot --------------------------------------------------------------------------------------
	const heldIn = $derived(easeOut((now - bloomBoard.heldAt) / 300));
</script>

<BoardContainer>
	<Container label="on the cells">
	{#if lockAlpha > 0}
		{#each bloomBoard.locked as reel (reel)}
			<Sprite key="bloomGlow" anchor={0.5} x={cx(reel)} y={H / 2} width={S * 1.5} height={H * 1.25}
				tint={0xff9a45} alpha={0.34 * lockAlpha} blendMode="add" />
			<NoonLane x={cx(reel)} y={H * laneDrop} cell={S} height={H} alpha={lockAlpha} swing={laneSwing} />
		{/each}
	{/if}

	{#each bloomBoard.held as h (`${h.cell.reel},${h.cell.row}`)}
		<Container {...centre(h.cell)}>
			{#if needsHeldOverlay(h)}
				<Sprite key={h.name === 'W' ? wildKey : 'gbS'} anchor={0.5} width={ART} height={ART} />
			{/if}
			<!-- the rope frame is thrown round the cell and pulled tight -->
			<Sprite key="sdHoldRing" anchor={0.5} width={S * (1.62 - 0.34 * heldIn)} height={S * (1.62 - 0.34 * heldIn)} rotation={(1 - heldIn) * -0.16} alpha={heldIn} />
		</Container>
	{/each}

	{#if warming > 0 && bloomBoard.spot}
		{#each bloomBoard.spot.collectors as c (`${c.reel},${c.row}`)}
			<Sprite key="bloomGlow" anchor={0.5} {...centre(c)} width={S * 1.5} height={S * 1.5} tint={0xff9a45} alpha={0.34 * warming} blendMode="add" />
		{/each}
	{/if}
	{#each stirring as p (`s${p.cell.reel},${p.cell.row}`)}
		<Container {...centre(p.cell)}>
			<Sprite key="bloomGlow" anchor={0.5} x={S * 0.05} y={S * 0.1} width={S * 1.15} height={S * 1.15} tint={0x120604} alpha={0.7 * p.up} />
			<Container y={-S * 0.035 * p.up} scale={p.scale} rotation={p.r}>
				<Sprite key={posterArt(p.value)} anchor={0.5} width={ART} height={ART} />
				<PosterValue value={p.value} size={ART} />
			</Container>
		</Container>
	{/each}

	{#each falling as f (`${f.cell.reel},${f.cell.row}`)}
		{@const grow = reduced ? 1 : 2.1 - 1.1 * easeIn(f.t)}
		{@const flap = reduced ? 1 : 1 - 0.62 * Math.abs(Math.sin((1 - f.t) * 7.5)) * (1 - f.t) ** 0.5}
		<Container x={cx(f.cell.reel)} y={cy(f.cell.row) - (reduced ? 0 : S * 0.95 * (1 - easeIn(f.t)))}
			scale={{ x: grow, y: grow * flap }} rotation={reduced ? 0 : (f.cell.reel % 2 ? 0.55 : -0.55) * (1 - f.t)} alpha={clamp(f.t * 4)}>
			<Sprite key={posterArt(f.value)} anchor={0.5} width={ART} height={ART} />
			<PosterValue value={f.value} size={ART} />
		</Container>
	{/each}
	{#if arriving}
		{@const t = clamp(arriving.t)}
		<Sprite key="bloomGlow" anchor={0.5} x={arriving.x} y={arriving.y} width={S * (1 + t)} height={S * (1 + t)}
			tint={0xffa24f} alpha={0.5 * (1 - clamp((arriving.t - 0.8) / 0.9))} blendMode="add" />
		{#if arriving.t < 1}
			<!-- she comes down on the cell like a thrown silver dollar: big and close, spinning on its edge, its shadow
			     drawing together under it; the last two places it was in trail behind -->
			<Sprite key="bloomGlow" anchor={0.5} x={arriving.x} y={arriving.y} width={S * (3.2 - 1.6 * t)} height={S * (2.6 - 1.2 * t)} tint={0x0a0302} alpha={0.85 * t} />
			{#each reduced ? [0] : [0.16, 0.08, 0] as late (late)}
				{@const u = Math.max(0, t - late)}
				{@const turn = reduced ? 1 : Math.cos((1 - u) * Math.PI * 2.5)}
				{@const big = reduced ? 1 : 2.9 - 1.9 * easeIn(u)}
				<Container x={arriving.x + (reduced ? 0 : S * 0.5 * (1 - easeIn(u)))} y={arriving.y - (reduced ? 0 : S * 1.9 * (1 - easeIn(u)))} rotation={reduced ? 0 : 0.5 * (1 - u)}
					scale={{ x: big * Math.max(0.07, Math.abs(turn)), y: big }} alpha={clamp(u * 5) * (late ? 0.34 - late : 1)}>
					<Sprite key={wildKey} anchor={0.5} width={ART} height={ART} />
				</Container>
			{/each}
		{/if}
	{/if}

	{#if collect}
		{#each shots as s (`${s.cell.reel},${s.cell.row}`)}
			{#if s.age >= 0}
				<!-- the strip that stays on the nail -->
				<Sprite key="sdTorn" anchor={{ x: 0.5, y: 0.2 }} x={s.at.x} y={s.at.y - ART * 0.44} width={ART * 0.78} height={ART * 0.158} tint={0xc9b49c} />
			{/if}
			{#if s.flying}
				{@const hit = s.t <= 0 && !reduced}
				{@const ball = s.t > 0.42 && !reduced}
				<Container x={s.pos.x} y={s.pos.y} scale={ball ? 1 : 1 - 0.3 * easeIn(s.t / 0.42)}
					rotation={(hit ? Math.sin(s.age * 0.16) * 0.09 : 0) + (reduced ? 0 : s.t * (ball ? 6 : 1.2) * (s.to.reel >= s.cell.reel ? 1 : -1))}
					alpha={1 - clamp((s.t - 0.9) / 0.1)}>
					{#if ball}
						<!-- it crumples as it is snatched in: fx/crumple runs from the flat sheet to the ball -->
						<Cel key="sdCrumple" frame={Math.min(13, 4 + Math.floor((s.t - 0.42) * 17))} width={S * (1.05 - 0.35 * s.t)} />
					{:else}
						<Sprite key={posterArt(s.value)} anchor={0.5} width={ART} height={ART} />
						<PosterValue value={s.value} size={ART} />
						<Sprite key="bloomGlow" anchor={0.5} x={S * 0.07} y={-S * 0.1} width={S * 0.24} height={S * 0.24} tint={0x140805} />
						<Sprite key="sdHole" anchor={0.5} x={S * 0.07} y={-S * 0.1} width={S * 0.2} height={S * 0.2} />
					{/if}
				</Container>
			{/if}
		{/each}
		{#each shots as s (`t${s.cell.reel},${s.cell.row}`)}
			{#if s.age >= 0 && s.age < 560 && !reduced}
				{@const b = tracerAt(s)}
				{#if b.alpha > 0.01}
					<Sprite key="sdTracer" anchor={{ x: 1, y: 0.5 }} x={b.x} y={b.y} rotation={b.angle} width={b.width} height={S * 0.16} blendMode="add" alpha={b.alpha} eventMode="none" />
				{/if}
				<Sprite key="bloomGlow" anchor={0.5} x={s.at.x + S * 0.07} y={s.at.y - S * 0.1} width={S * 0.9} height={S * 0.9}
					tint={0xffbd74} alpha={0.75 * (1 - clamp((s.age - 45) / 150)) * (s.age > 45 ? 1 : 0)} blendMode="add" />
				<Cel key="sdHitPaper" t={(s.age - 45) / 500} x={s.at.x + S * 0.05} y={s.at.y - S * 0.06} width={S * 1.25} />
			{/if}
			{#if now >= s.landAt && now < s.landAt + 300}
				<Cel key="sdSmoke" t={(now - s.landAt) / 300} x={centre(s.to).x} y={centre(s.to).y} width={S * 0.9} alpha={0.5} tint={0xffdcae} />
			{/if}
		{/each}
		{#if lastShot && gunAt && !reduced}
			{@const angle = Math.atan2(lastShot.at.y - gunAt.y, lastShot.at.x - gunAt.x)}
			<Cel key="sdMuzzle" t={lastShot.age / 430} anchor={{ x: 0.88, y: 0.5 }} x={gunAt.x} y={gunAt.y} width={S * 1.5} rotation={angle + Math.PI} />
		{/if}
		{#if plateShot && gunAt}
			<Cel key="sdMuzzle" t={plateShot.age / 430} anchor={{ x: 0.88, y: 0.5 }} x={gunAt.x} y={gunAt.y} width={S * 1.65} rotation={Math.atan2(plateEnd.y - gunAt.y, plateEnd.x - gunAt.x) + Math.PI} />
			<Sprite key="sdCasing" anchor={0.5} x={gunAt.x + S * (0.35 + 0.0013 * plateShot.age)} y={gunAt.y - S * 0.0046 * plateShot.age + S * 9e-6 * plateShot.age ** 2} width={S * 0.085} height={S * 0.21} rotation={plateShot.age * 0.016} alpha={clamp((560 - plateShot.age) / 130)} />
		{/if}
		{#each shells as c (c.key)}
			<Sprite key="sdCasing" anchor={0.5} x={c.x} y={c.y} width={S * 0.085} height={S * 0.21} rotation={c.r} alpha={c.a} />
		{/each}
	{/if}
	{#if collect && plate?.step?.kind === 'guns' && plate.age < 430 && !reduced}
			{@const age = plate.age}
			<!-- every heroine on the board fires on the plate, from behind it: the amount stays clear -->
			{#each collect.collectors as g, i (`${g.reel},${g.row}`)}
				{@const c = centre(g)}
				{@const a = Math.atan2(PLATE_Y - c.y, PLATE_X - c.x || 1)}
				{@const u = clamp(age / 70)}
				<Cel key="sdMuzzle" t={(age - i * 18) / 360} anchor={{ x: 0.88, y: 0.5 }} x={c.x} y={c.y} width={S * 1.1} rotation={a + Math.PI} />
				<Sprite key="sdTracer" anchor={{ x: 1, y: 0.5 }} x={c.x + (PLATE_X - c.x) * u} y={c.y + (PLATE_Y - c.y) * u} rotation={a}
					width={Math.max(1, Math.hypot(PLATE_X - c.x, PLATE_Y - c.y) * (u - clamp((age - 40) / 110)))} height={S * 0.18} blendMode="add" alpha={1 - clamp((age - 60) / 100)} />
			{/each}
		{/if}
	</Container>

	<!-- chips fly over the cells and behind the plate: nothing may cover the amount -->
	<Debris />

	<Container label="tally">
	{#if collect}
		{#if plate}
			{@const step = plate.step}
			{@const age = plate.age}
			{@const whip = step?.kind === 'draw' && !reduced ? Math.exp(-age / 130) * Math.sin(age / 26) : 0}
			{@const sink = reduced ? 0 : Math.exp(-age / 90) * (age >= 0 ? 1 : 0)}
			<Container x={PLATE_X + S * 0.16 * whip} y={PLATE_Y + S * (step?.final ? 0.2 : 0.1) * sink - S * 1.3 * plate.drop} scale={plate.scale * (1 + 0.45 * plate.drop)} alpha={plate.alpha} rotation={0.035 * whip + plate.sway - 0.16 * plate.drop}>
				<Sprite key="bloomGlow" anchor={0.5} width={PLATE_W * 1.5} height={PLATE_H * 1.7} tint={0x120604} alpha={0.75} />
				<!-- a container of its own: Pixi puts what is mounted late on top, and nothing may cover the amount -->
				<Container label="behind the plate">
				{#if step && !reduced}
					{#if step.kind === 'cylinder' && age < 900}
						<!-- the cylinder turns over once behind the plate -->
						{@const u = easeOut(age / 620)}
						<Container rotation={-Math.PI * 2 * u} scale={0.7 + 0.3 * easeOut(age / 160)} alpha={1 - clamp((age - 620) / 280)}>
							<Sprite key="bloomGlow" anchor={0.5} width={PLATE_W * 1.25} height={PLATE_W * 1.25} tint={0x0d0605} />
							<Sprite key="sdCylinder" anchor={0.5} width={PLATE_W * 0.98} height={PLATE_W * 0.98} />
						</Container>
						<Cel key="sdLevel" t={age / 760} width={PLATE_W * 1.45} blendMode="add" />
					{:else if step.kind === 'draw'}
						<!-- two streaks whip across it, one after the other, smoke after them -->
						{#each [0, 1] as n (n)}
							{@const u = (age - n * 70) / 130}
							{#if u > 0 && u < 1.5}
								<Sprite key="sdTracer" anchor={{ x: 1, y: 0.5 }} x={(n ? -1 : 1) * PLATE_W * (-1 + 2 * clamp(u))} y={PLATE_H * (n ? 0.2 : -0.16)} rotation={n ? Math.PI : 0}
									width={PLATE_W * 1.1 * (1 - clamp((u - 0.7) / 0.8))} height={S * 0.24} blendMode="add" alpha={1 - clamp((u - 0.8) / 0.7)} />
							{/if}
						{/each}
						<Cel key="sdSmoke" t={(age - 90) / 700} x={PLATE_W * 0.42} y={-PLATE_H * 0.1} width={PLATE_W * 0.6} alpha={0.55} />
						<Cel key="sdSmoke" t={(age - 150) / 700} x={-PLATE_W * 0.42} y={PLATE_H * 0.1} width={PLATE_W * 0.6} alpha={0.55} flip />
					{/if}
					{#if step.final}
						<Cel key="sdBurst" t={age / 760} anchor={{ x: 0.5, y: 0.74 }} width={PLATE_W * 1.5} />
						<Cel key="sdLevel" t={age / 620} width={PLATE_W * 1.7} blendMode="add" alpha={0.8} />
						<Cel key="sdDustLand" t={age / 640} anchor={{ x: 0.5, y: 0.8 }} y={PLATE_H * 0.52} width={PLATE_W * 1.5} height={PLATE_H * 1.1} alpha={0.85} />
					{/if}
				{/if}
				</Container>
				<!-- brass field of tally.webp: x .19-.82, y .44-.70 of the picture -->
				<Sprite key="sdTally" anchor={0.5} width={PLATE_W} height={PLATE_H} />
				<Text anchor={0.5} x={PLATE_W * 0.005} y={PLATE_H * 0.07} text={plate.text} alpha={pay ? 0 : 1}
					style={{ fontFamily: GAME_FONT, fontWeight: GAME_FONT_WEIGHT, fontSize: fitFont(plate.text, S * 0.4),
						fill: 0x35130a, stroke: { color: 0xffe9b4, width: 3 } }} />
				<Text anchor={0.5} x={0} y={PLATE_H * 0.58} text={plate.label}
					style={{ fontFamily: GAME_FONT, fontWeight: GAME_FONT_WEIGHT, fontSize: fitFont(plate.label, S * 0.25),
						fill: 0xffc979, stroke: { color: 0x24100a, width: 5 } }} />
				<!-- the iron is still hot where it came down -->
				{#if age >= 0 && age < 420 && !reduced}
					<Sprite key="bloomGlow" anchor={0.5} y={PLATE_H * 0.07} width={PLATE_W * 0.9} height={PLATE_H * 0.7} tint={step?.final ? 0xffb45c : 0xff8f3a} alpha={(step?.final ? 0.8 : 0.5) * (1 - age / 420)} blendMode="add" />
				{/if}
			</Container>
		{/if}
		{#if plateShot}
			{#if plateShot.alpha > 0.01}
				<Sprite key="sdTracer" anchor={{ x: 1, y: 0.5 }} x={plateShot.x} y={plateShot.y} rotation={plateShot.angle} width={plateShot.width} height={S * 0.17} blendMode="add" alpha={plateShot.alpha} eventMode="none" />
			{/if}
			<Cel key="sdHitPaper" t={(plateShot.age - 45) / 420} x={plateEnd.x} y={plateEnd.y} width={S * 1.05} />
		{/if}
		{#if stamp}
			<Text anchor={0.5} x={PLATE_X} y={PLATE_Y - PLATE_H * 0.62} text={stamp.text} scale={stamp.scale} alpha={stamp.alpha}
				style={{ fontFamily: GAME_FONT, fontWeight: GAME_FONT_WEIGHT, fontSize: S * (stamp.final ? 0.78 : 0.62), fill: stamp.final ? 0xffe08c : 0xffc46a, stroke: { color: 0x3a120a, width: S * 0.09 } }} />
		{/if}
		{#if pay && plate}
			<Sprite key="bloomGlow" anchor={{ x: 0.5, y: 0.85 }} x={pay.x} y={pay.y} width={S * 1.1 * pay.scale} height={S * (0.8 + 2.4 * pay.fall) * pay.scale} tint={0xffa24a} alpha={0.6 * pay.alpha} blendMode="add" />
			<Text anchor={0.5} x={pay.x} y={pay.y} text={plate.text} scale={pay.scale} alpha={pay.alpha}
				style={{ fontFamily: GAME_FONT, fontWeight: GAME_FONT_WEIGHT, fontSize: fitFont(plate.text, S * 0.42), fill: 0xffe3a0, stroke: { color: 0x2b120b, width: 6 } }} />
		{/if}
	{/if}
	</Container>
</BoardContainer>
