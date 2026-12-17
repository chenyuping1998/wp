<script lang="ts">
	import { Container, Sprite } from 'pixi-svelte';

	import { getContext } from '../game/context';
	import { WIN_SCENES, WIN_PLAYERS } from '../game/assetsHud';

	// The big-win SCENE behind the title and the amount (art batch E, ART_BRIEF waWin*: one beach plate and one
	// player per tier — BIG h1's overhead set by day, SUPER h3's forearm pass at golden hour, MEGA the captain's
	// block under floodlights, EPIC the ace's jump serve under fireworks; MAX reuses EPIC). Drawn in canvas px.
	//
	//   BG      the 1920×1080 plate, cover-scaled, fading in with a slow breathe
	//   player  slides in from the left edge in her wind-up, crouches, and swaps to her strike frame under a burst
	//           of sand (the swap is never seen bare, B12); the jump serve and the block leave the ground and land
	//           back in the wind-up under a second burst; the set and the pass hold their follow-through
	//   ball    leaves the striking hand, arcs over the text block (portrait: below it), lands on the right in a
	//           sand burst and an impact ring, bounces twice and rests, then fades before the next rally
	//   confetti teal / sun / coral / white flecks drifting down
	//
	// Every repeat runs on the same clock (`t`, seconds since the slam), so turbo or a long count only changes how
	// many rallies play. The player is fitted into the strip left of the text block (at 4:3 only ~280 plate px):
	// her widest frame decides the scale, so the swap never changes her size and nothing reaches the text (E1).
	type Props = {
		alias: string;
		/** seconds since the presentation slammed in (-1 = not running) */
		t: number;
		intensity?: number;
		/** half-height / half-width of the caller's text block, canvas px (keep-out) */
		textHalfHeight?: number;
		textHalfWidth?: number;
	};

	const props: Props = $props();
	const context = getContext();

	const scene = $derived(
		WIN_SCENES[(props.alias === 'max' ? 'epic' : props.alias) as keyof typeof WIN_SCENES] ?? WIN_SCENES.big,
	);
	const P = $derived(WIN_PLAYERS[scene.player]);
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const portrait = $derived(canvas.height > canvas.width);
	const sc = $derived(Math.max(canvas.width / 1920, canvas.height / 1080));
	const t = $derived(Math.max(0, props.t));

	const clamp01 = (v: number) => Math.min(1, Math.max(0, v));
	const easeOut = (p: number) => 1 - (1 - p) ** 3;
	const backOut = (p: number) => {
		const c = 1.70158;
		return 1 + (c + 1) * (p - 1) ** 3 + c * (p - 1) ** 2;
	};

	// ── layout: one scale for both frames, feet on a shared ground line ─────────────────────────────────────────
	const lay = $derived.by(() => {
		const W = canvas.width;
		const H = canvas.height;
		const halfW = props.textHalfWidth ?? 960 * sc * 0.46;
		const halfH = props.textHalfHeight ?? H * 0.17;
		// extents either side of the feet, over both frames (the strike reaches further one way or the other)
		const left = Math.max(P.wind.feetX, P.strike.feetX);
		const right = Math.max(P.wind.w - P.wind.feetX, P.strike.w - P.strike.feetX);
		const tall = Math.max(P.wind.h, P.strike.h);
		const margin = portrait ? 6 : 14 * sc;
		let k: number;
		let ground: number;
		let land: { x: number; y: number };
		let peak: number;
		if (!portrait) {
			const strip = Math.max(60, W / 2 - halfW - margin * 2);
			k = Math.min((H * 0.8) / tall, strip / (left + right));
			ground = H / 2 - H * 0.05;
			land = { x: W / 2 - margin - strip / 2, y: ground - 6 * sc };
			// over the text block when there is room, never off the top
			peak = Math.max(-H / 2 + 60 * sc, -halfH - 70 * sc);
		} else {
			// below the text block: the player in the bottom-left box, the ball landing bottom-right
			const box = Math.max(60, H / 2 - halfH - 10);
			k = Math.min((box * 0.95) / tall, (W * 0.5) / (left + right));
			ground = H / 2 - margin;
			land = { x: W / 2 - W * 0.2, y: ground - 8 };
			peak = halfH + 16;
		}
		const feet = -W / 2 + margin + left * k;
		return { k, ground, feet, land, peak, tall: tall * k, width: (left + right) * k };
	});

	// ── the rally clock ──────────────────────────────────────────────────────────────────────────────────────────
	const FIRST = 0.8; // the first strike, after the slide-in and the crouch
	const PERIOD = 3.2; // one rally
	const FLIGHT = 0.62;
	const since = $derived(t < FIRST ? t - FIRST : (t - FIRST) % PERIOD); // < 0 before the first strike
	const rally = $derived(t < FIRST ? -1 : Math.floor((t - FIRST) / PERIOD));
	// airborne strikes come back down into the wind-up; the set and the pass hold the follow-through
	const backAt = $derived(P.air ? 0.95 : PERIOD - 0.6);
	const striking = $derived(since >= 0 && since < backAt);
	const lift = $derived(P.air && striking ? lay.tall * 0.12 * Math.sin(Math.PI * clamp01(since / backAt)) : 0);
	// the crouch before each strike (the last 0.3 s of the wind-up) and a small give on landing
	const toNext = $derived(since < 0 ? -since : PERIOD - since);
	const crouch = $derived(!striking ? 0.045 * easeOut(clamp01(1 - toNext / 0.3)) : 0);
	const landGive = $derived(P.air && since >= backAt && since < backAt + 0.25 ? 0.035 * Math.sin((Math.PI * (since - backAt)) / 0.25) : 0);
	const slide = $derived(backOut(clamp01((t - 0.05) / 0.45)));
	const enterX = $derived(-(1 - slide) * (lay.width + 40 * sc));
	const frame = $derived(striking ? P.strike : P.wind);
	// sand bursts hide every swap: into the strike, and back into the wind-up (landing / end of the follow-through)
	const puffOf = (dt: number) => (dt > -0.08 && dt < 0.4 ? Math.max(0, 1 - Math.abs(dt - 0.06) / 0.34) : 0);
	const puff = $derived.by(() => {
		const dt = [since, since - backAt, since - PERIOD].reduce((best, d) => (puffOf(d) > puffOf(best) ? d : best));
		return { alpha: puffOf(dt), grow: 0.75 + 0.5 * clamp01((dt + 0.08) / 0.48) };
	});

	// ── the ball ─────────────────────────────────────────────────────────────────────────────────────────────────
	const ballPath = $derived.by(() => {
		const k = lay.k;
		const x0 = lay.feet + (P.strike.launchX - P.strike.feetX) * k;
		const y0 = lay.ground - lay.tall * 0.02 - (P.strike.h - P.strike.launchY) * k;
		const { x: x2, y: y2 } = lay.land;
		// control point so the arc's top sits at `peak` (or just over the higher end when the peak is below it)
		let cy = 2 * lay.peak - (y0 + y2) / 2;
		cy = Math.min(cy, Math.min(y0, y2) - 30 * sc);
		return { x0, y0, x1: (x0 + x2) / 2, y1: cy, x2, y2 };
	});
	const ball = $derived.by(() => {
		const s = since - 0.04;
		if (rally < 0 || s < 0) return null;
		const size = P.ball.w * lay.k;
		const b = ballPath;
		if (s < FLIGHT) {
			const u = s / FLIGHT;
			const x = (1 - u) ** 2 * b.x0 + 2 * (1 - u) * u * b.x1 + u ** 2 * b.x2;
			const y = (1 - u) ** 2 * b.y0 + 2 * (1 - u) * u * b.y1 + u ** 2 * b.y2;
			return { x, y: y - size / 2, size, rot: u * 9, alpha: 1 };
		}
		const r = s - FLIGHT;
		// a jump server is back in her wind-up, the next ball in her hand, 0.3 s after this one lands: it buries itself
		// in the sand burst instead of bouncing
		if (scene.windBall && P.air) {
			const sink = clamp01(r / 0.16);
			if (sink >= 1) return null;
			return { x: b.x2, y: b.y2 - (size / 2) * (1 - sink), size: size * (1 - 0.35 * sink), rot: 9, alpha: 1 - sink };
		}
		// two decaying bounces rolling right, then rest; gone before the next strike — or before she is back in a
		// wind-up that holds the next ball
		const goneBy = scene.windBall ? backAt - 0.08 : PERIOD - 0.15;
		const hop = r < 0.7 ? Math.abs(Math.sin((Math.PI * r) / 0.35)) * size * 1.1 * (1 - r / 0.7) : 0;
		const roll = Math.min(r, 0.9) * 45 * sc;
		const fade = clamp01((goneBy - since) / 0.3);
		return { x: b.x2 + roll, y: b.y2 - size / 2 - hop, size, rot: 9 + roll / (size * 0.5), alpha: fade };
	});
	const impact = $derived(since - 0.04 - FLIGHT); // seconds since the ball hit the sand
	const PUFF_ASPECT = 207 / 482; // fx_sand_puff.png

	// ── confetti ─────────────────────────────────────────────────────────────────────────────────────────────────
	const TINTS = [0x2fb3a8, 0xf6c445, 0xf0604d, 0xfaf7f0];
	const flecks = Array.from({ length: 18 }, (_, i) => ({
		x: Math.random(),
		speed: 0.06 + Math.random() * 0.06,
		phase: Math.random(),
		size: 8 + Math.random() * 12,
		tint: TINTS[i % TINTS.length],
		sway: Math.random() * Math.PI * 2,
	}));
	const fleckCount = $derived(Math.round(8 + 10 * Math.min(1, ((props.intensity ?? 1) - 1) / 0.5)));
