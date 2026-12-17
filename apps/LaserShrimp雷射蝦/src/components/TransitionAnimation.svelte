<script lang="ts">
	import { onMount } from 'svelte';
	import { Graphics } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { animationTier } from '../game/animationTier';
	import { getContext } from '../game/context';
	import { ease, lerp, playMotion } from '../game/motion';
	import type { GameType } from '../game/types';

	const { target, oncomplete, oncover }: { target: GameType; oncomplete: () => void; oncover: () => void } = $props();
	const context = getContext();
	const canvas = $derived(context.stateLayoutDerived.canvasSizes());
	const dive = $derived(target === 'freegame');
	const tier = animationTier();
	const close = [480, 328, 243][tier];
	const hold = [165, 115, 87][tier];
	const open = [510, 370, 276][tier];
	const deepSea = {
		shell: 0x10192e, plate: 0x222d49, bevel: 0x495475, shadow: 0x090f21,
		metal: 0x687ca1, rim: 0xa4b8d9, tint: 0xb19aff, light: 0xe5dbff,
	};
	const salvage = {
		shell: 0x0c252d, plate: 0x17434b, bevel: 0x306667, shadow: 0x06171e,
		metal: 0xa56d3c, rim: 0xefbf76, tint: 0x61ebce, light: 0xe1fff2,
	};
	let elapsed = $state(0);

	onMount(() => {
		let active = true;
		let covered = false;
		context.eventEmitter.broadcast({ type: 'soundCue', cue: dive ? 'dive' : 'surface' });
		void playMotion(close + hold + open, (age) => {
			elapsed = age;
			if (!covered && age >= close) {
				covered = true;
				oncover();
				if (!dive) context.eventEmitter.broadcast({ type: 'soundCue', cue: 'surfaceSeal' });
			}
		}, () => active).then(() => {
			if (active) oncomplete();
		});
		return () => { active = false; };
	});

	const opening = $derived(Math.max(0, (elapsed - close - hold) / open));
	const cover = $derived(elapsed < close ? ease(elapsed / close) : 1 - ease(opening));

	function draw(g: PixiGraphics) {
		if (cover <= 0) return;
		const { width, height } = canvas;
		const layout = context.stateLayoutDerived.mainLayout();
		const board = context.stateGameDerived.boardLayout();
		const across = dive ? width : height;
		const length = dive ? height : width;
		const boardX = layout.x + (board.x - layout.width / 2) * layout.scale;
		const boardY = layout.y + (board.y - layout.height / 2) * layout.scale;
		const dock = dive ? boardY : boardX;
		const hub = dive ? boardX : boardY;
		const { shell, plate, bevel, shadow, metal, rim, tint, light } = dive ? deepSea : salvage;
		const unit = Math.min(1.36, Math.max(.68, Math.min(width, height) / 640));
		const point = (u: number, v: number) => dive ? [u, v] : [v, u];
		const cut = [-2, across * .19, across * .21, across * .79, across * .81, across + 2];
		const seated = ease((elapsed - close + 28) / 28);
		const lamp = seated * (1 - ease(opening / .38));

		for (const side of [-1, 1]) {
			const far = side < 0 ? -30 : length + 30;
			const lip = lerp(far, dock - side * 8 * unit, cover);
			const lead = (u: number, depth: number) => point(u, lip + side * depth * unit);
			const outline = (edge: number, shoulder: number) =>
				cut.flatMap((u, index) => lead(u, edge + (index < 2 || index > 3 ? shoulder : 0)));
			const band = (front: number, back: number, color: number, shoulder = 3) => {
				const rear = cut.slice().reverse().flatMap((u, index) =>
					lead(u, back + (index < 2 || index > 3 ? shoulder : 0)));
				g.poly([...outline(front, shoulder), ...rear]).fill(color);
			};

			g.poly([...point(-2, far), ...outline(0, 3), ...point(across + 2, far)]).fill(shell);
			const shoulder = across * .035;
			for (const [left, right] of [[.035, .48], [.52, .965]]) {
				const a = across * left;
				const b = across * right;
				const foot = 132;
				const top = Math.max(foot + 54, Math.abs(dock - far) / unit - 36);
				g.poly([...lead(a + shoulder, foot), ...lead(b - shoulder, foot),
					...lead(b, foot + 23), ...lead(b, top - 23), ...lead(b - shoulder, top),
					...lead(a + shoulder, top), ...lead(a, top - 23), ...lead(a, foot + 23)])
					.fill({ color: plate, alpha: .56 })
					.stroke({ color: shadow, width: unit * 4 });
				g.poly([...lead(a + shoulder, foot + 5), ...lead(b - shoulder, foot + 5),
					...lead(b - unit * 4, foot + 24), ...lead(b - shoulder, foot + 10),
					...lead(a + shoulder, foot + 10), ...lead(a + unit * 4, foot + 24)])
					.fill({ color: bevel, alpha: .7 });
			}

			band(0, 10, shadow);
			band(4, 7, metal);
			band(6, 7, rim);
			band(10, 26, bevel);
			band(13, 23, plate);
			band(26, 30, shadow);
			band(30, 46, plate);
			band(46, 48, bevel);
			band(48, 64, shadow);
			band(64, 73, plate);
			band(73, 75, bevel);

			const grilleWidth = Math.min(across * .135, 110 * unit);
			for (const fraction of [.095, .905]) {
				const u = across * fraction;
				const a = u - grilleWidth / 2;
				const b = u + grilleWidth / 2;
				const step = 9 * unit;
				g.poly([...lead(a, 87), ...lead(b - step, 87), ...lead(b, 96),
					...lead(b, 115), ...lead(a + step, 115), ...lead(a, 106)])
					.fill(shadow).stroke({ color: bevel, width: unit });
				for (let i = 0; i < 4; i++) {
					const start = a + grilleWidth * (.17 + i * .18);
					g.poly([...lead(start + step / 2, 94), ...lead(start + step, 94),
						...lead(start + step / 2, 107), ...lead(start, 107)])
						.fill({ color: lamp > .1 ? tint : metal, alpha: .5 + .4 * lamp });
				}
			}
			for (const fraction of [.045, .265, .405, .595, .735, .955]) {
				const [x, y] = lead(across * fraction, 37.5);
				const r = unit * 3.5;
				g.circle(x, y, r + unit).fill(shadow);
				g.circle(x, y - .55 * unit, r).fill(metal);
				g.moveTo(x - r * .5, y + r * .25).lineTo(x + r * .5, y - r * .42)
					.stroke({ color: shadow, width: unit, cap: 'round' });
			}
			for (const fraction of [.295, .35, .65, .705]) {
				const u = across * fraction;
				const half = Math.min(across * .024, 20 * unit);
				const [ax, ay] = lead(u - half, 18);
				const [bx, by] = lead(u + half, 18);
				g.moveTo(ax, ay).lineTo(bx, by).stroke({ color: shadow, width: unit * 6, cap: 'round' });
				g.moveTo(ax, ay).lineTo(bx, by).stroke({ color: tint, width: unit * 2, alpha: .38 + .6 * lamp, cap: 'round' });
			}
		}

		const scan = (elapsed - close) / hold;
		if (scan > 0 && scan < 1) {
			const glow = Math.sin(scan * Math.PI);
			for (const direction of [-1, 1]) {
				const reach = direction < 0 ? hub : across - hub;
				const head = hub + direction * lerp(30 * unit, reach, ease(scan));
				const tail = head - direction * Math.min(74 * unit, reach * .21) * ease(scan * 3);
				const [ax, ay] = point(tail, dock);
				const [bx, by] = point(head, dock);
				g.moveTo(ax, ay).lineTo(bx, by).stroke({ color: tint, width: unit * 9, alpha: .16 * glow, cap: 'round' });
				g.moveTo(ax, ay).lineTo(bx, by).stroke({ color: light, width: unit * 2, alpha: .82 * glow, cap: 'round' });
			}
		}

		const latch = ease((cover - .89) / .11) * (1 - ease(opening / .28));
		if (latch > 0) {
			const [x, y] = point(hub, dock);
			const radius = 29 * unit;
			const octagon = Array.from({ length: 8 }, (_, index) => {
				const angle = (index + .5) * Math.PI / 4;
				return [x + Math.cos(angle) * radius, y + Math.sin(angle) * radius];
			}).flat();
			g.circle(x, y, radius * 1.42).fill({ color: tint, alpha: .11 * lamp });
			g.poly(octagon).fill({ color: shadow, alpha: latch })
				.stroke({ color: metal, width: unit * 3, alpha: latch });
			g.circle(x, y, radius * .72).fill({ color: plate, alpha: latch })
				.stroke({ color: rim, width: unit * 1.4, alpha: latch });
			g.circle(x, y, radius * .49).fill({ color: shadow, alpha: latch })
				.stroke({ color: tint, width: unit * 1.5, alpha: .85 * lamp });
			const turn = lerp(-Math.PI / 5, 0, lamp);
			for (let i = 0; i < 3; i++) {
				const angle = turn + i * Math.PI * 2 / 3;
				const [cos, sin] = [Math.cos(angle), Math.sin(angle)];
				g.moveTo(x + cos * radius * .67, y + sin * radius * .67)
					.lineTo(x + cos * radius * .41, y + sin * radius * .41)
					.stroke({ color: metal, width: unit * 3, cap: 'round', alpha: latch });
			}
			g.circle(x, y, radius * .22).fill({ color: tint, alpha: .28 * latch + .53 * lamp });
			g.circle(x - unit, y - unit, radius * .095).fill({ color: light, alpha: lamp });
		}
	}
</script>

<Graphics label="Scene shutter" {draw} />
