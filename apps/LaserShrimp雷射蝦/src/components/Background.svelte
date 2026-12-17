<script lang="ts">
	import { onMount } from 'svelte';
	import { Tween } from 'svelte/motion';
	import { cubicInOut } from 'svelte/easing';
	import { Container, Graphics, Sprite } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { getContext } from '../game/context';
	import { clamp01, ease, lerp } from '../game/motion';

	const context = getContext();
	const ART = { width: 1672, height: 941 };
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const cover = $derived(Math.max(canvas.width / ART.width, canvas.height / ART.height));
	const portrait = $derived(canvas.height > canvas.width);
	const free = new Tween(0, { duration: 900, easing: cubicInOut });
	let motion = $state(false);
	let seconds = $state(0);
	let spinBubbles = $state.raw<number[]>([]);

	context.eventEmitter.subscribeOnMount({
		castPlay: ({ name }) => {
			if (name === 'crouch' && motion) spinBubbles = [...spinBubbles.slice(-1), seconds];
		},
	});

	$effect(() => {
		const target = context.stateGame.gameType === 'freegame' ? 1 : 0;
		if (motion) free.target = target;
		else void free.set(target, { duration: 0 });
	});

	onMount(() => {
		const preference = window.matchMedia('(prefers-reduced-motion: reduce)');
		let frame = 0;
		let previous: number | undefined;
		const tick = (now: number) => {
			seconds += Math.min(65, now - (previous ?? now)) / 1000;
			previous = now;
			frame = requestAnimationFrame(tick);
		};
		const sync = () => {
			cancelAnimationFrame(frame);
			previous = undefined;
			motion = !preference.matches;
			if (motion) frame = requestAnimationFrame(tick);
			else {
				seconds = 0;
				spinBubbles = [];
			}
		};
		sync();
		preference.addEventListener('change', sync);
		return () => {
			cancelAnimationFrame(frame);
			preference.removeEventListener('change', sync);
		};
	});

	function placeArt(deep: boolean) {
		const anchor = { x: portrait ? (deep ? .544 : .56) : .5, y: .5 };
		const scale = cover * 1.035;
		return {
			anchor, scale, width: ART.width * scale, height: ART.height * scale,
			x: canvas.width / 2,
			y: canvas.height / 2,
		};
	}

	const baseArt = $derived(placeArt(false));
	const freeArt = $derived(placeArt(true));
	const waterTime = $derived(Math.floor(seconds * 30) / 30);
	const yardLights = [[.063,.093],[.113,.396],[.318,.225],[.573,.588],[.876,.155],[.924,.850]];
	const deepLights = [[.176,.393],[.331,.294],[.578,.344],[.843,.395]];
	const plumes = [
		{ x: .054, deepX: .083, releaseY: .99, rise: 1.08, count: 10, spread: .037, size: 1.08, speed: .106 },
		{ x: .25, deepX: .19, releaseY: .87, rise: .94, count: 8, spread: .048, size: .80, speed: .088 },
		{ x: .39, deepX: .39, releaseY: .98, rise: .48, count: 7, spread: .078, size: .84, speed: .151 },
		{ x: .70, deepX: .77, releaseY: .92, rise: .97, count: 8, spread: .046, size: .76, speed: .094 },
		{ x: .935, deepX: .912, releaseY: 1.02, rise: 1.14, count: 11, spread: .040, size: 1.24, speed: .101 },
	];
	const schools = [
		{ y: .159, deepY: .122, count: 7, facing: 1, pace: .074, size: .87 },
		{ y: .288, deepY: .247, count: 6, facing: -1, pace: .096, size: .68 },
		{ y: .719, deepY: .694, count: 8, facing: 1, pace: .075, size: .67 },
		{ y: .820, deepY: .773, count: 5, facing: -1, pace: .085, size: 1.34 },
	];
	const deepSchool = { y: .56, deepY: .075, count: 6, facing: -1, pace: .059, size: .76 };

	function mixColor(from: number, to: number, t: number) {
		const r = Math.round(lerp(from >> 16, to >> 16, t));
		const g = Math.round(lerp((from >> 8) & 255, (to >> 8) & 255, t));
		const b = Math.round(lerp(from & 255, to & 255, t));
		return (r << 16) | (g << 8) | b;
	}

	function drawBubble(g: PixiGraphics, x: number, y: number, r: number, wobble: number, color: number, alpha: number, unit: number) {
		g.ellipse(x, y, r * (1 + wobble), r * (1.12 - wobble))
			.stroke({ color, alpha, width: Math.max(.9, 1.23 * unit) });
		g.ellipse(x - r * (.36 + wobble), y - r * .49, r * .29, r * .19)
			.fill({ color: 0xf1ffff, alpha: alpha * .90 });
		if (r > 4.1) g.ellipse(x + r * .31, y + r * .42, r * .20, r * .12).fill({ color, alpha: alpha * .35 });
	}

	function drawSchool(g: PixiGraphics, school: (typeof schools)[number], group: number, t: number, deep: number, unit: number, opacity: number) {
		if (opacity < .01) return;
		const { width: w, height: h } = canvas;
		const { facing } = school;
		const p = (t * school.pace + group * .269 + .13) % 1;
		const lead = .5 + facing * (1.67 * p - .835);
		const depth = lerp(school.y, school.deepY, deep) + .033 * Math.sin(p * Math.PI * 2 + group * .83);
		const hue = mixColor(0x053c48, 0x263453, deep);
		for (let i = 0; i < school.count; i++) {
			const offset = i * .027 + .010 * Math.sin(t * 1.32 + i * 1.43);
			const x = w * (lead - facing * offset);
			const swim = t * (7.9 + (i % 3) * .31) - i * .87;
			const y = h * (depth + (i % 3 - 1) * .018 + Math.sin(t * 1.86 + i * 1.29) * .009);
			const r = Math.max(3, (6.2 + i % 4 * 1.34) * school.size * unit);
			if (x < -r * 2 || x > w + r * 2) continue;
			const tail = Math.sin(swim);
			const pitch = r * (.17 * Math.cos(p * Math.PI * 2 + group * .83) + tail * .085);
			const ink = { color: hue, alpha: opacity * (.42 + .22 * school.size) };
			g.moveTo(x + facing * r, y + pitch)
				.quadraticCurveTo(x + facing * r * .24, y - r * .78, x - facing * r * .94, y - pitch)
				.quadraticCurveTo(x + facing * r * .18, y + r * .66, x + facing * r, y + pitch).fill(ink);
			const back = x - facing * r * (1.65 + .20 * tail);
			const fin = r * (.49 + .17 * Math.abs(tail));
			g.poly([x - facing * r * .75, y - pitch, back, y - pitch - fin, x - facing * r * 1.44,
				y - pitch + r * tail * .23, back, y - pitch + fin]).fill(ink);
			if (deep > .12 && i % 2 === 0) {
				g.ellipse(x + facing * r * .52, y + pitch * .4, Math.max(.78, r * .13), r * .12)
					.fill({ color: 0xcad4ff, alpha: deep * opacity * (.24 + .17 * tail ** 2) });
			}
		}
	}

	function drawLamps(g: PixiGraphics, time: number, deep: boolean, weight: number) {
		if (weight < .01) return;
		const art = deep ? freeArt : baseArt;
		const lights = deep ? deepLights : yardLights;
		const color = deep ? 0xbbc7ff : 0xffd38c;
		lights.forEach(([u, v], index) => {
			const breath = .27 + .73 * ((1 + Math.sin(time * (1.5 + (index % 3) * .24) - index * .79)) / 2) ** 1.45;
			const x = art.x + (u - art.anchor.x) * art.width;
			const y = art.y + (v - art.anchor.y) * art.height;
			for (let ring = 3; ring > 0; ring--) {
				const r = (10 + ring * 16) * art.scale * (.84 + .37 * breath);
				g.circle(x, y, r).fill({ color, alpha: .126 * breath * weight });
			}
		});
	}

	function drawWater(g: PixiGraphics) {
		if (!motion) return;
		const t = waterTime;
		const { width: w, height: h } = canvas;
		const deep = free.current;
		const unit = Math.min(w, h) / 548;
		const water = mixColor(0xa4fff0, 0xc2b9ff, deep);
		// Fixed light paths brighten at different times without moving the backdrop.
		for (const [index, edge] of [.11, .37, .82].entries()) {
			const glow = .35 + .65 * ((1 + Math.sin(t * (.82 + .19 * index) + index * 2)) / 2) ** 2;
			const reach = h * (index === 2 ? .46 : .35);
			const x = w * edge;
			const fall = w * (portrait ? .17 : .09);
			for (let layer = 0; layer < 4; layer++) {
				const portion = layer / 4;
				g.poly([x - w * .019, 0, x + w * (.036 - layer * .005), 0,
					x - fall * (1 - portion) + w * .025, reach * (1 - portion),
					x - fall * (1 - portion) - w * .033, reach * (1 - portion)])
					.fill({ color: water, alpha: glow * (.013 + deep * .005) });
			}
		}
		drawLamps(g, t, false, 1 - deep);
		drawLamps(g, t, true, deep);

		for (const [lane, plume] of plumes.entries()) {
			for (let i = 0; i < plume.count; i++) {
				const pace = plume.speed * (1 + .17 * (i % 3));
				const p = (t * pace + i / plume.count + lane * .147 + .025 * Math.sin(i * 2.13)) % 1;
				const bend = Math.sin(i * 2.09 + p * 7.3) * plume.spread * (.32 + .68 * p);
				const x = w * (lerp(plume.x, plume.deepX, deep) + bend + p * .019);
				const y = h * (plume.releaseY - plume.rise * (.87 * p + .13 * p * p));
				const size = .78 + .15 * (i % 5) + .21 * p;
				const r = Math.max(1.7, 5.5 * unit * plume.size * size);
				const squash = Math.sin(p * 12 + i) * .13;
				const alpha = Math.sin(Math.PI * p) ** .71 * (.48 + .17 * plume.size);
				if (y > -r && y < h + r) drawBubble(g, x, y, r, squash, water, alpha, unit);
			}
		}

		// A short release from each side answers the reels without moving the set.
		for (const start of spinBubbles) {
			const age = t - start;
			if (age < 0 || age > 2.4) continue;
			for (const side of [-1, 1]) for (let i = 0; i < 5; i++) {
				const p = clamp01((age - i * .078) / (1.56 + i * .13));
				if (p <= 0 || p >= 1) continue;
				const x = w * (.5 + side * (.341 + Math.sin(i * 2.39 + p * 7) * (.012 + .028 * p)));
				const y = h * (.899 - (.245 + i * .019) * (1 - (1 - p) ** 1.24));
				const r = Math.max(1.6, (3.1 + i % 3 * 1.8) * unit);
				const alpha = ease(p / .18) * (1 - ease((p - .62) / .38)) * .51;
				drawBubble(g, x, y, r, Math.sin(p * 14 + i) * .11, water, alpha, unit);
			}
		}

		// Suspended grains move sideways, which makes the current visible in the
		// open water even while the board hides the middle of the background.
		for (let i = 0; i < 25; i++) {
			const progress = (t * (.095 + i % 4 * .014) + i * .377) % 1;
			const x = w * (i % 2 ? progress : 1 - progress);
			const y = h * (.045 + i * .611 % .84 + .026 * Math.sin(t * 1.18 + i) + Math.sin(progress * 5) * .021);
			const r = Math.max(1.1, (1.6 + i % 3) * unit);
			const alpha = Math.sin(Math.PI * progress) * (.22 + .15 * deep) * (.65 + .35 * Math.sin(t * 2.3 + i) ** 2);
			g.ellipse(x, y, r * 1.5, r * .64).fill({ color: water, alpha });
		}

		for (const [group, school] of schools.entries()) drawSchool(g, school, group, t, deep, unit, 1);
		drawSchool(g, deepSchool, schools.length, t, deep, unit, deep * .72);
	}
</script>

<!-- Scene textures remount on each dive or return. Keep the water above both. -->
<Container zIndex={-3} sortableChildren>
	{#if free.current < .999}
		<Sprite key="bgBase" zIndex={0} anchor={baseArt.anchor} x={baseArt.x} y={baseArt.y} width={baseArt.width} height={baseArt.height} />
	{/if}
	{#if free.current > .001}
		<Sprite key="bgFree" zIndex={1} anchor={freeArt.anchor} x={freeArt.x} y={freeArt.y} width={freeArt.width} height={freeArt.height} alpha={free.current} />
	{/if}
	<Graphics label="Water motion" zIndex={2} draw={drawWater} />
</Container>
