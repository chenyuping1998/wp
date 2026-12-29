<script lang="ts" module>
	import assets from '../../game/assets';

	// The painted parts by asset key (game/assets.ts resolves them two folders under the app root). Never a
	// relative '../../../assets' from here: on the platform that is one folder above the package (preflight B15).
	const registry = assets as unknown as Record<string, { src?: string } | undefined>;
	const url = (key: string) => {
		const src = registry[key]?.src;
		if (!src) console.error(`[BarIcon] no "${key}" in game/assets.ts`);
		return src ?? '';
	};
	const ART = {
		disc: url('hhRoundBtn'),
		spin: url('hhSpinBtn'),
		buy: url('hhBuyBtn'),
		plate: url('hhReadoutPlate'),
	};
	/** the drawn icons the bar puts on its round buttons and in its menu panel (hud/icon_*.png, full colour) */
	const ICON: Record<string, string> = {
		menu: url('bbIconMenu'),
		info: url('bbIconInfo'),
		paytable: url('bbIconPayTable'),
		settings: url('bbIconSettings'),
		sfx: url('bbIconSoundOn'),
		auto: url('bbIconAutoSpin'),
		turbo: url('bbIconTurbo'),
		minus: url('bbIconDecrease'),
		plus: url('bbIconIncrease'),
	};
</script>

