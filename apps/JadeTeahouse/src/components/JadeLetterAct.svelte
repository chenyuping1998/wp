<script lang="ts" module>
	/** a royal's win act, ms at normal speed (inside WinWays' 1.5 s hold) */
	export const LETTER_WIN_MS = 1400;
	/** a royal's reaction to its stop, ms */
	export const LETTER_LAND_MS = 650;
</script>

<script lang="ts">
	/**
	 * THE ROYALS' OWN ACTS (2026-12-19, task: symbol motion in the Fang Frenzy direction — every symbol, the letters
	 * too, gets an exaggerated win gag of its own and a little act of its own on every stop).
	 *
	 * Until now the five royals shared one Blender act (the label turned edge-on and splashed ink — the same for A, K,
	 * Q, J and 10) and one idle. Now the label stays still on the board and the LETTER leaves it:
	 *
	 *   A   crouch, a somersault up off the label, comes down in the splits, holds, pops back up
	 *   K   hop, turns over twice like a paper fan (mirror and back), stamps down, leans back pleased
	 *   Q   rolls off to the label's edge (it turns as far as it rolls), teeters, rolls home, dizzy wobble
	 *   J   leaps and hangs off an invisible peg by its top, swinging like a hook on the teahouse rack, drops
	 *   10  the 1 and the 0 hop in turn like a see-saw, then jump together and turn over once
	 *
	 * and on every stop a small version of its own (A wobbles on its feet, K flicks over once, Q rolls a little and
	 * back, J swings, 1 then 0 hop).
	 *
	 * SIZE: the label is 140 px; a win leaves it by 40-55 px, a landing by 8-14 px — measured on screen pixels, so
	 * the landing reads (the Fang lesson: its first landing moved 4 px and nobody saw it). Every act starts and ends
	 * on the still letter, so the hand-over to the resting symbol is invisible. Squash and stretch pivot at the
	 * letter's foot; turns pivot at its middle (J at its top); the label never moves. A soft ink shadow stays on the
	 * label when the letter is up.
	 */
	import { onMount } from 'svelte';
	import { Container, Graphics, Sprite, Text, getContextApp } from 'pixi-svelte';
	import { CanvasTextMetrics, TextStyle, type Graphics as PixiGraphics } from 'pixi.js';
	import { stateBetDerived } from 'state-shared';
	import { GAME_FONT } from '../game/fonts';
	import { SYMBOL_SIZE } from '../game/constants';

	type Props = { letter: string; mode: 'win' | 'land'; oncomplete?: () => void };
	const props: Props = $props();
	const app = getContextApp();

	const INK = 0x1e1b1a;
	const style = { fontFamily: GAME_FONT, fontWeight: '400' as const, fontSize: props.letter.length > 1 ? 51 : 62, fill: INK };
	/** the glyph's foot below its centre (cap height ≈ 0.7 em) */
	const FOOT = Math.round(style.fontSize * 0.35);
	const T = props.mode === 'win' ? LETTER_WIN_MS : LETTER_LAND_MS;

	let t = $state(0);

	/** piecewise smoothstep through [ms, value] poses */
	const env = (pts: number[][]) => (x: number) => {
		if (x <= pts[0][0]) return pts[0][1];
		for (let k = 1; k < pts.length; k++) {
			const [a, v0] = pts[k - 1], [b, v1] = pts[k];
			if (x <= b) { const u = (x - a) / (b - a); return v0 + (v1 - v0) * u * u * (3 - 2 * u); }
		}
		return pts[pts.length - 1][1];
	};
	/** a decaying swing between t0 and t1 */
	const swing = (t0: number, t1: number, deg: number, periodMs: number) => (x: number) => {
		if (x <= t0 || x >= t1) return 0;
		const u = (x - t0) / (t1 - t0);
		return deg * Math.sin((2 * Math.PI * (x - t0)) / periodMs) * (1 - u) ** 1.4;
	};
	const zero = () => 0;
	const one = () => 1;

	type Curves = {
		/** rise above the label, px */ y?: (x: number) => number;
		x?: (x: number) => number;
		/** rock about the foot, degrees (clockwise +) */ rock?: (x: number) => number;
		/** turn about the middle (J: its top), degrees */ spin?: (x: number) => number;
		sx?: (x: number) => number;
		sy?: (x: number) => number;
		/** the paper-fan turn: horizontal scale through -1 and back */ flip?: (x: number) => number;
		/** the 10's digits, each a hop of its own */ d1?: (x: number) => number;
		d0?: (x: number) => number;
		/** ink flecks thrown at this moment, ms */ fleck?: number;
	};

	const ROLL_R = 22;
	const WIN: Record<string, Curves> = {
		A: {
			y: env([[0, 0], [120, -4], [430, 54], [700, 0], [900, 0], [1010, 15], [1110, 0], [1400, 0]]),
			spin: env([[0, 0], [160, 0], [640, 360], [1400, 360]]),
			sx: env([[0, 1], [120, 1.16], [230, .9], [430, 1], [700, 1.02], [750, 1.36], [900, 1.3], [980, .92], [1110, 1.08], [1200, .97], [1300, 1], [1400, 1]]),
			sy: env([[0, 1], [120, .82], [230, 1.14], [430, 1], [700, .98], [750, .7], [900, .74], [980, 1.12], [1110, .9], [1200, 1.03], [1300, 1], [1400, 1]]),
			fleck: 720,
		},
		K: {
			y: env([[0, 0], [110, -3], [380, 44], [640, 40], [740, 0], [900, 0], [1020, 10], [1120, 0], [1400, 0]]),
			flip: (x) => (x < 260 || x > 700 ? 1 : Math.cos((2 * Math.PI * 2 * (x - 260)) / 440)),
			rock: env([[0, 0], [740, 0], [800, 3], [920, -13], [1120, -11], [1260, 2], [1340, 0], [1400, 0]]),
			sx: env([[0, 1], [110, 1.14], [220, .92], [380, 1], [700, 1], [760, 1.3], [840, .94], [920, 1.03], [1000, 1], [1400, 1]]),
			sy: env([[0, 1], [110, .84], [220, 1.12], [380, 1], [700, 1], [760, .72], [840, 1.08], [920, .98], [1000, 1], [1400, 1]]),
			fleck: 760,
		},
		Q: (() => {
			const x = env([[0, 0], [180, 0], [540, 40], [820, 40], [1160, 0], [1400, 0]]);
			return {
				x,
				y: env([[0, 0], [60, 0], [140, 12], [220, 0], [1400, 0]]),
				spin: (m: number) => (x(m) / ROLL_R) * (180 / Math.PI),
				rock: (m: number) => swing(540, 860, 13, 260)(m) + swing(1160, 1400, 7, 200)(m),
				sx: env([[0, 1], [50, 1.1], [140, .94], [220, 1.1], [290, 1], [1400, 1]]),
				sy: env([[0, 1], [50, .88], [140, 1.08], [220, .88], [290, 1], [1400, 1]]),
			};
		})(),
		J: {
			y: env([[0, 0], [100, -4], [320, 36], [950, 36], [1080, 0], [1170, 9], [1250, 0], [1400, 0]]),
			spin: (m) => swing(320, 1000, 34, 430)(m),
			sx: env([[0, 1], [100, 1.12], [220, .92], [320, 1], [1060, 1], [1090, 1.22], [1170, .95], [1250, 1.04], [1320, 1], [1400, 1]]),
			sy: env([[0, 1], [100, .86], [220, 1.12], [320, 1], [1060, 1], [1090, .8], [1170, 1.06], [1250, .97], [1320, 1], [1400, 1]]),
		},
		'10': {
			d1: env([[0, 0], [100, 0], [230, 30], [360, 0], [560, 0], [680, 20], [800, 0], [1400, 0]]),
			d0: env([[0, 0], [300, 0], [430, 30], [560, 0], [760, 0], [880, 20], [1000, 0], [1400, 0]]),
			y: env([[0, 0], [960, 0], [1010, -3], [1150, 48], [1290, 0], [1350, 4], [1400, 0]]),
			spin: env([[0, 0], [1020, 0], [1280, 360], [1400, 360]]),
			sx: env([[0, 1], [960, 1], [1010, 1.12], [1080, .94], [1150, 1], [1290, 1.18], [1340, .98], [1400, 1]]),
			sy: env([[0, 1], [960, 1], [1010, .86], [1080, 1.1], [1150, 1], [1290, .82], [1340, 1.03], [1400, 1]]),
		},
	};
	const LAND: Record<string, Curves> = {
		A: {
			y: env([[0, 0], [70, 0], [160, 14], [260, 0], [650, 0]]),
			rock: (m) => swing(260, 650, 7, 240)(m),
			sx: env([[0, 1], [60, 1.08], [140, .95], [260, 1.1], [330, .97], [400, 1], [650, 1]]),
			sy: env([[0, 1], [60, .9], [140, 1.06], [260, .88], [330, 1.03], [400, 1], [650, 1]]),
		},
		K: {
			y: env([[0, 0], [60, 0], [200, 12], [340, 0], [650, 0]]),
			flip: (x) => (x < 80 || x > 400 ? 1 : Math.cos((2 * Math.PI * (x - 80)) / 320)),
			sx: env([[0, 1], [340, 1], [380, 1.12], [450, .96], [520, 1], [650, 1]]),
			sy: env([[0, 1], [340, 1], [380, .88], [450, 1.04], [520, 1], [650, 1]]),
		},
		Q: (() => {
			const x = env([[0, 0], [60, 0], [250, 12], [500, 0], [650, 0]]);
			return {
				x,
				spin: (m: number) => (x(m) / ROLL_R) * (180 / Math.PI),
				rock: (m: number) => swing(250, 420, 6, 170)(m) + swing(500, 650, 4, 150)(m),
			};
		})(),
		J: {
			y: env([[0, 0], [60, 0], [150, 8], [520, 8], [600, 0], [650, 0]]),
			spin: (m) => swing(150, 560, 16, 300)(m),
		},
		'10': {
			d1: env([[0, 0], [40, 0], [140, 11], [240, 0], [650, 0]]),
			d0: env([[0, 0], [190, 0], [290, 11], [390, 0], [650, 0]]),
			sx: env([[0, 1], [400, 1], [440, 1.06], [500, 1], [650, 1]]),
			sy: env([[0, 1], [400, 1], [440, .94], [500, 1], [650, 1]]),
		},
	};
	const c = ((props.mode === 'win' ? WIN : LAND)[props.letter] ?? {}) as Curves;
	const f = (k: keyof Curves, rest: number) => {
		const fn = c[k];
		return typeof fn === 'function' ? fn(t) : rest;
	};

	const lift = $derived(f('y', 0));
	const rockRad = $derived((f('rock', 0) * Math.PI) / 180);
	const spinRad = $derived((f('spin', 0) * Math.PI) / 180);
	const sx = $derived(f('sx', 1) * f('flip', 1));
	const sy = $derived(f('sy', 1));
	/** J turns about its top: the hook hangs from it */
	const spinPivot = props.letter === 'J' ? -FOOT * 1.9 : -FOOT;

	// the 10's digits, placed where the whole "10" sets them
	const digits = (() => {
		if (props.letter !== '10') return null;
		const s = new TextStyle(style);
		const w = CanvasTextMetrics.measureText('10', s).width;
		const w1 = CanvasTextMetrics.measureText('1', s).width;
		const w0 = CanvasTextMetrics.measureText('0', s).width;
		return { one: -w / 2 + w1 / 2, zero: w / 2 - w0 / 2 };
	})();

	// ink flecks thrown on the big landing: a handful of dots, falling
	const flecks = Array.from({ length: 7 }, (_, i) => ({ a: Math.PI * (0.08 + (0.84 * i) / 6), v: 0.09 + 0.05 * ((i * 37) % 7) / 7, r: 1.2 + ((i * 53) % 5) * 0.25 }));
	const drawShadow = (g: PixiGraphics) => {
		g.clear();
		const up = Math.min(1, Math.max(0, lift / 14));
		if (up > 0.01) g.ellipse(f('x', 0), FOOT + 2, 22 * (1 - 0.35 * up), 4.5 * (1 - 0.35 * up)).fill({ color: INK, alpha: 0.16 * up });
		const at = c.fleck;
		if (at !== undefined && t > at && t < at + 420) {
			const age = t - at;
			const fade = 1 - age / 420;
			for (const p of flecks) {
				const d = p.v * age;
				g.circle(Math.cos(p.a) * d, FOOT - Math.sin(p.a) * d * 0.6 + 0.00012 * age * age, p.r).fill({ color: INK, alpha: 0.75 * fade });
			}
		}
	};

	onMount(() => {
		const speed = props.mode === 'win' ? stateBetDerived.timeScale() : 1;
		const done = setTimeout(() => props.oncomplete?.(), T / speed);
		const start = performance.now();
		const ticker = app.stateApp.pixiApplication!.ticker;
		const advance = () => { t = Math.min(T, (performance.now() - start) * speed); };
		ticker.add(advance);
		return () => {
			clearTimeout(done);
			ticker.remove(advance);
		};
	});
</script>

<Graphics draw={drawShadow} />
<Container x={f('x', 0)} y={FOOT - lift} rotation={rockRad} scale={{ x: sx, y: sy }}>
	<Container y={spinPivot} rotation={spinRad}>
		<Container y={-FOOT - spinPivot}>
			{#if props.letter === 'Q'}
				<Sprite anchor={0.5} key="gbQGlyph" width={SYMBOL_SIZE} height={SYMBOL_SIZE} />
			{:else if digits}
				<Text anchor={0.5} x={digits.one} y={-f('d1', 0)} text="1" {style} />
				<Text anchor={0.5} x={digits.zero} y={-f('d0', 0)} text="0" {style} />
			{:else}
				<Text anchor={0.5} text={props.letter} {style} />
			{/if}
		</Container>
	</Container>
</Container>
