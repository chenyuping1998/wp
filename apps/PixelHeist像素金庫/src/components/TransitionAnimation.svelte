<script lang="ts">
	import { onMount } from 'svelte';
	import { Graphics } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { stateGame } from '../game/stateGame.svelte';
	import { getContext } from '../game/context';
	import { featureScaled } from '../game/timeScale';
	import { diamondFlare } from '../game/diamondFlare';
	import { drawLift } from '../game/vaultLift';
	import { TRANSITION_MS } from '../game/transitionFlag';
	import { BREACH, sceneFit } from '../game/sceneTiming';
	import { housingRect } from '../game/cornerLogo';
	import { heroPick } from '../game/heroPick.svelte';
	import { reelCenterX, rowCenterY } from '../game/constants';
	import { cap, impact, pixelPen } from '../game/heistFx';
	import { throwTool } from '../game/crewTricks';
	import { untrack } from 'svelte';

	// The lobby breach covers the board with light. The lift handles loading and the return trip.
	const props: {
		vaults?: { reel: number; row: number }[];
		onblack?: () => void;
		onclear?: () => void;
		oncomplete: () => void;
	} = $props();
	const context = getContext();
	const entering = untrack(() => !!props.vaults?.length);
	const down = stateGame.gameType !== 'freegame';
	const speed = featureScaled(100) < 100 ? (entering ? BREACH.turbo : 2) : 1;
	const enter = entering ? BREACH.cover : TRANSITION_MS.in;
	const clear = entering ? BREACH.clear : enter + TRANSITION_MS.hold;
	const end = entering ? BREACH.end : clear + TRANSITION_MS.out;
	let ms = $state(0);

	// The locked vaults send the crew signal across the screen into the lobby.
	// The flash covers even the far corners before the feature board is swapped in.
	const breach = (g: PixiGraphics, width: number, height: number) => {
		const housing = housingRect(context);
		const fit = sceneFit({ width, height }, housing);
		const { door, sx, sy, shift } = fit;
		const k = Math.max(1, Math.round(sx));
		const box = pixelPen(g, k);
		const x = (fit.x + door.x * sx) / k;
		const y = (fit.y + (shift + (door.y + door.bottom) / 2) * sy) / k;
		const w = Math.ceil(width / k),
			h = Math.ceil(height / k);
		const to = { x: (fit.x + fit.guardX * sx) / k, y: (fit.y + (shift + fit.foot - 53) * sy) / k };
		if (ms < BREACH.flare) {
			const main = context.stateLayoutDerived.mainLayout();
			const b = context.stateGameDerived.boardLayout();
			const alpha = 0.52 * cap(ms / 230) * cap((BREACH.flare - ms) / 200);
			// Keep every reel at the same brightness. Feather into the exposed
			// band beyond the frame on desktop, above it on a phone.
			const edge = fit.portrait ? Math.floor(housing.top / k) : Math.ceil(housing.right / k);
			if (fit.portrait) box(0, edge, w, h - edge, 0x0f0212, alpha);
			else box(0, 0, edge, h, 0x0f0212, alpha);
			for (let i = 0; i < 10; i++) {
				const fade = alpha * (1 - i / 10);
				if (fit.portrait) box(0, edge - i - 1, w, 1, 0x0f0212, fade);
				else box(edge + i, 0, 1, h, 0x0f0212, fade);
			}
			props.vaults?.forEach((v, i) => {
				const u = (ms - 10 * i) / (BREACH.fall - 10 * i);
				if (u < 0 || u > 1) return;
				const start = {
					x: (main.x + (b.x - main.width * main.anchor + (reelCenterX(v.reel) - b.pivot.x) * b.scale) * main.scale) / k,
					y: (main.y + (b.y - main.height * main.anchor + (rowCenterY(v.row) - b.pivot.y) * b.scale) * main.scale) / k,
				};
				throwTool(box, heroPick.hero, start, to, u);
			});
			impact(box, heroPick.hero, to, (ms - BREACH.fall) / 370);
			return;
		}
		if (ms >= enter) {
			// Hold full cover through the board swap, then peel the light away from
			// the centre. Stagger the cut edges like the teeth of a key.
			const reveal = cap((ms - clear) / (end - clear));
			if (!reveal) {
				g.rect(0, 0, width, height).fill(0xfff5ce);
				return;
			}
			const span = fit.portrait ? h : w;
			const across = fit.portrait ? w : h;
			const band = (a: number, b: number, n: number, color: number) => {
				if (n <= 0) return;
				if (fit.portrait) box(b, a, 8, n, color);
				else box(a, b, n, 8, color);
			};
			for (let row = 0; row < across; row += 8) {
				const lag = ((row / 8 * 7) % 11) * 0.018;
				const u = cap((reveal - lag) / 0.82);
				const remaining = Math.ceil((1 - u) ** 2 * span / 2);
				if (!remaining) continue;
				const lip = Math.min(remaining, Math.ceil(12 * (1 - u)));
				for (const side of [-1, 1]) {
					band(side < 0 ? 0 : span - remaining, row, remaining, 0xfff5ce);
					band(side < 0 ? remaining - lip : span - remaining, row, lip, 0xfedd23);
					band(side < 0 ? remaining - 1 : span - remaining, row, 1, 0xfdab05);
				}
			}
			return;
		}
		const u = cap((ms - BREACH.flare) / (enter - BREACH.flare));
		diamondFlare(g, k, x, y, w, h, u);
	};

	const paint = (g: PixiGraphics) => {
		const { width, height } = context.stateLayoutDerived.canvasSizes();
		g.clear();
		if (entering) return breach(g, width, height);
		drawLift(g, width, height, ms, down);
	};

	onMount(() => {
		let black = false;
		let clearSent = false;
		let unlocked = false;
		let raf = 0;
		const start = performance.now();
		const tick = (now: number) => {
			const previous = ms;
			ms = Math.max(0, now - start) * speed;
			if (entering) {
				stateGame.breachMs = ms;
				if (previous < BREACH.open && ms >= BREACH.open)
					context.eventEmitter.broadcast({ type: 'crewVoice', hero: heroPick.hero, line: 'open' });
				for (const [at, name, volume, duration] of [
					[BREACH.fall, 'crew_startle', 0.65, 0.27],
					[BREACH.thud, 'cell_land', 0.72, 0.27],
					[BREACH.open, 'door_run', 0.7, 0.34],
					[BREACH.flare, 'lift', 0.67, 0.76],
				] as const)
					if (previous < at && ms >= at) context.eventEmitter.broadcast({ type: 'soundCue', name, volume, duration: duration / speed });
			}
			if (!black && ms >= enter) {
				if (!entering && props.onblack) context.eventEmitter.broadcast({ type: 'soundCue', name: 'door_shut', volume: 0.65, duration: 0.38 / speed });
				black = true;
				props.onblack?.();
			}
			if (!unlocked && !entering && props.onclear && ms >= enter + TRANSITION_MS.hold * 0.72) {
				unlocked = true;
				context.eventEmitter.broadcast({ type: 'soundCue', name: 'latch_2', volume: 0.55, duration: 0.22 / speed });
			}
			if (!clearSent && ms >= clear) {
				if (!entering && props.onclear) context.eventEmitter.broadcast({ type: 'soundCue', name: 'door_run', volume: 0.6, duration: 0.4 / speed });
				clearSent = true;
				props.onclear?.();
			}
			if (ms >= end) props.oncomplete();
			else raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});
</script>

<Graphics zIndex={100} draw={paint} />