<script lang="ts">
	/**
	 * The bet bar's controls as small pictures for the rules page's controls guide (ui/ModalGameRules.svelte), so
	 * what the player reads matches what is on the bar (house-rules D2 item 9). 12-07: drawn with the bar's own
	 * painted kit (hud_1206/, what ui/MummyBar.svelte draws since the third review's "Low quality assets" / "Poor
	 * bet UI bar"): no code-drawn frames, no gradients.
	 *
	 *   buy                        the upright BUY BONUS sign (buy_btn.png: racing car, chequered strip, plaque) with
	 *                              `label` on the plaque in two lines as the bar writes it (twoLines: BUY / BONUS);
	 *                              the box keeps the sign's own shape (ModalGameRules gives it a taller slot)
	 *   menu, auto, turbo,         the cream round button (round_btn.png) with its drawn icon at the bar's proportion
	 *   minus, plus                (MummyBar faceIcon: the face's radius x ICON_OF_FACE). Turbo is shown off
	 *   step                       − and + side by side in one square (ModalGameRules gives the stepper one icon)
	 *   info, paytable, settings,  the menu panel's rows: the same drawn icons on the round button, so every row of the
	 *   sfx, music                 guide reads as a control; music is the panel's quaver (MummyBar drawNote, no PNG)
	 *   readout, bet               the readout plate (readout_plate.png) nine-sliced at the bar's frame depth, with the
	 *                              plate's own caption (`label`: BALANCE / BET as the bar prints them); wide or
	 *                              squarish to fit the slot the guide gives it (measured)
	 *   spin                       the red Spin button (spin_btn.png) with the two cream refresh arrows, which the bar
	 *                              draws in code as well (MummyBar drawSpinIcon / crescent)
	 *
	 * The art's numbers (disc faces, texture sizes, nine-slice margins) are slices.json's, read through
	 * game/hudSlices.svelte.ts as the bar reads them; FALLBACK only covers the instant before that file is in (the
	 * bar itself is mounted only after it, so in practice the rules page never sees it).
	 */
	import { BAR_LABEL_FONT } from '../../game/fonts';
	import { hudSlices, type SliceEntry } from '../../game/hudSlices.svelte';
	import { BONE, INK, WINE } from '../../game/palette';
	import { fieldOf, type Rect } from './mummyBarGeometry';
	import { twoLines } from '../../game/twoLines';

	type Kind =
		| 'buy'
		| 'menu'
		| 'info'
		| 'paytable'
		| 'settings'
		| 'sfx'
		| 'music'
		| 'readout'
		| 'bet'
		| 'step'
		| 'minus'
		| 'plus'
		| 'spin'
		| 'auto'
		| 'turbo';
	const { kind, label = '' }: { kind: Kind; label?: string } = $props();

	const css = (n: number) => `#${n.toString(16).padStart(6, '0')}`;
	/** the plates' captions (MummyBar CAPTION) */
	const CAPTION = css(WINE);
	/** Spin's arrows (MummyBar SPIN_MARK) */
	const SPIN_MARK = css(BONE);
	const NOTE = css(INK);
	const FONT = BAR_LABEL_FONT;

	/** slices.json (12-07 kit) for the instant before it has loaded */
	const FALLBACK = {
		round_btn: { face: 0.718, size: [709, 727] as [number, number] },
		spin_btn: { face: 0.66, size: [755, 764] as [number, number] },
		buy: [642, 839] as [number, number],
		readout_plate: { l: 108, r: 107, t: 124, b: 100, field: { l: 78, r: 79, t: 124, b: 81 }, size: [263, 272] } as SliceEntry,
	};
	const S = $derived(hudSlices.data);
	const roundE = $derived(S?.round_btn ?? FALLBACK.round_btn);
	const spinE = $derived(S?.spin_btn ?? FALLBACK.spin_btn);
	const buySize = $derived(S?.buy_btn.size ?? FALLBACK.buy);
	const plateE = $derived(S?.readout_plate ?? FALLBACK.readout_plate);

	/** MummyBar ICON_OF_FACE: a drawn icon (256 canvas, ~82 % filled) is this many face radii across */
	const ICON_OF_FACE = 1.56;
	/** mummyBarGeometry: a plate's frame (field top inset PLATE_FIELD_TOP = 18) on a 110-unit landscape plate */
	const FRAME_OF_HEIGHT = 18 / 110;

	/** a drawing of `size` texels, as large as fits a `side`-unit square, centred on (cx, cy) */
	const fit = (size: readonly number[] | undefined, cx: number, cy: number, side: number): Rect => {
		const [tw, th] = size && size[0] > 0 && size[1] > 0 ? size : [1, 1];
		const k = side / Math.max(tw, th);
		return { x: cx - (tw * k) / 2, y: cy - (th * k) / 2, w: tw * k, h: th * k };
	};

	// ── round buttons ─────────────────────────────────────────────────────────
	type Disc = Rect & { cx: number; cy: number; icon: string; size: number; key: string };
	/** a round button `side` units tall on (cx, cy) with the icon `key` on its face, sized as the bar sizes it */
	const disc = (key: string, cx: number, cy: number, side: number): Disc => {
		const box = fit(roundE.size, cx, cy, side);
		return { ...box, cx, cy, key, icon: ICON[key] ?? '', size: (box.w / 2) * roundE.face * ICON_OF_FACE };
	};
	const discs = $derived.by((): Disc[] => {
		if (kind === 'step') return [disc('minus', -25, 0, 49), disc('plus', 25, 0, 49)];
		if (kind === 'buy' || kind === 'spin' || kind === 'readout' || kind === 'bet') return [];
		return [disc(kind, 0, 0, 100)];
	});

	// ── Spin: the painted button, the bar's two refresh arrows on its face ────
	// one arrow: a hairline tail thickening to a broad head (MummyBar crescent, angles in radians, y down)
	const crescent = (r: number, a0: number, a1: number, wMax: number) => {
		const N = 28;
		const outer: string[] = [];
		const inner: string[] = [];
		for (let i = 0; i <= N; i++) {
			const k = i / N;
			const a = a0 + (a1 - a0) * k;
			const w = wMax * (0.07 + 0.93 * Math.pow(k, 0.6));
			outer.push(`${(Math.cos(a) * (r + w / 2)).toFixed(2)},${(Math.sin(a) * (r + w / 2)).toFixed(2)}`);
			inner.unshift(`${(Math.cos(a) * (r - w / 2)).toFixed(2)},${(Math.sin(a) * (r - w / 2)).toFixed(2)}`);
		}
		const span = wMax * 0.92;
		const tipA = a1 - (wMax * 1.45) / r;
		const head = [
			`${(Math.cos(a1) * (r + span)).toFixed(2)},${(Math.sin(a1) * (r + span)).toFixed(2)}`,
			`${(Math.cos(a1) * (r - span)).toFixed(2)},${(Math.sin(a1) * (r - span)).toFixed(2)}`,
			`${(Math.cos(tipA) * r).toFixed(2)},${(Math.sin(tipA) * r).toFixed(2)}`,
		];
		return [[...outer, ...inner].join(' '), head.join(' ')];
	};
	const spinBox = $derived(fit(spinE.size, 0, 0, 100));
	// MummyBar drawSpinIcon(g, spinFace * 0.52): spinFace = the button's radius x its face share
	const spinArrows = $derived.by(() => {
		const r = (spinBox.w / 2) * spinE.face * 0.52;
		return [...crescent(r, -Math.PI * 0.1, -Math.PI * 0.8, r * 0.5), ...crescent(r, Math.PI * 0.9, Math.PI * 0.2, r * 0.5)];
	});

	// ── the buy sign ──────────────────────────────────────────────────────────
	const buyBox = $derived(fit(buySize, 0, 0, 100));
	/** the plaque's caption (slices.json buy_btn.label: centre and size as fractions of the sign), two lines like the
	 *  bar: capitals ~0.7 em, a 0.25 em gap, the block 78 % of the plaque's height, each line inside 92 % of its width */
	const buyText = $derived.by(() => {
		if (kind !== 'buy' || !label) return null;
		const L = S?.buy_btn.label ?? { x: 0.499, y: 0.738, w: 0.78, h: 0.331 };
		const cx = buyBox.x + L.x * buyBox.w;
		const cy = buyBox.y + L.y * buyBox.h;
		const bw = L.w * buyBox.w;
		const bh = L.h * buyBox.h;
		const lines = twoLines(label);
		const n = lines.length;
		const ems = Math.max(1, ...lines.map((t) => [...t].reduce((a, ch) => a + emOf(ch), 0)));
		const size = Math.min((bh * 0.78) / (0.7 * n + 0.25 * (n - 1)), (bw * 0.92) / ems);
		const cap = size * 0.7;
		const gap = size * 0.25;
		const top = cy - (cap * n + gap * (n - 1)) / 2;
		return { size, cx, lines: lines.map((str, i) => ({ str, y: top + cap + i * (cap + gap) })) };
	});

	// ── readout plates: the painted plate nine-sliced in SVG ──────────────────
	// Each piece is a nested <svg> whose viewBox picks its part of the texture. The stretched pieces reach half a
	// neighbouring margin (1.7-2.4 CSS px at the guide's 2.1 rem) under the pieces drawn after them (middle → edges →
	// corners), so no hairline of the page shows where two pieces meet on a fractional pixel. The reach is set in
	// DESTINATION units and converted at each piece's own stretch: the plate's middle is only ~48 texels, drawn
	// ~1.6-2.4x, so a reach counted in texels would carry the middle out past the plate's edge.
	type Piece = Rect & { vb: string };
	const nineSlice = (b: Rect, e: SliceEntry, k: number): Piece[] => {
		const [W, H] = e.size ?? [e.l + e.r + 2, e.t + e.b + 2];
		// [destination from, to, texture from, to]
		const cols = [
			[b.x, b.x + e.l * k, 0, e.l],
			[b.x + e.l * k, b.x + b.w - e.r * k, e.l, W - e.r],
			[b.x + b.w - e.r * k, b.x + b.w, W - e.r, W],
		];
		const rows = [
			[b.y, b.y + e.t * k, 0, e.t],
			[b.y + e.t * k, b.y + b.h - e.b * k, e.t, H - e.b],
			[b.y + b.h - e.b * k, b.y + b.h, H - e.b, H],
		];
		/** a stretched span `s` reaching `d` destination units further at both ends (its texture range in step) */
		const under = (s: number[], d: number) => {
			const perTexel = (s[1] - s[0]) / Math.max(1e-6, s[3] - s[2]);
			const by = d / Math.max(1e-6, perTexel);
			return [s[0] - d, s[1] + d, s[2] - by, s[3] + by];
		};
		const midC = under(cols[1], Math.min(e.l, e.r) * k * 0.5);
		const midR = under(rows[1], Math.min(e.t, e.b) * k * 0.5);
		const piece = (c: number[], r: number[]): Piece => ({
			x: c[0],
			y: r[0],
			w: c[1] - c[0],
			h: r[1] - r[0],
			vb: `${c[2]} ${r[2]} ${c[3] - c[2]} ${r[3] - r[2]}`,
		});
		return [
			piece(midC, midR),
			piece(midC, rows[0]),
			piece(midC, rows[2]),
			piece(cols[0], midR),
			piece(cols[2], midR),
			piece(cols[0], rows[0]),
			piece(cols[2], rows[0]),
			piece(cols[0], rows[2]),
			piece(cols[2], rows[2]),
		];
	};
	/** a character's rough advance in Saira bold (capitals), CJK / Hangul full width, Arabic narrower */
	const emOf = (ch: string) =>
		/[\u1100-\u11ff\u2e80-\u9fff\uac00-\ud7af\uf900-\ufaff\uff00-\uffef]/.test(ch) ? 1 : /[\u0600-\u06ff]/.test(ch) ? 0.55 : 0.7;
	// A plate takes the shape of the slot it is given: the guide gives BALANCE a 4.6 x 2.1 rem slot and BET a square
	// one (ModalGameRules .wp-bar-plate). Measured, so BET widens by itself if its slot ever does; until the first
	// measurement BALANCE is wide and everything else square.
	let boxW = $state(0);
	let boxH = $state(0);
	const wide = $derived(
		(kind === 'readout' || kind === 'bet') && (boxW > 0 && boxH > 0 ? boxW / boxH >= 1.6 : kind === 'readout'),
	);
	const VIEW = $derived(
		kind === 'buy'
			? { x: buyBox.x, y: buyBox.y, w: buyBox.w, h: buyBox.h }
			: wide
				? { x: -66, y: -30, w: 132, h: 60 }
				: { x: -50, y: -50, w: 100, h: 100 },
	);
	const plate = $derived.by(() => {
		if (kind !== 'readout' && kind !== 'bet') return null;
		const b: Rect = wide ? { ...VIEW } : { x: -50, y: -38, w: 100, h: 76 };
		const k = (b.h * FRAME_OF_HEIGHT) / Math.max(1, plateE.field?.t ?? plateE.t);
		const f = fieldOf(b, plateE, k);
		// the caption as large as the field lets it: capitals ~40 % of its height, the word inside 92 % of its width
		const ems = [...label].reduce((a, ch) => a + emOf(ch), 0);
		const size = Math.min((f.h * 0.4) / 0.7, (f.w * 0.92) / Math.max(1, ems));
		const [W, H] = plateE.size ?? [1, 1];
		return { pieces: nineSlice(b, plateE, k), W, H, x: f.x + f.w / 2, y: f.y + f.h / 2, size };
	});
