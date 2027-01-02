<script lang="ts">
	import { onMount } from 'svelte';
	import assets from '../../game/assets';
	import { CREW_IDLE, CREW_ONCE, crewSheetKey, drawingAt, tableFrames } from '../../game/crewSheets';
	import type { HeroId } from '../../game/featureRules';
	import { SIEGE_FX, type SiegeFx } from '../../game/siegeFx';
	import { INTRO_ART, blit, loadAtlas, loadPicture, reducedMotion, type Atlas } from '../../game/introArt';

	/**
	 * What a feature does, as a small live picture of the game's own drawings, 92 x 56 dots (the page's `--d`):
	 *   row    the survivor's tile fires along its row and the zombie's card comes down WILD
	 *   crew   the three survivors, each in turn has the floor
	 *   dawn   a WILD that stays through the night, x2 x3 x4, and doubles when the sun is up
	 *   buy    the buys, one after the other; `onstep` says which, for the price list under it
	 */
	export type Scene = 'row' | 'crew' | 'dawn' | 'buy';
	type Props = { scene: Scene; onstep?: (n: number) => void };
	const props: Props = $props();

	const W = 92;
	const H = 56;
	let canvas = $state<HTMLCanvasElement>();
	const src = (key: string) => (assets as unknown as Record<string, { src?: string } | undefined>)[key]?.src ?? '';
	const clamp = (v: number) => Math.min(1, Math.max(0, v));
	/** up fast, and settles */
	const out = (v: number) => 1 - (1 - clamp(v)) ** 3;
	/** a card turning over in hard steps, as ZombieStage turns it */
	const TURN = [1, 0.78, 0.42, 0.12, 0.12, 0.45, 0.82, 1, 1.12, 1.05, 0.98, 1];

	onMount(() => {
		const ctx = canvas?.getContext('2d');
		if (!ctx) return;
		ctx.imageSmoothingEnabled = false;
		const still = reducedMotion();
		let bits: Atlas | undefined;
		const fill = (c: string, x = 0, y = 0, w = W, h = H) => {
			ctx.fillStyle = c;
			ctx.fillRect(Math.round(x), Math.round(y), Math.round(w), Math.round(h));
		};
		const effect = (name: SiegeFx, t: number, x: number, y: number) => {
			const { frames, seconds } = SIEGE_FX[name];
			const n = Math.floor((t / 1000 / seconds) * frames);
			if (n >= 0 && n < frames) blit(ctx, bits, `zsFx_${name}${n + 1}`, x, y);
		};

		// ── row ──
		const ACT = [4, 3, 3, 3, 6, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3];
		const row = (t: number) => {
			const u = t % 4300;
			const [me, it, y] = [15, 76, 28];
			fill('#1c0618');
			blit(ctx, bits, 'card_survivor', me, y);
			const fired = 1100 + (13 / 60) * 1000;
			const hit = fired + 130;
			const flip = hit + 260;
			const back = 3900;
			const turn = (from: number) => TURN[Math.min(TURN.length - 1, Math.max(0, Math.floor((u - from) / 33)))];
			const wild = u >= flip + 130 && u < back + 130;
			const sx = u >= back ? turn(back) : u >= flip ? turn(flip) : 1;
			const hop = u >= flip && u < flip + 400 ? Math.round(-10 * Math.sin((Math.PI * (u - flip)) / 400)) : 0;
			blit(ctx, bits, wild ? 'sym_W' : 'card_zombie', it, y + hop, sx);
			if (u < hit || u >= back + 130) blit(ctx, bits, 'sym_ZO', it, y + (Math.floor(t / 420) % 2 && u < hit ? 1 : 0), u >= back ? sx : 1);
			else if (u < hit + 166) blit(ctx, bits, `zsZOh${2 + Math.min(2, Math.floor((u - hit) / 56))}`, it + 2, y);
			if (!wild) fill('#1c0618', it + 30, 0, 4, H);
			let f = ((u - 1100) / 1000) * 60;
			let n = 0;
			while (n < ACT.length - 1 && f >= ACT[n]) f -= ACT[n++];
			if (u < 1100 || n >= ACT.length - 1) blit(ctx, bits, 'sym_SVSH', me, y);
			else blit(ctx, bits, `zsSVSHa${n + 1}`, me, y);
			if (u >= fired && u < hit) {
				const x = 42 + 40 * ((u - fired) / 130);
				fill('#fc8718', x - 18, y - 2, 10, 2);
				fill('#feef6f', x - 8, y - 2, 8, 2);
			}
			effect('hitSheriff', u - hit, it - 8, y - 4);
			effect('goo', u - hit - 120, it, y + 20);
			const s = (u - hit - 166) / 1000;
			if (s >= 0 && s < 0.9) blit(ctx, bits, `zsKoZOf${(Math.floor(s * 26) % 16) + 1}`, it + 4 - 46 * s, y - 2 - 190 * s + 300 * s * s);
		};

		// ── crew ──
		const CREW: { hero: HeroId; tone: string; dim: string; x: number; y: number }[] = [
			{ hero: 'cheer', tone: '#a51551', dim: '#3a1f5c', x: 0, y: 144 },
			{ hero: 'sheriff', tone: '#cd7f03', dim: '#652c23', x: -6, y: 141 },
			{ hero: 'courier', tone: '#145b64', dim: '#46598a', x: 0, y: 144 },
		];
		const sheets: Partial<Record<HeroId, { idle?: Atlas; show?: Atlas }>> = {};
		const TURN_MS = 2400;
		const SHOW = CREW_ONCE.win_small;
		const wide = (i: number, t: number) => {
			const now = Math.floor(t / TURN_MS) % 3;
			const was = (now + 2) % 3;
			const k = out((t % TURN_MS) / 260);
			return i === now ? 20 + 32 * k : i === was ? 52 - 32 * k : 20;
		};
		const crew = (t: number) => {
			const now = Math.floor(t / TURN_MS) % 3;
			let x = 0;
			CREW.forEach(({ hero, tone, dim, x: dx, y }, i) => {
				const w = i === 2 ? W - x : Math.round(wide(i, t));
				ctx.save();
				ctx.beginPath();
				ctx.rect(x, 0, w, H);
				ctx.clip();
				fill(i === now ? tone : dim, x, 0, w, H);
				// rays behind the one whose turn it is, in hard steps
				if (i === now) for (let k = 0; k < 4; k++) fill('rgba(253, 229, 185, 0.16)', x + ((k * 14 + Math.floor(t / 120) * 2) % 56) - 6, 0, 6, H);
				const sheet = sheets[hero];
				const f = ((t % TURN_MS) / 1000) * 60 - 8;
				if (i === now && sheet?.show && f >= 0 && f < tableFrames(SHOW)) blit(ctx, sheet.show, drawingAt(SHOW, f, false), x + w / 2 + dx - 6, y);
				else blit(ctx, sheet?.idle, drawingAt(CREW_IDLE, (t / 1000) * 60 + i * 67, true), x + w / 2 + dx - 6, y);
				if (i !== now) fill('rgba(28, 6, 24, 0.45)', x, 0, w, H);
				ctx.restore();
				x += w;
				if (i < 2) fill('#1c0618', x - 1, 0, 2, H);
			});
		};

		// ── dawn ──
		let night: HTMLImageElement | undefined;
		let day: HTMLImageElement | undefined;
		const CLIMB = [[500, 'x2'], [1300, 'x3'], [2100, 'x4'], [3500, 'x8']] as const;
		const dawn = (t: number) => {
			const u = t % 5800;
			if (night) ctx.drawImage(night, 360, 78, W, H, 0, 0, W, H);
			// the light comes up from the roofs in steps
			const up = Math.round((H * clamp((u - 2900) / 480)) / 7) * 7;
			if (day && up > 0) ctx.drawImage(day, 262, 136 + H - up, W, up, 0, H - up, W, up);
			if (up > 0 && up < H) fill('#feef6f', 0, H - up, W, 2);
			const [x, y] = [37, 28];
			const step = CLIMB.findLast(([from]) => u >= from);
			const since = step ? u - step[0] : 9999;
			const hop = since < 260 ? Math.round(-7 * Math.sin((Math.PI * since) / 260)) : 0;
			const down = u < 300 ? Math.round(-60 * (1 - out(u / 300))) : 0;
			blit(ctx, bits, 'sym_W', x, y + hop + down);
			if (since < 70) fill('rgba(253, 253, 253, 0.55)', x - 30, y - 22 + hop, 60, 44);
			if (step) {
				const big = since < 90 ? 2 : 1;
				blit(ctx, bits, step[1], x + 32, y + 6 + hop, big, big);
			}
		};

		// ── buy ──
		const PICTURES = ['zsBuyAlarm', 'zsBuyRescue', 'zsBuyBonus', 'zsBuySuper', 'zsBuyMega'];
		const LAMP = ['#b31217', '#3260c2', '#3a1f5c', '#46598a', '#8f3e1e'];
		const prints: (HTMLImageElement | undefined)[] = [];
		const BUY_MS = 1700;
		let told = -1;
		const buy = (t: number) => {
			const n = Math.floor(t / BUY_MS) % PICTURES.length;
			const u = t % BUY_MS;
			if (n !== told) props.onstep?.((told = n));
			fill('#2e2436');
			// two beams of the alarm go round behind the picture
			for (let k = 0; k < 2; k++) {
				const a = t / 700 + k * Math.PI;
				ctx.fillStyle = LAMP[n];
				ctx.beginPath();
				ctx.moveTo(W / 2, H / 2);
				ctx.lineTo(W / 2 + Math.cos(a - 0.38) * 80, H / 2 + Math.sin(a - 0.38) * 80);
				ctx.lineTo(W / 2 + Math.cos(a + 0.38) * 80, H / 2 + Math.sin(a + 0.38) * 80);
				ctx.fill();
			}
			const print = prints[n];
			if (!print) return;
			const enter = out(u / 240);
			const leave = clamp((u - (BUY_MS - 140)) / 140) ** 2;
			const shake = u > 240 && u < 420 ? (Math.floor(u / 45) % 2 ? 1 : -1) : 0;
			ctx.drawImage(print, Math.round((W - print.width) / 2), Math.round((H - print.height) / 2 + 70 * (1 - enter) - 70 * leave) + shake);
		};

		const keep = <T,>(from: Promise<T>, to: (got: T) => void) => void from.then(to, () => {});
		if (props.scene !== 'crew') keep(loadAtlas(INTRO_ART.bits), (a) => (bits = a));
		if (props.scene === 'dawn') {
			keep(loadPicture(src('zsSceneFg')), (p) => (night = p));
			keep(loadPicture(src('zsSceneDawn')), (p) => (day = p));
		}
		if (props.scene === 'buy') PICTURES.forEach((key, i) => keep(loadPicture(src(key)), (p) => (prints[i] = p)));
		if (props.scene === 'crew')
			for (const { hero } of CREW) {
				const slot: { idle?: Atlas; show?: Atlas } = (sheets[hero] = {});
				keep(loadAtlas(src(crewSheetKey(hero, 'idle_blink'))), (a) => (slot.idle = a));
				keep(loadAtlas(src(crewSheetKey(hero, 'win_small'))), (a) => (slot.show = a));
			}
		const play = { row, crew, dawn, buy }[props.scene];
		let raf = 0;
		const start = performance.now();
		const tick = (now: number) => {
			raf = requestAnimationFrame(tick);
			ctx.clearRect(0, 0, W, H);
			play(still ? 2600 : now - start);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});
</script>

<div class="window" aria-hidden="true"><canvas bind:this={canvas} width={W} height={H}></canvas><b></b></div>

<style lang="scss">
	@function dots($n) {
		@return calc(var(--d) * #{$n});
	}
	.window {
		position: relative;
		flex: none;
		width: calc(var(--d) * (92 - 2 * var(--cut, 0)));
		height: dots(56);
		overflow: hidden;
		background: var(--zs-ui-ink-deep);
	}
	canvas { position: absolute; top: 0; left: calc(var(--d) * var(--cut, 0) * -1); width: dots(92); height: dots(56); image-rendering: pixelated; }
	/* its sunken frame, over everything in it */
	b { position: absolute; inset: 0; box-shadow: inset 0 0 0 var(--d) var(--zs-ui-ink-deep), inset 0 0 0 dots(2) #6e6e79, inset 0 0 0 dots(3) var(--zs-ui-ink-deep); }
</style>
