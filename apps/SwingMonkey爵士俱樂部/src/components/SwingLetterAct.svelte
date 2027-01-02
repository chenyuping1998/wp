<script lang="ts" module>
	/** a royal's win act, ms at normal speed (inside WinWays' 1.5 s hold) */
	export const LETTER_WIN_MS = 1400;
	/** a royal's reaction to its stop, ms */
	export const LETTER_LAND_MS = 620;
</script>

<script lang="ts">
	/**
	 * THE ROYALS DANCE (2026-12-19, task: symbol motion in the Fang Frenzy direction — every symbol, the letters too,
	 * gets an exaggerated win gag of its own and a little act of its own on every stop). Swing Monkey's own set; Jade
	 * Teahouse has a different one (acrobatics), and the two share no move.
	 *
	 * The label stays still; the LETTER dances on it, each one a different jazz step:
	 *
	 *   A   the shimmy: shoulders shaking (a fast shear) as it bounces on the beat, ends on a jazz-hands lean
	 *   K   tap: heel-toe taps rocking it side to side, a slide out to the right and back, a stamp
	 *   Q   a record on the turntable: spins up fast on the spot, slows, wobbles to a stop
	 *   J   leans way back and glides left like a crooner on the mic, springs forward, settles
	 *   10  dance partners: the 1 and the 0 sway apart and together on the beat, then the 0 twirls under the 1
	 *
	 * and on every stop a small step of its own (a shimmy, a tap, a full turn, a lean, a sway). Sizes in screen px
	 * (label 140 px): a win moves the letter 30-45 px or a full turn, a landing 12-16 px or 14 deg. Every act starts
	 * and ends on the still letter; squash pivots at the foot, turns at the middle.
	 *
	 * ON THE BAND (2026-12-26, 「獎圖動態更強」): the win steps are danced on the running music's beats, together with the
	 * instruments beside them (SCORE, game/jazzBand.ts), the letter stands a third bigger while it dances, and every
	 * step lands with a squash.
	 */
	import { onMount } from 'svelte';
	import { Container, Graphics, Sprite, Text, getContextApp } from 'pixi-svelte';
	import { CanvasTextMetrics, TextStyle, type Graphics as PixiGraphics } from 'pixi.js';
	import { stateBetDerived } from 'state-shared';
	import { GAME_FONT } from '../game/fonts';
	import { SYMBOL_SIZE } from '../game/constants';
	import { claimActEnd, planPhrase } from '../game/jazzBand';

	type Props = { letter: string; mode: 'win' | 'land'; oncomplete?: () => void };
	const props: Props = $props();
	const app = getContextApp();

	const INK = 0x161412;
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
		d1x?: (x: number) => number;
		d0x?: (x: number) => number;
		d1r?: (x: number) => number;
		d0r?: (x: number) => number;
		/** the shimmy: horizontal shear, radians */ skew?: (x: number) => number;
	};

	const WIN: Record<string, Curves> = {
		A: {
			y: env([[0, 0], [90, -3], [200, 16], [330, 0], [450, 16], [580, 0], [700, 18], [830, 0], [1000, 0], [1400, 0]]),
			skew: (m) => (m > 120 && m < 900 ? 0.22 * Math.sin((2 * Math.PI * (m - 120)) / 110) * Math.sin(Math.PI * (m - 120) / 780) : 0),
			rock: env([[0, 0], [830, 0], [950, -14], [1200, -12], [1330, 2], [1400, 0]]),
			sx: env([[0, 1], [90, 1.1], [200, .95], [330, 1.1], [450, .95], [580, 1.1], [700, .95], [830, 1.12], [950, 1.04], [1200, 1.04], [1300, 1], [1400, 1]]),
			sy: env([[0, 1], [90, .9], [200, 1.06], [330, .9], [450, 1.06], [580, .9], [700, 1.06], [830, .88], [950, 1.06], [1200, 1.06], [1300, 1], [1400, 1]]),
		},
		K: {
			y: env([[0, 0], [80, 0], [150, 10], [220, 0], [290, 10], [360, 0], [430, 10], [500, 0], [1150, 0], [1240, 14], [1320, 0], [1400, 0]]),
			rock: env([[0, 0], [80, 0], [150, -11], [220, 0], [290, 11], [360, 0], [430, -11], [500, 0], [560, 14], [760, 12], [820, -12], [1000, -10], [1080, 0], [1400, 0]]),
			x: env([[0, 0], [520, 0], [760, 34], [820, 34], [1060, 0], [1400, 0]]),
			sx: env([[0, 1], [1150, 1], [1200, .92], [1320, 1.26], [1370, .97], [1400, 1]]),
			sy: env([[0, 1], [1150, 1], [1200, 1.1], [1320, .76], [1370, 1.03], [1400, 1]]),
		},
		Q: {
			y: env([[0, 0], [80, -3], [200, 10], [1000, 10], [1080, 0], [1400, 0]]),
			spin: env([[0, 0], [120, -20], [380, 360], [700, 900], [960, 1080], [1400, 1080]]),
			rock: (m) => (m <= 1000 ? 0 : 9 * Math.sin((2 * Math.PI * (m - 1000)) / 200) * (1 - (m - 1000) / 400) ** 1.4),
			sx: env([[0, 1], [80, 1.08], [200, .97], [1000, .97], [1080, 1.14], [1160, .97], [1240, 1], [1400, 1]]),
			sy: env([[0, 1], [80, .9], [200, 1.04], [1000, 1.04], [1080, .86], [1160, 1.03], [1240, 1], [1400, 1]]),
		},
		J: {
			x: env([[0, 0], [120, 4], [520, -28], [700, -28], [900, 6], [1100, 0], [1400, 0]]),
			rock: env([[0, 0], [120, 5], [520, -24], [700, -22], [860, 14], [1000, -5], [1120, 2], [1220, 0], [1400, 0]]),
			y: env([[0, 0], [700, 0], [800, 18], [900, 0], [1400, 0]]),
			sx: env([[0, 1], [120, 1.06], [520, .96], [700, .96], [760, 1.08], [900, 1.12], [960, .96], [1040, 1], [1400, 1]]),
			sy: env([[0, 1], [120, .92], [520, 1.06], [700, 1.06], [760, .9], [900, .86], [960, 1.04], [1040, 1], [1400, 1]]),
		},
		'10': {
			d1x: env([[0, 0], [200, -9], [400, 0], [600, -9], [800, 0], [1400, 0]]),
			d0x: env([[0, 0], [200, 9], [400, 0], [600, 9], [800, 0], [1400, 0]]),
			d1r: env([[0, 0], [200, -14], [400, 0], [600, -14], [800, 0], [880, 6], [1200, 6], [1300, 0], [1400, 0]]),
			d0r: env([[0, 0], [200, 14], [400, 0], [600, 14], [800, 0], [880, 0], [1240, 360], [1400, 360]]),
			d0: env([[0, 0], [860, 0], [980, 24], [1140, 24], [1250, 0], [1400, 0]]),
		},
	};
	const LAND: Record<string, Curves> = {
		A: {
			y: env([[0, 0], [60, 0], [150, 16], [250, 0], [320, 5], [380, 0], [620, 0]]),
			skew: (m) => (m > 200 && m < 580 ? 0.18 * Math.sin((2 * Math.PI * (m - 200)) / 100) * Math.sin(Math.PI * (m - 200) / 380) : 0),
			sx: env([[0, 1], [60, 1.1], [150, .95], [250, 1.16], [340, .98], [420, 1], [620, 1]]),
			sy: env([[0, 1], [60, .9], [150, 1.07], [250, .84], [340, 1.03], [420, 1], [620, 1]]),
		},
		K: {
			y: env([[0, 0], [50, 0], [120, 12], [190, 0], [260, 12], [330, 0], [620, 0]]),
			rock: env([[0, 0], [50, 0], [120, -14], [190, 0], [260, 14], [330, 0], [620, 0]]),
			sx: env([[0, 1], [190, 1.1], [260, .96], [330, 1.16], [420, .98], [500, 1], [620, 1]]),
			sy: env([[0, 1], [190, .9], [260, 1.05], [330, .84], [420, 1.03], [500, 1], [620, 1]]),
		},
		// once round, like a record given a push (it stopped a third of the way round and jumped back)
		Q: {
			spin: env([[0, 0], [70, -16], [430, 360], [620, 360]]),
			rock: (m) => (m <= 430 ? 0 : 8 * Math.sin((2 * Math.PI * (m - 430)) / 150) * (1 - (m - 430) / 190) ** 1.4),
		},
		J: {
			x: env([[0, 0], [80, 2], [260, -15], [420, 4], [540, 0], [620, 0]]),
			rock: env([[0, 0], [80, 4], [260, -18], [420, 7], [540, 0], [620, 0]]),
			y: env([[0, 0], [260, 0], [340, 9], [420, 0], [620, 0]]),
			sx: env([[0, 1], [340, .97], [420, 1.12], [500, 1], [620, 1]]),
			sy: env([[0, 1], [340, 1.04], [420, .88], [500, 1], [620, 1]]),
		},
		'10': {
			d1r: env([[0, 0], [60, 3], [200, -16], [330, 0], [430, -7], [540, 0], [620, 0]]),
			d0r: env([[0, 0], [60, -3], [200, 16], [330, 0], [430, 7], [540, 0], [620, 0]]),
			d1x: env([[0, 0], [60, 1], [200, -8], [330, 0], [430, -3], [540, 0], [620, 0]]),
			d0x: env([[0, 0], [60, -1], [200, 8], [330, 0], [430, 3], [540, 0], [620, 0]]),
		},
	};
	/**
	 * The win steps' beats: the authored ms of each step, and where in the band's time it falls. The first is the small
	 * dip the dance starts from, on the downbeat the whole board shares.
	 */
	const SCORE: Record<string, { hits: number[]; beats: (swing: number) => number[] }> = {
		A: { hits: [90, 330, 580, 830], beats: (sw) => [0, sw, 1, 1 + sw] },
		K: { hits: [80, 220, 360, 500, 1320], beats: () => [0, 1 / 3, 2 / 3, 1, 2] },
		Q: { hits: [80, 1080], beats: () => [0, 2] },
		J: { hits: [120, 520, 900], beats: (sw) => [0, 1, 1 + sw] },
		'10': { hits: [20, 200, 400, 600, 800, 1250], beats: () => [0, 1 / 3, 2 / 3, 1, 4 / 3, 2] },
	};
	const c = ((props.mode === 'win' ? WIN : LAND)[props.letter] ?? {}) as Curves;
	const f = (k: keyof Curves, rest: number) => {
		const fn = c[k];
		return typeof fn === 'function' ? fn(t) : rest;
	};

	const lift = $derived(f('y', 0));
	const rockRad = $derived((f('rock', 0) * Math.PI) / 180);
	const spinRad = $derived((f('spin', 0) * Math.PI) / 180);
	/** the squash a step leaves, and how big the letter stands */
	let dent = $state(0);
	let swell = $state(1);
	const sx = $derived(f('sx', 1) * f('flip', 1) * swell * (1 + 0.8 * dent));
	const sy = $derived(f('sy', 1) * swell * (1 - dent));
	const spinPivot = -FOOT;
	const skew = $derived(f('skew', 0));

	// the 10's digits, placed where the whole "10" sets them
	const digits = (() => {
		if (props.letter !== '10') return null;
		const s = new TextStyle(style);
		const w = CanvasTextMetrics.measureText('10', s).width;
		const w1 = CanvasTextMetrics.measureText('1', s).width;
		const w0 = CanvasTextMetrics.measureText('0', s).width;
		return { one: -w / 2 + w1 / 2, zero: w / 2 - w0 / 2 };
	})();

	const drawShadow = (g: PixiGraphics) => {
		g.clear();
		const up = Math.min(1, Math.max(0, lift / 14));
		if (up > 0.01) g.ellipse(f('x', 0), FOOT + 2, 22 * (1 - 0.35 * up), 4.5 * (1 - 0.35 * up)).fill({ color: INK, alpha: 0.16 * up });
	};

	onMount(() => {
		const win = props.mode === 'win';
		const speed = win ? stateBetDerived.timeScale() : 1;
		const start = performance.now();
		const plan = win && SCORE[props.letter] ? planPhrase(props.letter, T, speed, start, SCORE[props.letter]) : null;
		const total = plan?.totalMs ?? T / speed;
		if (win) claimActEnd(start + total);
		const done = setTimeout(() => props.oncomplete?.(), total);
		const ticker = app.stateApp.pixiApplication!.ticker;
		const advance = () => {
			const real = performance.now() - start;
			t = plan ? plan.authored(real) : Math.min(T, real * speed);
			if (!plan) return;
			// it answers its light at once, then stands up on the first step and sits down on the last
			const notice = real < 170 ? 0.12 * Math.sin((Math.PI * real) / 170) : 0;
			const up = Math.min(1, Math.max(0, (real - plan.hits[0]) / 110));
			const down = Math.min(1, Math.max(0, (total - real) / 260));
			swell = 1 + notice + 0.3 * up * up * (3 - 2 * up) * down * down * (3 - 2 * down);
			dent = 0;
			for (const hit of plan.hits) if (real > hit) dent = dent * 0.35 + 0.15 * Math.exp((hit - real) / 92) * Math.cos((2 * Math.PI * (real - hit)) / 215);
		};
		ticker.add(advance);
		return () => {
			clearTimeout(done);
			ticker.remove(advance);
		};
	});
</script>

<Graphics draw={drawShadow} />
<Container x={f('x', 0)} y={FOOT - lift} rotation={rockRad} scale={{ x: sx, y: sy }} skew={{ x: skew, y: 0 }}>
	<Container y={spinPivot} rotation={spinRad}>
		<Container y={-FOOT - spinPivot}>
			{#if props.letter === 'Q'}
				<Sprite anchor={0.5} key="gbQGlyph" width={SYMBOL_SIZE} height={SYMBOL_SIZE} />
			{:else if digits}
				<Container x={digits.one + f('d1x', 0)} y={-f('d1', 0)} rotation={(f('d1r', 0) * Math.PI) / 180}>
					<Text anchor={0.5} text="1" {style} />
				</Container>
				<Container x={digits.zero + f('d0x', 0)} y={-f('d0', 0)} rotation={(f('d0r', 0) * Math.PI) / 180}>
					<Text anchor={0.5} text="0" {style} />
				</Container>
			{:else}
				<Text anchor={0.5} text={props.letter} {style} />
			{/if}
		</Container>
	</Container>
</Container>