</script>

<span class="bar-icon" bind:clientWidth={boxW} bind:clientHeight={boxH}>
	<svg viewBox={`${VIEW.x} ${VIEW.y} ${VIEW.w} ${VIEW.h}`} aria-hidden="true">
		{#if kind === 'buy'}
			<image href={ART.buy} x={buyBox.x} y={buyBox.y} width={buyBox.w} height={buyBox.h} />
			{#if buyText}
				{#each buyText.lines as line, i (i)}
					<text
						x={buyText.cx}
						y={line.y}
						text-anchor="middle"
						font-family={FONT}
						font-weight="700"
						font-size={buyText.size}
						fill={NOTE}>{line.str}</text
					>
				{/each}
			{/if}
		{:else if kind === 'spin'}
			<image href={ART.spin} x={spinBox.x} y={spinBox.y} width={spinBox.w} height={spinBox.h} />
			{#each spinArrows as pts, i (i)}<polygon points={pts} fill={SPIN_MARK} />{/each}
		{:else if plate}
			{#each plate.pieces as p, i (i)}
				<svg x={p.x} y={p.y} width={p.w} height={p.h} viewBox={p.vb} preserveAspectRatio="none" overflow="hidden">
					<image href={ART.plate} x="0" y="0" width={plate.W} height={plate.H} />
				</svg>
			{/each}
			{#if label}
				<text
					x={plate.x}
					y={plate.y}
					text-anchor="middle"
					dominant-baseline="central"
					font-family={FONT}
					font-weight="700"
					font-size={plate.size}
					fill={CAPTION}>{label}</text
				>
			{/if}
		{:else}
			{#each discs as d (d.key)}
				<image href={ART.disc} x={d.x} y={d.y} width={d.w} height={d.h} />
				{#if d.icon}
					<image href={d.icon} x={d.cx - d.size / 2} y={d.cy - d.size / 2} width={d.size} height={d.size} />
				{:else if d.key === 'music'}
					<!-- the menu panel's quaver (MummyBar drawNote: 24 units, drawn at 32 beside 52-unit icons) -->
					<g
						transform={`translate(${d.cx} ${d.cy}) scale(${(d.size * 32) / 52 / 24})`}
						stroke-linecap="round"
						stroke-linejoin="round"
					>
						<ellipse cx="-4" cy="7" rx="5" ry="3.8" fill={NOTE} />
						<path d="M0.6 7 L0.6 -10 Q6 -6 8 -1" fill="none" stroke={NOTE} stroke-width="2.8" />
					</g>
				{/if}
			{/each}
		{/if}
	</svg>
</span>

<style>
	.bar-icon,
	.bar-icon > svg {
		width: 100%;
		height: 100%;
		display: block;
	}
</style>
