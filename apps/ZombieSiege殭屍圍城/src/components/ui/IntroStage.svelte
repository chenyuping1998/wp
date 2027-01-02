<script lang="ts">
	import { onMount } from 'svelte';
	import assets from '../../game/assets';
	import { CREW_IDLE, CREW_MUZZLE, CREW_ONCE, crewSheetKey, drawingAt, kickback } from '../../game/crewSheets';
	import type { HeroId } from '../../game/featureRules';
	import { SIEGE_FX, type SiegeFx } from '../../game/siegeFx';
	import { INTRO_ART, blit, loadAtlas, loadPicture, reducedMotion, type Atlas } from '../../game/introArt';

	/**
	 * The opening page's live picture: the roof (its sign stutters, the canvas on the line blows), the player's survivor on
	 * the left and a zombie that shuffles in from the right, gets shot across the page and is sent off it, over and over.
	 * The round passes behind the cards. One clock, so every picture follows from the time alone.
	 */
	type Props = { dot: number; hero: HeroId; /** art px from the page's foot to their feet */ foot: number; /** from either edge to theirs */ inset: number; figures: boolean };
	const props: Props = $props();

	const src = (key: string) => (assets as unknown as Record<string, { src?: string } | undefined>)[key]?.src ?? '';
	const PLATE = { w: 512, h: 300 };

	let plate = $state<HTMLCanvasElement>();
	let front = $state<HTMLCanvasElement>();
	let view = $state({ w: 0, h: 0 });
	const size = $derived({ w: Math.ceil(view.w / props.dot), h: Math.ceil(view.h / props.dot) });

	// ── one zombie, ms ────────────────────────────────────────────────────────
	const LOOKS = ['ZO', 'ZJ', 'ZC'] as const;
	const ROUND = 5400;
	const WALK_IN = 2900;
	const SHOT = 3350;
	const FLIGHT: Record<HeroId, number> = { sheriff: 170, cheer: 380, courier: 380 };
	/** a step cycle's length on the ground, art px, and its eight drawings' time */
	const STRIDE = 75;
	const STEP_MS = 190;
	const WIND_UP = (CREW_ONCE.shoot.holds.slice(0, 6).reduce((a, b) => a + b, 0) / 60) * 1000;
	const SHOT_LENGTH = (CREW_ONCE.shoot.holds.reduce((a, b) => a + b, 0) / 60) * 1000;
	const MZ: Record<HeroId, SiegeFx> = { sheriff: 'mzSheriff', cheer: 'mzCheer', courier: 'mzCourier' };
	const HIT: Record<HeroId, SiegeFx> = { sheriff: 'hitSheriff', cheer: 'hitCheer', courier: 'hitCourier' };

	onMount(() => {
		const measure = () => (view = { w: window.innerWidth, h: window.innerHeight });
		measure();
		window.addEventListener('resize', measure);

		const still = reducedMotion();
		const art: { mg?: HTMLImageElement; neon?: Atlas; sheet?: Atlas; idle?: Atlas; shoot?: Atlas; horde?: Atlas; bits?: Atlas } = {};
		const take = <K extends keyof typeof art>(key: K, from: Promise<(typeof art)[K]>) => void from.then((got) => (art[key] = got), () => {});
		take('mg', loadPicture(src('zsSceneMg')));
		take('neon', loadAtlas(src('zsObjNeon')));
		take('sheet', loadAtlas(src('zsObjSheet')));
		take('idle', loadAtlas(src(crewSheetKey(props.hero, 'idle_blink'))));
		take('shoot', loadAtlas(src(crewSheetKey(props.hero, 'shoot'))));
		take('horde', loadAtlas(INTRO_ART.horde));
		take('bits', loadAtlas(INTRO_ART.bits));

		const NEON: [number, number][] = [[0, 70], [1, 120], [2, 70], [0, 500], [1, 90], [0, 70], [3, 100], [0, 70], [1, 600]];
		const neonAt = (t: number) => {
			let rest = (t + 9000) % 11000;
			for (const [drawing, ms] of NEON) {
				if (rest < ms) return drawing;
				rest -= ms;
			}
			return 3;
		};
		const scene = (ctx: CanvasRenderingContext2D, t: number) => {
			if (!art.mg) return;
			ctx.drawImage(art.mg, 0, 0);
			blit(ctx, art.neon, neonAt(t), 392, 30);
			blit(ctx, art.sheet, still ? 0 : Math.floor((t / 1000) * 15) % 60, 404, 152);
		};

		/** the ground under a figure: a few rows of ink, never a blur */
		const shade = (ctx: CanvasRenderingContext2D, x: number, y: number, half: number) => {
			if (half < 4) return;
			ctx.fillStyle = 'rgba(28, 6, 24, 0.5)';
			for (const [row, k] of [[-2, 0.74], [-1, 1], [0, 1], [1, 0.74]]) ctx.fillRect(Math.round(x - half * k), y + row, Math.round(2 * half * k), 1);
		};
		const effect = (ctx: CanvasRenderingContext2D, name: SiegeFx, t: number, x: number, y: number, rate = 1) => {
			const { frames, seconds } = SIEGE_FX[name];
			const n = Math.floor((t / 1000 / seconds) * rate * frames);
			if (n >= 0 && n < frames) blit(ctx, art.bits, `zsFx_${name}${n + 1}`, x, y);
		};

		const people = (ctx: CanvasRenderingContext2D, t: number) => {
			const { hero, inset } = props;
			const { w, h } = size;
			const floor = h - props.foot;
			const me = inset;
			const stand = w - inset - 6;
			const round = Math.floor(t / ROUND);
			const u = t % ROUND;
			const look = LOOKS[round % 3];
			const hitAt = SHOT + FLIGHT[hero];
			const muzzle = { x: me + CREW_MUZZLE[hero].shoot.x, y: floor + CREW_MUZZLE[hero].shoot.y };
			const mark = { x: stand - 8, y: floor - 88 };

			// the zombie: in step with the ground, a moment's reach, and gone
			if (u < hitAt + 110) {
				const speed = STRIDE / (8 * STEP_MS);
				const walked = Math.min(u, WALK_IN);
				const x = stand + (WALK_IN - walked) * speed;
				shade(ctx, x, floor, 30);
				if (u < hitAt) {
					const n = u < WALK_IN ? Math.floor(u / STEP_MS) % 8 : Math.floor(WALK_IN / STEP_MS) % 8;
					blit(ctx, art.horde, `zsHorde${look}w${n + 1}`, x, floor + (u > WALK_IN && Math.floor(u / 240) % 2 ? 1 : 0));
				} else {
					const late = u - hitAt;
					blit(ctx, art.horde, `zsHorde${look}h${late < 50 ? 1 : 2}`, x + (late < 50 ? 3 : 8), floor - 72);
				}
			} else {
				const s = (u - hitAt - 110) / 1000;
				if (s < 1.5) {
					const away = round % 2 ? { x: 70, y: -400, g: 760 } : { x: 190, y: -250, g: 620 };
					const x = stand + 12 + away.x * s;
					const y = floor - 78 + away.y * s + (away.g * s * s) / 2;
					if (round % 2) shade(ctx, x, floor, Math.round(28 - Math.max(0, floor - 78 - y) / 7));
					blit(ctx, art.horde, `zsHorde${look}f${(Math.floor(s * 15) % 8) + 1}`, x, y);
				}
			}
			effect(ctx, 'goo', u - hitAt - 60, stand, floor - 2);

			// the survivor
			const clip = u - (SHOT - WIND_UP);
			const shooting = clip >= 0 && clip < SHOT_LENGTH;
			const push = kickback(hero, false, ((u - SHOT) / 1000) * 60);
			shade(ctx, me + push, floor, 34);
			if (shooting && art.shoot) blit(ctx, art.shoot, drawingAt(CREW_ONCE.shoot, (clip / 1000) * 60, false), me + push, floor);
			else blit(ctx, art.idle, drawingAt(CREW_IDLE, (t / 1000) * 60, true), me, floor);

			// the round, on its way behind the cards
			const fly = (u - SHOT) / FLIGHT[hero];
			if (fly >= 0 && fly < 1) {
				const x = muzzle.x + (mark.x - muzzle.x) * fly;
				const y = muzzle.y + (mark.y - muzzle.y) * fly;
				if (hero === 'courier') blit(ctx, art.bits, `zsPizza${(Math.floor((u - SHOT) / 40) % 8) + 1}`, x, y);
				else if (hero === 'cheer') blit(ctx, art.bits, `zsConfetti${(Math.floor((u - SHOT) / 50) % 2) + 1}`, x, y);
				else
					for (const [back, tone] of [[46, '#fc8718'], [26, '#feef6f'], [8, '#fdfdfd']] as const) {
						ctx.fillStyle = tone;
						ctx.fillRect(Math.round(x - back), Math.round(y) - 1, back, 2);
					}
			}
			effect(ctx, MZ[hero], u - SHOT, muzzle.x, muzzle.y);
			effect(ctx, HIT[hero], u - hitAt, mark.x, mark.y);
			effect(ctx, 'pow', u - hitAt - 40, Math.min(stand - 4, w - 46), Math.max(48, floor - 150));
		};

		let raf = 0;
		const start = performance.now();
		const tick = (now: number) => {
			raf = requestAnimationFrame(tick);
			const t = still ? 2000 : now - start;
			const back = plate?.getContext('2d');
			if (back) scene(back, t);
			const ctx = front?.getContext('2d');
			if (!front || !ctx || !size.w) return;
			if (front.width !== size.w || front.height !== size.h) [front.width, front.height] = [size.w, size.h];
			ctx.imageSmoothingEnabled = false;
			ctx.clearRect(0, 0, size.w, size.h);
			if (props.figures) people(ctx, t);
		};
		raf = requestAnimationFrame(tick);
		return () => {
			cancelAnimationFrame(raf);
			window.removeEventListener('resize', measure);
		};
	});
</script>

<canvas class="plate" bind:this={plate} width={PLATE.w} height={PLATE.h} aria-hidden="true"></canvas>
<canvas class="front" bind:this={front} style:width={`${size.w * props.dot}px`} style:height={`${size.h * props.dot}px`} aria-hidden="true"></canvas>

<style>
	canvas { position: absolute; display: block; image-rendering: pixelated; pointer-events: none; }
	/* the roof as the game fits it: covers the window; a shade darker, the page stands in front */
	.plate {
		left: 50%;
		bottom: 0;
		width: max(100vw, calc(100vh * 512 / 300));
		aspect-ratio: 512 / 300;
		transform: translateX(-50%);
		filter: brightness(0.74);
	}
	/* whole dots from the page's bottom right: the feet stay on the floor at any size */
	.front { left: 0; bottom: 0; }
</style>
