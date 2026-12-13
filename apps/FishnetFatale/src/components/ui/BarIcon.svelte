<script lang="ts">
	import { BAR_KIT, type KitSprite } from '../../game/barKit';
	import { twoLines } from '../../game/twoLines';
	import { BAR_FONT } from '../../game/fonts';
	/**
	 * The bet bar's controls as small inline SVGs for the rules page's controls guide, so what the player reads
	 * matches what is on the bar. 2026-12-09: the bar is Sumo Monkey / Hairpin Heat v14's arrangement
	 * (ui/MummyBar.svelte): the upright BUY BONUS sign, round buttons, readout plates. Each icon is the bar's OWN
	 * kit drawing (game/barKit.ts: the same PNG files, so painting the kit repaints the guide) with the marks the
	 * bar draws on it — copies of MummyBar's drawMenuIcon / drawSign / drawSpinIcon / drawBolt maths, at the
	 * kit's face size. The menu panel's rows (info, pay table, settings, the two sliders) show the kit's painted row
	 * icons on the kit's round face (12-13: no code-drawn backing, no typed or emoji glyphs).
	 */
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
		| 'minus'
		| 'plus'
		| 'spin'
		| 'auto'
		| 'turbo';
	const { kind, label = '' }: { kind: Kind; label?: string } = $props();

	const C = BAR_KIT.colors;
	const hex = (c: number) => `#${c.toString(16).padStart(6, '0')}`;
	// the bar's face from game/fonts (Arial / Tahoma first in Vietnamese)

	/** a kit drawing fitted so its OPAQUE shape is `w` wide, centred on 0,0: the <image> box and the viewBox */
	const fit = (e: KitSprite, w: number) => {
		const ow = e.size[0] - e.pad.l - e.pad.r;
		const oh = e.size[1] - e.pad.t - e.pad.b;
		const k = w / Math.max(1, ow);
		const h = oh * k;
		return { k, h, x: -w / 2 - e.pad.l * k, y: -h / 2 - e.pad.t * k, iw: e.size[0] * k, ih: e.size[1] * k, view: `${-w / 2} ${-h / 2} ${w} ${h}` };
	};

	// ── round buttons: 100 units across, the face's radius from the kit ──
	const disc = fit(BAR_KIT.round, 100);
	const F = (BAR_KIT.round.face * BAR_KIT.round.size[0] * disc.k) / 2;
	// one refresh arrow: hairline tail thickening to a broad head (MummyBar crescent)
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
	const refresh = (r: number) => [...crescent(r, -Math.PI * 0.1, -Math.PI * 0.8, r * 0.5), ...crescent(r, Math.PI * 0.9, Math.PI * 0.2, r * 0.5)];
	const arrows = refresh(F * 0.62);
	const playR = F * 0.62 * 0.42;
	const BOLT = [0.12, -1, 0.62, -1, 0.22, -0.18, 0.58, -0.18, -0.32, 1, -0.06, 0.14, -0.44, 0.14];
	const bolt = Array.from({ length: BOLT.length / 2 }, (_, i) => `${BOLT[i * 2] * F * 0.78},${BOLT[i * 2 + 1] * F * 0.78}`).join(' ');
	const MENU_BARS = [-F * 0.4, 0, F * 0.4];
	const signQ = F * 0.55;

	// ── readout plates: 120 units across ──
	const plate = fit(BAR_KIT.plate, 120);
	const pf = BAR_KIT.plate.field;
	const field = {
		x0: plate.x + pf.l * plate.k,
		x1: plate.x + plate.iw - pf.r * plate.k,
		y0: plate.y + pf.t * plate.k,
		y1: plate.y + plate.ih - pf.b * plate.k,
	};

	// ── the buy sign: 100 units across, BUY / BONUS on the kit's label band ──
	const sign = fit(BAR_KIT.buy, 100);
	const L = BAR_KIT.buy.label;
	const band = { x: sign.x + L.x * sign.iw, y: sign.y + L.y * sign.ih, w: L.w * sign.iw, h: L.h * sign.ih };
	const lines = $derived(kind === 'buy' ? (BAR_KIT.buy.lines > 1 ? twoLines(label) : [label]) : []);
	const buyFs = $derived(
		Math.min((band.h * 0.9) / (lines.length * 1.05), (band.w * 0.92) / Math.max(1, ...lines.map((l) => l.length * 0.64))),
	);

	// the bar's painted icon for a round button (BAR_KIT.icons, drawn across the face as MummyBar's faceIcon), or null
	const PAINTED: Partial<Record<Kind, keyof typeof BAR_KIT.icons>> = { menu: 'menu', minus: 'minus', plus: 'plus', spin: 'spin', auto: 'auto', turbo: 'turbo' };
	const painted = $derived(PAINTED[kind] ? (BAR_KIT.icons[PAINTED[kind]]?.src ?? null) : null);

	// the menu panel's painted row icons (MummyBar menuRows / the two sliders). 12-13 (A5): music has its painted note
	// too - the rules page showed a typed music-note glyph there, the only emoji a player could see
	const ROW_ICON: Partial<Record<Kind, string | undefined>> = {
		info: BAR_KIT.icons.info?.src,
		paytable: BAR_KIT.icons.paytable?.src,
		settings: BAR_KIT.icons.settings?.src,
		sfx: BAR_KIT.icons.sound?.src,
		music: BAR_KIT.icons.music?.src,
	};
	// text fallbacks if a row icon's file were missing (plain letters, never emoji)
	const GLYPH: Partial<Record<Kind, string>> = { info: 'i', paytable: '≡' };
	const view = $derived(
		kind === 'readout' || kind === 'bet' ? plate.view : kind === 'buy' ? sign.view : disc.view,
	);