</script>

<Container x={canvas.width / 2} y={canvas.height / 2} alpha={Math.min(1, t / 0.22)}>
	<Sprite
		key={scene.bg}
		anchor={0.5}
		width={1920 * sc * (1.012 + 0.006 * Math.sin(t * 0.8))}
		height={1080 * sc * (1.012 + 0.006 * Math.sin(t * 0.8))}
	/>

	{#each flecks.slice(0, fleckCount) as fleck, index (index)}
		{@const life = (fleck.phase + t * fleck.speed) % 1}
		<Sprite
			key="fxStar"
			anchor={0.5}
			x={(fleck.x - 0.5) * canvas.width + Math.sin(t * 1.3 + fleck.sway) * 18 * sc}
			y={(life - 0.5) * canvas.height * 1.05}
			width={fleck.size * sc * 1.5}
			height={fleck.size * sc * 1.5}
			rotation={t * 1.4 + fleck.sway}
			tint={fleck.tint}
			alpha={0.8 * Math.sin(Math.PI * life)}
		/>
	{/each}

	<!-- the player: a soft shadow on the sand, then the frame on her feet -->
	<Container x={lay.feet + enterX}>
		<Sprite
			key="fxGlow"
			anchor={0.5}
			y={lay.ground}
			width={lay.width * 1.1 * (1 - lift / (lay.tall * 0.3))}
			height={lay.width * 0.22}
			tint={0x3a2a10}
			alpha={0.32}
		/>
		<Sprite
			key={striking ? scene.keys.strike : scene.keys.wind}
			anchor={{ x: frame.feetX / frame.w, y: 1 }}
			y={lay.ground - lift}
			width={frame.w * lay.k * (1 + crouch * 0.4 + landGive * 0.4)}
			height={frame.h * lay.k * (1 - crouch - landGive)}
		/>
		{#if puff.alpha > 0}
			<Sprite
				key="fxSandPuff"
				anchor={{ x: 0.5, y: 0.92 }}
				y={lay.ground}
				width={lay.width * 1.7 * puff.grow}
				height={lay.width * 1.7 * puff.grow * PUFF_ASPECT}
				tint={0xf3e2b8}
				alpha={puff.alpha}
			/>
		{/if}
	</Container>

	<!-- the contact: a white whip along the ball's first direction, over the swap's fastest frame -->
	{#if rally >= 0 && since >= 0 && since < 0.2}
		{@const b = ballPath}
		<Sprite
			key="fxStreak"
			anchor={{ x: 0.15, y: 0.5 }}
			x={b.x0}
			y={b.y0}
			rotation={Math.atan2(b.y1 - b.y0, b.x1 - b.x0)}
			width={lay.width * 1.3}
			height={lay.width * 0.22}
			tint={0xfffbe8}
			alpha={0.95 * (1 - since / 0.2)}
		/>
	{/if}

	{#if ball}
		<Sprite key={scene.keys.ball} anchor={0.5} x={ball.x} y={ball.y} width={ball.size} height={ball.size} rotation={ball.rot} alpha={ball.alpha} />
	{/if}

	<!-- where it lands: an impact ring and a sand burst, then the dust settles -->
	{#if rally >= 0 && impact >= 0 && impact < 0.7}
		{@const p = impact / 0.7}
		<Sprite
			key="fxSuccessRing"
			anchor={0.5}
			x={lay.land.x}
			y={lay.land.y}
			width={lay.width * (0.4 + 1.1 * easeOut(p))}
			height={lay.width * (0.4 + 1.1 * easeOut(p)) * 0.35}
			tint={0xfaf7f0}
			alpha={0.9 * (1 - p)}
		/>
		<Sprite
			key="fxSandPuff"
			anchor={{ x: 0.5, y: 0.92 }}
			x={lay.land.x}
			y={lay.land.y + 6 * sc}
			width={lay.width * (0.7 + 1.0 * easeOut(p))}
			height={lay.width * (0.7 + 1.0 * easeOut(p)) * PUFF_ASPECT}
			tint={0xf3e2b8}
			alpha={Math.sin(Math.PI * Math.min(1, p * 1.3)) * 0.95}
		/>
	{/if}
</Container>
