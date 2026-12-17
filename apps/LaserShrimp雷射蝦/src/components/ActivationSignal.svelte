<script lang="ts">
	import { onDestroy, untrack } from 'svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { Graphics } from 'pixi-svelte';
	import { stateBet, stateBetDerived } from 'state-shared';
	import { getContext } from '../game/context';
	import { BOARD_SIZES, CELL_W } from '../game/constants';
	import { clamp01, ease, playMotion, reducedMotion } from '../game/motion';

	const { eventEmitter, stateGame } = getContext();
	const { width, height } = BOARD_SIZES;
	const level = $derived.by(() => {
		const mode = stateBetDerived.activeBetMode();
		if (stateGame.gameType !== 'basegame' || mode?.type !== 'activate') return 0;
		return mode.costMultiplier >= 10 ? 2 : 1;
	});
	let pulse = $state.raw<{ progress: number; strength: number } | null>(null);
	let token = 0;
	function clear() {
		token++;
		pulse = null;
	}
	onDestroy(clear);

	function sweep(duration: number, strength: number) {
		clear();
		if (reducedMotion()) return;
		const mine = token;
		pulse = { progress: 0, strength };
		void playMotion(duration, (age) => {
			pulse = { progress: age / duration, strength };
		}, () => mine === token).then(() => {
			if (mine === token) pulse = null;
		});
	}

	$effect(() => {
		const active = level;
		untrack(() => {
			if (active) sweep(active === 2 ? 640 : 465, 1);
			else clear();
		});
	});

	eventEmitter.subscribeOnMount({
		castPlay: ({ name }) => {
			if (name !== 'crouch' || !level || pulse?.strength === 1) return;
			sweep(stateBet.isTurbo ? 215 : 305, .53);
		},
	});

	function draw(g: PixiGraphics) {
		if (!level) return;
		const surge = level === 2;
		const color = surge ? 0x9baaff : 0x78ffd6;
		const rows = [4, height - 4];
		for (const y of rows) {
			for (let reel = 0; reel < BOARD_SIZES.width / CELL_W; reel++) {
				const x = (reel + .5) * CELL_W;
				g.roundRect(x - 13, y - 1, 26, 2, 1).fill({ color, alpha: .46 });
				if (surge) {
					g.roundRect(x - 26, y - 1, 7, 2, 1).fill({ color, alpha: .58 });
					g.roundRect(x + 19, y - 1, 7, 2, 1).fill({ color, alpha: .58 });
				}
			}
		}
		if (!pulse) return;
		const { progress, strength } = pulse;
		for (const delay of surge ? [0, .22] : [0]) {
			const p = clamp01((progress - delay) / (surge ? .78 : 1));
			const alpha = Math.sin(Math.PI * p) * strength * (delay ? .65 : 1);
			if (alpha < .02) continue;
			for (const y of rows) {
				const head = 8 + (width - 16) * ease(p);
				const tail = Math.max(6, head - (surge ? 139 : 104));
				g.moveTo(tail, y).lineTo(head, y).stroke({ color, width: 15, alpha: alpha * .32, cap: 'round' });
				g.moveTo(tail, y).lineTo(head, y).stroke({ color: 0xdcffff, width: 4, alpha: alpha * .92, cap: 'round' });
				g.ellipse(head, y, 12, 7).fill({ color, alpha: alpha * .58 });
			}
			for (let x = CELL_W; x < width; x += CELL_W) {
				const lit = 1 - clamp01(Math.abs(ease(p) * width - x) / (CELL_W * .92));
				if (lit <= 0) continue;
				g.moveTo(x, 7).lineTo(x, height - 7)
					.stroke({ color, width: surge ? 4 : 2.7, alpha: alpha * lit * .34, cap: 'round' });
			}
		}
	}
</script>

<Graphics label="Activation signal" blendMode="add" {draw} />
