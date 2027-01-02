<script lang="ts" module>
	/** The paying symbol whose WAY is scored: a key that changes when another symbol takes its turn, and its cells. */
	export type ScoreWin = { key: string; positions: { reel: number; row: number }[] };
</script>

<script lang="ts">
	/**
	 * THE WAY, WRITTEN AS A PHRASE OF MUSIC (2026-12-19, task: strengthen the ways presentation — the club had none
	 * beyond the dimming and the plate — and make it unlike Spray Monkey's aerosol line and Jade Teahouse's gold brush
	 * with vermilion rings).
	 *
	 * A ways win has no line (WinWays explains why we do not invent one). It has reels read left to right, and on
	 * each reel one or more paying cells — and every combination of them pays. Written in notation that is exactly a
	 * phrase of beamed chords:
	 *
	 *   the chord   each paying cell on a reel gets a note head in its lower right corner; a reel's heads share one
	 *               stem (one head = a single note, three heads = a triad), so the player reads "how many ways" as
	 *               how full each chord is
	 *   the beam    consecutive reels' stems are tied by a beam, written left to right with the reveal
	 *   writing     a head drops onto its cell (pops a little large, settles), the stem draws up, then the beam
	 *               reaches across to the next chord — never ahead of a reel that has not lit
	 *   the play    once the phrase is written it is PLAYED once, from the next beat: each chord bobs in turn on the
	 *               band's swung eighth notes, then everything holds still
	 *   drying      it settles a little lighter after a second; when the plate turns to the next symbol the phrase
	 *               fades and the next one is written
	 *
	 * Thin brass lines over a faint dark shadow, normal blending, no glow, no particles. Graphics only, redrawn per
	 * frame (a handful of shapes).
	 */
	import { onMount } from 'svelte';
	import { getContextApp, getContextParent } from 'pixi-svelte';
	import { Container, Graphics } from 'pixi.js';
	import { stateBetDerived } from 'state-shared';
	import { BOARD_DIMENSIONS, SYMBOL_SIZE, REEL_PADDING } from '../game/constants';
	import { beatAtOrAfter, beatMs, ctxNow, heardPerf, musicLive, musicSwing } from '../game/musicClock';

	type Props = {
		/** the symbol being scored; undefined lets every phrase fade away */
		win: ScoreWin | undefined;
		/** how many reels the reveal has reached (WinWays.revealedReels) */
		reach: number;
	};
	const props: Props = $props();
	const app = getContextApp();
	const parent = getContextParent();

	const S = SYMBOL_SIZE;
	const BRASS = 0xf0c56a;
	const CREAM = 0xfff1cf;
	const SHADOW = 0x140c06;
	const HEAD_RX = S * 0.056;
	const HEAD_RY = S * 0.04;
	const HEAD_TILT = -0.38;
	const STEM_UP = S * 0.56;
	const BEAM = 4.2;
	const POP_MS = 220;
	const STEM_MS = 170;
	const BEAM_MS = 200;
	const FADE_MS = 280;

	type Pt = { x: number; y: number };
	const centre = (reel: number, row: number): Pt => ({ x: S * (reel + REEL_PADDING), y: (row - 0.5) * S });
	const clamp = (u: number) => Math.max(0, Math.min(1, u));
	const smooth = (u: number) => { const v = clamp(u); return v * v * (3 - 2 * v); };
	const easeOut = (u: number) => 1 - (1 - clamp(u)) ** 2.4;
	/** a head's pop: in large, settles (0 → 1.3 → 1) */
	const pop = (u: number) => (u <= 0 ? 0 : u < 0.55 ? 1.3 * easeOut(u / 0.55) : 1.3 - 0.3 * smooth((u - 0.55) / 0.45));

	type Chord = { reel: number; heads: Pt[]; stemX: number; bottom: number; top: number; litAt: number | null };
	type Phrase = { key: string; chords: Chord[]; born: number; fadeFrom: number | null; doneAt: number | null; playFrom: number | null };
	let phrases: Phrase[] = [];

	function build(win: ScoreWin): Phrase | null {
		const byReel = new Map<number, number[]>();
		for (const p of win.positions) {
			if (p.row < 1 || p.row > BOARD_DIMENSIONS.y) continue;
			if (!byReel.has(p.reel)) byReel.set(p.reel, []);
			byReel.get(p.reel)!.push(p.row);
		}
		const reels = [...byReel.keys()].sort((a, b) => a - b);
		if (reels.length < 2) return null;
		const chords = reels.map((reel) => {
			const heads = byReel.get(reel)!.sort((a, b) => a - b).map((row) => {
				const c = centre(reel, row);
				return { x: c.x + S * 0.27, y: c.y + S * 0.33 };
			});
			const stemX = heads[0].x + HEAD_RX * 0.86;
			const bottom = Math.max(...heads.map((h) => h.y)) - HEAD_RY * 0.3;
			const top = Math.min(...heads.map((h) => h.y)) - STEM_UP;
			return { reel, heads, stemX, bottom, top, litAt: null as number | null };
		});
		return { key: win.key, chords, born: performance.now(), fadeFrom: null, doneAt: null, playFrom: null };
	}

	function head(g: Graphics, at: Pt, scale: number, dy: number, alpha: number) {
		if (scale <= 0.01) return;
		const pts: number[] = [];
		const c = Math.cos(HEAD_TILT), s = Math.sin(HEAD_TILT);
		for (let k = 0; k < 14; k++) {
			const a = (k / 14) * Math.PI * 2;
			const x = Math.cos(a) * HEAD_RX * scale, y = Math.sin(a) * HEAD_RY * scale;
			pts.push(at.x + x * c - y * s, at.y + dy + x * s + y * c);
		}
		g.poly(pts.map((v, i) => v + (i % 2 ? 1.6 : 0.8))).fill({ color: SHADOW, alpha: alpha * 0.4 });
		g.poly(pts).fill({ color: BRASS, alpha });
		g.circle(at.x - HEAD_RX * 0.35 * scale, at.y + dy - HEAD_RY * 0.35 * scale, 1.4 * scale).fill({ color: CREAM, alpha: alpha * 0.8 });
	}

	function draw(g: Graphics, p: Phrase, now: number, speed: number, alpha: number) {
		const live = musicLive();
		const playFrom = p.playFrom;
		/** when chord i is played: the band's swung eighths, or evenly */
		const eighth = (i: number) => (live ? beatMs() * (Math.floor(i / 2) + (i % 2 ? musicSwing() : 0)) : i * 170);
		p.chords.forEach((ch, i) => {
			if (ch.litAt === null) return;
			const age = (now - ch.litAt) * speed;
			// the play-through: each chord bobs once, in turn, on the eighth notes
			let bob = 0;
			if (playFrom !== null) {
				const u = ((now - playFrom) * speed - eighth(i)) / 260;
				if (u > 0 && u < 1) bob = Math.sin(Math.PI * u) * (1 - 0.3 * u);
			}
			const dy = -5 * bob;
			// the stem, drawn up from the lowest head
			const st = easeOut((age - 60) / STEM_MS);
			if (st > 0) {
				const y1 = ch.bottom + dy;
				const y2 = ch.bottom + (ch.top - ch.bottom) * st + dy;
				g.moveTo(ch.stemX + 1.2, y1 + 1.2).lineTo(ch.stemX + 1.2, y2 + 1.2).stroke({ width: 2.2, color: SHADOW, alpha: alpha * 0.35 });
				g.moveTo(ch.stemX, y1).lineTo(ch.stemX, y2).stroke({ width: 1.8, color: BRASS, alpha });
			}
			// the beam over to the next chord, once this stem is up and the next reel has lit
			const next = p.chords[i + 1];
			if (next && next.litAt !== null) {
				const bt = easeOut(((now - Math.max(ch.litAt + (60 + STEM_MS) / speed, next.litAt)) * speed) / BEAM_MS);
				if (bt > 0) {
					let bobNext = 0;
					if (playFrom !== null) {
						const u = ((now - playFrom) * speed - eighth(i + 1)) / 260;
						if (u > 0 && u < 1) bobNext = Math.sin(Math.PI * u) * (1 - 0.3 * u);
					}
					const ax = ch.stemX, ay = ch.top + dy;
					const bx = ax + (next.stemX - ax) * bt, by = ay + (next.top - 5 * bobNext - ay) * bt;
					g.poly([ax, ay + 1.5, bx, by + 1.5, bx, by + BEAM + 1.5, ax, ay + BEAM + 1.5]).fill({ color: SHADOW, alpha: alpha * 0.3 });
					g.poly([ax - 0.9, ay, bx + 0.9, by, bx + 0.9, by + BEAM, ax - 0.9, ay + BEAM]).fill({ color: BRASS, alpha });
				}
			}
			// the heads, popping in one after another down the chord
			ch.heads.forEach((h, k) => head(g, h, pop((age - k * 40) / POP_MS) * (1 + 0.12 * bob), dy, alpha));
		});
	}

	onMount(() => {
		const layer = new Container();
		layer.label = 'win score';
		parent.addToParent(layer);
		const g = new Graphics();
		layer.addChild(g);
		const tick = () => {
			const now = performance.now();
			const speed = Math.max(1, stateBetDerived.timeScale());
			const win = props.win;
			if (win && (!phrases.length || phrases[phrases.length - 1].key !== win.key || phrases[phrases.length - 1].fadeFrom !== null)) {
				for (const p of phrases) p.fadeFrom ??= now;
				const p = build(win);
				if (p) phrases.push(p);
			}
			if (!win) for (const p of phrases) p.fadeFrom ??= now;
			g.clear();
			for (const p of phrases) {
				for (const ch of p.chords) if (ch.litAt === null && ch.reel < props.reach) ch.litAt = now;
				const last = p.chords[p.chords.length - 1];
				if (p.doneAt === null && last.litAt !== null) {
					p.doneAt = last.litAt + (60 + STEM_MS + BEAM_MS) / speed;
					// from the first beat after the ink is down
					const wait = p.doneAt - now;
					const beat = beatAtOrAfter(ctxNow() + wait / 1000);
					p.playFrom = beat === null ? p.doneAt + 260 : heardPerf(beat);
				}
				const settled = p.doneAt !== null ? 1 - 0.25 * smooth(((now - p.doneAt) * speed - 1200) / 500) : 1;
				const fade = p.fadeFrom === null ? 1 : 1 - smooth(((now - p.fadeFrom) * speed) / FADE_MS);
				if (fade > 0) draw(g, p, now, speed, 0.95 * settled * fade);
			}
			phrases = phrases.filter((p) => p.fadeFrom === null || (now - p.fadeFrom) * speed <= FADE_MS);
		};
		const ticker = app.stateApp.pixiApplication!.ticker;
		ticker.add(tick);
		return () => {
			ticker.remove(tick);
			phrases = [];
			layer.destroy({ children: true });
		};
	});
</script>