</script>

<svg viewBox={view} aria-hidden="true" class="bar-icon">
	{#if kind === 'buy'}
		<image href={BAR_KIT.buy.src} x={sign.x} y={sign.y} width={sign.iw} height={sign.ih} />
		{#each lines as line, i (i)}
			<text
				x={band.x + band.w / 2}
				y={band.y + band.h / 2 + (i - (lines.length - 1) / 2) * buyFs * 1.05}
				text-anchor="middle"
				dominant-baseline="central"
				font-family={BAR_FONT}
				font-weight="400"
				font-size={buyFs}
				fill={hex(C.buyLabel)}>{line}</text
			>
		{/each}
	{:else if kind === 'readout' || kind === 'bet'}
		<!-- a readout plate: its caption over a figure (BET is the same plate, pressable on the bar) -->
		<image href={BAR_KIT.plate.src} x={plate.x} y={plate.y} width={plate.iw} height={plate.ih} />
		<text
			x={(field.x0 + field.x1) / 2}
			y={field.y0 + (field.y1 - field.y0) * 0.3}
			text-anchor="middle"
			dominant-baseline="central"
			font-family={BAR_FONT}
			font-weight="700"
			font-size={Math.min(13, ((field.x1 - field.x0) * 0.9) / Math.max(1, label.length * 0.66))}
			fill={hex(C.caption)}>{label}</text
		>
		<rect x={-24} y={field.y0 + (field.y1 - field.y0) * 0.58} width="48" height="8" rx="4" fill={hex(C.figure)} />
	{:else if kind === 'info' || kind === 'paytable' || kind === 'settings' || kind === 'sfx' || kind === 'music'}
		<!-- a row of the menu panel: its painted icon (white chrome, made for the menu's navy field) on the kit's navy
		     round face, so it reads on the rules page's light paper. 12-13 (A21): it sat on a code-drawn cream square
		     with a red rim (Hypno's colours) where the white icons all but vanished -->
		<image href={BAR_KIT.round.src} x={disc.x} y={disc.y} width={disc.iw} height={disc.ih} />
		{#if ROW_ICON[kind]}
			<image href={ROW_ICON[kind]} x={-F * 0.78} y={-F * 0.78} width={F * 1.56} height={F * 1.56} />
		{:else if kind === 'sfx'}
			<g transform="scale(2.1)" fill={hex(C.panelText)} stroke={hex(C.panelText)}>
				<polygon points="-11,-4 -6,-4 0,-10 0,10 -6,4 -11,4" stroke="none" />
				<path d="M 6.02 -3.75 A 5.5 5.5 0 0 1 6.02 3.75" fill="none" stroke-width="2.4" stroke-linecap="round" />
				<path d="M 9.32 -6.82 A 10 10 0 0 1 9.32 6.82" fill="none" stroke-width="2.4" stroke-linecap="round" />
			</g>
		{:else}
			<text x="0" y="3" text-anchor="middle" dominant-baseline="middle" font-family={BAR_FONT} font-weight="400" font-size="52" fill={hex(C.panelText)}
				>{GLYPH[kind]}</text
			>
		{/if}
	{:else}
		<!-- a round button: the kit's disc, the bar's mark on its face -->
		<image href={(kind === 'spin' ? BAR_KIT.spin : BAR_KIT.round).src} x={disc.x} y={disc.y} width={disc.iw} height={disc.ih} />
		{#if painted}
			<image href={painted} x={-F * 0.78} y={-F * 0.78} width={F * 1.56} height={F * 1.56} />
		{:else if kind === 'menu'}
			{#each MENU_BARS as y (y)}
				<rect x={-F * 0.6} y={y - F * 0.09} width={F * 1.2} height={F * 0.18} rx={F * 0.09} fill={hex(C.icon)} />
			{/each}
		{:else if kind === 'minus' || kind === 'plus'}
			<g stroke={hex(C.icon)} stroke-width={F * 0.24} stroke-linecap="round">
				<line x1={-signQ} y1="0" x2={signQ} y2="0" />
				{#if kind === 'plus'}<line x1="0" y1={-signQ} x2="0" y2={signQ} />{/if}
			</g>
		{:else if kind === 'spin' || kind === 'auto'}
			{#each arrows as pts, i (i)}<polygon points={pts} fill={hex(C.icon)} />{/each}
			{#if kind === 'auto'}
				<polygon points={`${-playR * 0.55},${-playR} ${playR * 0.95},0 ${-playR * 0.55},${playR}`} fill={hex(C.icon)} />
			{/if}
		{:else}
			<polygon points={bolt} fill={hex(C.icon)} />
		{/if}
	{/if}
</svg>

<style>
	.bar-icon {
		width: 100%;
		height: 100%;
		display: block;
		overflow: visible;
	}
</style>
