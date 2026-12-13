<script lang="ts">
	// The free-game plaques (intro and end card): the caster winds up (ready 0.52 s → ready_loop 1.02 s,
	// reference §5.4) and holds until the Out (transform). That wind-up barely moves the rig (hand 2.4°,
	// head 2.3° per loop), so for the plaque's ~4 s the side figure read as just standing there
	// (self-check 11-23; review 11-19 "character animations could be improved").
	// The hand now charges while it is held (Fishnet Fatale 12-13: the headliner's hand on her headdress, the
	// singer's microphone head; castDrawn hand points, hand.json): a glow beats on the ReadyLoop's 1.02 s,
	// motes spiral into it and slow spotlight rays turn behind it. On the Out, three flashes at 0.17 / 0.25 / 0.28 s
	// (reference §5.4 table: "三道光") and the glow fades as the portal comes in.
	// The rig is untouched (no new joint angles). Drawn over the plaques' dimming (Game.svelte mounts it after
	// FreeSpinOutro) so the light reads; Transition draws over it.
	import { onMount } from 'svelte';
	import { Graphics } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { getContext } from '../game/context';
	import { medusaAnchors } from '../game/medusaAnchors.svelte';
	import { SHOW } from '../game/showPalette';
	import BoardContainer from './BoardContainer.svelte';

	const context = getContext();
	const LOOP_S = 1.02, RAMP_S = 0.35, FLASHES_S = [0.17, 0.25, 0.28], FLASH_LIFE_S = 0.38, OUT_FADE_S = 0.9, OUT_END_S = 1.25, OFF_FADE_S = 0.3;
	// board px: about a hand / the microphone head at the figure's size
	const R = 30;
	const MOTES = Array.from({ length: 16 }, (_, k) => ({ angle: (k * 2.39996) % (Math.PI * 2), period: 1.05 + ((k * 7) % 5) * 0.13, offset: (k * 0.37) % 1, size: 3 + (k % 3) * 1.1 }));

	let phase = $state<'off' | 'charge' | 'out' | 'fade'>('off');
	let since = 0, level = 0, now = $state(0), reduced = false, raf = 0;
	const colors = () => (context.stateGame.gameType === 'freegame'
		? { glow: 0xffb938, core: SHOW.spotlight, mote: 0xffe08a, ray: 0xffd06a } // the lounge singer: her gold gown under the spot
		: { glow: SHOW.neonTurquoise, core: SHOW.cream, mote: SHOW.paleTurquoise, ray: SHOW.turquoise }); // the headliner's turquoise plumes

	const run = () => {
		cancelAnimationFrame(raf);
		const step = (t: number) => {
			const s = (t - since) / 1000;
			// phase ends live here, not in draw (no state writes while rendering)
			if (phase === 'charge') level = Math.min(1, s / RAMP_S);
			else if ((phase === 'fade' && s > OFF_FADE_S) || (phase === 'out' && s > OUT_END_S)) { phase = 'off'; level = 0; }
			now = t; if (phase !== 'off') raf = requestAnimationFrame(step);
		};
		raf = requestAnimationFrame(step);
	};
	const enter = (next: typeof phase) => { phase = next; since = performance.now(); now = since; if (next !== 'off') run(); };

	context.eventEmitter.subscribeOnMount({
		medusaAction: ({ animation }) => {
			if (animation === 'fg_ready' || animation === 'fg_end') { if (phase !== 'charge') enter('charge'); }
			else if (animation === 'fg_transform') enter('out');
		},
		// the end card's player press (winLevelSoundsStop) or a new reveal puts the figure back to rest
		medusaPose: ({ pose }) => { if (pose === 'idle' && phase === 'charge') enter('fade'); },
	});

	onMount(() => {
		const media = matchMedia('(prefers-reduced-motion: reduce)');
		const sync = () => (reduced = media.matches); sync(); media.addEventListener('change', sync);
		return () => { media.removeEventListener('change', sync); cancelAnimationFrame(raf); };
	});

	function draw(g: PixiGraphics) {
		g.clear();
		if (phase === 'off' || !medusaAnchors.ready) return;
		const t = Math.max(0, (now - since) / 1000), c = colors();
		const beat = reduced ? 0.5 : 0.5 - 0.5 * Math.cos((2 * Math.PI * t) / LOOP_S);
		// how lit the prop is: ramps in on the charge, fades on the Out / the return to rest
		const lit = phase === 'charge' ? level : phase === 'out' ? level * Math.max(0, 1 - t / OUT_FADE_S) : level * Math.max(0, 1 - t / OFF_FADE_S);
		const { x, y } = medusaAnchors.center;
		const spin = reduced ? 0 : t * 0.35;
		if (lit > 0.01) {
			// spotlight rays turning slowly behind the hand
			for (let i = 0; i < 12; i++) {
				const a = spin + (i * Math.PI) / 6, w = 0.085, inner = R * 0.75, outer = R * (2.5 + 0.45 * beat) * (i % 2 ? 0.72 : 1);
				g.poly([x + Math.cos(a - w) * inner, y + Math.sin(a - w) * inner, x + Math.cos(a) * outer, y + Math.sin(a) * outer, x + Math.cos(a + w) * inner, y + Math.sin(a + w) * inner])
					.fill({ color: c.ray, alpha: lit * 0.38 * (0.6 + 0.4 * beat) });
			}
			// a wide soft bloom, then the glow, beating with the ReadyLoop
			for (let i = 0; i < 4; i++) g.circle(x, y, R * (1.9 + i * 0.45) * (0.94 + 0.12 * beat)).fill({ color: c.glow, alpha: lit * 0.045 * (0.7 + 0.6 * beat) });
			for (let i = 5; i >= 0; i--) g.circle(x, y, R * (0.6 + i * 0.22) * (0.92 + 0.16 * beat)).fill({ color: c.glow, alpha: lit * (0.07 + 0.02 * (5 - i)) * (0.7 + 0.6 * beat) });
			g.circle(x, y, R * 0.8 * (0.96 + 0.08 * beat)).stroke({ width: 4, color: c.core, alpha: lit * (0.45 + 0.35 * beat) });
			// motes drawn in along a spiral
			if (!reduced && phase === 'charge') for (const m of MOTES) {
				const p = ((t / m.period) + m.offset) % 1, r = R * (0.35 + 2.7 * (1 - p) ** 1.4), a = m.angle + p * 1.3;
				g.circle(x + Math.cos(a) * r, y + Math.sin(a) * r * 0.9, m.size * (0.6 + 0.7 * p)).fill({ color: c.mote, alpha: lit * Math.min(1, 1.4 * Math.sin(Math.PI * p)) });
			}
		}
		if (phase === 'out') {
			for (const [k, at] of FLASHES_S.entries()) {
				const f = (t - at) / FLASH_LIFE_S;
				if (f < 0 || f > 1) continue;
				const fade = (1 - f) ** 1.6, rr = R * (0.5 + (2.2 + k * 0.5) * Math.sqrt(f));
				g.circle(x, y, rr).stroke({ width: 5 * (1 - f) + 1, color: c.core, alpha: fade * 0.85 });
				g.circle(x, y, R * (0.8 + 0.6 * f)).fill({ color: c.glow, alpha: fade * 0.35 });
				for (let i = 0; i < 8; i++) {
					const a = spin + k * 0.4 + (i * Math.PI) / 4, w = 0.05, len = R * (1.2 + 3.2 * Math.sqrt(f));
					g.poly([x + Math.cos(a - w) * R * 0.4, y + Math.sin(a - w) * R * 0.4, x + Math.cos(a) * len, y + Math.sin(a) * len, x + Math.cos(a + w) * R * 0.4, y + Math.sin(a + w) * R * 0.4])
						.fill({ color: c.core, alpha: fade * 0.5 });
				}
			}
		}
	}
</script>

<BoardContainer>
	<Graphics blendMode="add" draw={(g) => { void now; void phase; void medusaAnchors.center; draw(g); }} />
</BoardContainer>
