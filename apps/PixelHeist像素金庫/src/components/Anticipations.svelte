<script lang="ts">
	import { OnMount } from 'components-shared';
	import { stateBet } from 'state-shared';

	import { heroPick } from '../game/heroPick.svelte';
	import { getContext } from '../game/context';
	import { Graphics } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { BOARD_ART_DOT as U, BOARD_DIMENSIONS, BOARD_SIZES, reelCenterX, rowCenterY } from '../game/constants';
	import { pixelPen } from '../game/heistFx';
	import { beamAt, isFullTier } from '../game/anticipationFocus';
	import { musicClock } from '../game/musicClock';
	import BoardContainer from './BoardContainer.svelte';

	const context = getContext();
	const game = context.stateGame;
	const framed = $derived(game.board.map((reel) =>
		reel.reelState.anticipating && reel.reelState.motion !== 'stopped',
	));
	const teasing = $derived(framed.some(Boolean));
	let elapsed = $state(0);
	const began = new Map<number, number>();

	$effect(() => {
		const live = framed;
		const now = performance.now();
		for (let reel = 0; reel < live.length; reel++) {
			if (live[reel] && !began.has(reel)) began.set(reel, now);
			else if (!live[reel]) began.delete(reel);
		}
	});

	$effect(() => {
		if (!teasing) return;
		let raf = 0;
		const start = performance.now();
		elapsed = start;
		let soundingReel = -1;
		let previousPhase = 0;
		const tick = (now: number) => {
			elapsed = now;
			const reel = framed.lastIndexOf(true);
			if (reel >= 0) {
				const tier = game.anticipation[reel];
				const strong = isFullTier(tier);
				const turbo = stateBet.isTurbo;
				const phase = beamAt(Math.max(0, now - (began.get(reel) ?? now)), tier).y;
				const emit = context.eventEmitter.broadcast;
				if (reel !== soundingReel) {
					soundingReel = reel;
					previousPhase = phase;
					emit({ type: 'soundReelTensionStart', rate: 0.97 + reel * 0.045 + (strong ? 0.045 : 0),
						volume: (strong ? 0.54 : 0.46) * (turbo ? 0.86 : 1) });
				}
				// Two clicks per pass, as the light crosses the upper and
				// lower rows. A lost frame never replays old sweep clicks.
				if (game.board[reel].reelState.motion === 'spinning' && phase - previousPhase < 0.22) {
					const mark = previousPhase < 0.22 && phase >= 0.22 ? 0
						: previousPhase < 0.68 && phase >= 0.68 ? 1 : -1;
					if (mark >= 0) emit({
						type: 'soundCue', name: 'cell_stop',
						volume: strong ? 0.48 : 0.37,
						rate: musicClock.stepRate(Math.max(0, reel - 2) + 2 * mark),
						duration: turbo ? 0.065 : 0.085,
					});
				}
				previousPhase = phase;
			}
			raf = requestAnimationFrame(tick);
		};
		raf = requestAnimationFrame(tick);
		return () => cancelAnimationFrame(raf);
	});

	const drawLamps = (g: PixiGraphics) => {
		g.clear();
		if (!teasing) return;
		const box = pixelPen(g, U);
		const height = BOARD_SIZES.height / U;
		const time = elapsed;
		const RED = 0xfc1f1f;
		const AMBER = 0xfdab05;
		const PALE = 0xfee9a6;
		const DIM = 0x540f1b;

		framed.forEach((on, reel) => {
			if (!on) return;
			const x = reelCenterX(reel) / U;
			const tier = game.anticipation[reel];
			const strong = isFullTier(tier);
			const age = Math.max(0, time - (began.get(reel) ?? time));
			const head = Math.round(beamAt(age, tier).y * height);
			const tick = Math.floor(age / (strong ? 40 : 60));
			for (const side of [-1, 1]) {
				const edge = side < 0 ? x - 32 : x + 30;
				box(edge, 0, 2, height, DIM);
				for (let y = 3; y < height - 4; y += 9) {
					const distance = Math.abs(y - head);
					const lit = (Math.floor(y / 9) + tick) % 4 === 0;
					box(edge, y, 2, 4, distance < 18 ? PALE : lit ? RED : DIM);
					if (distance < 24) box(edge - side, y + 1, 1, 3, AMBER);
				}
				const corner = Math.min(10, 3 + tick * 2);
				for (const y of [0, height - 2]) box(side < 0 ? x - 32 : x + 32 - corner, y, corner, 2, AMBER);
			}
			// Brackets outside the landed vaults make the source of the
			// anticipation visible while the next reel is still moving.
			for (let earlier = 0; earlier < reel; earlier++) {
				const previous = game.board[earlier].reelState;
				if (previous.motion !== 'stopped' || previous.fakeSpin) continue;
				for (let row = 1; row <= BOARD_DIMENSIONS.y; row++) {
					if (previous.symbols[row]?.rawSymbol.name !== 'V') continue;
					const sx = reelCenterX(earlier) / U;
					const sy = rowCenterY(row) / U;
					const lit = (Math.floor(time / 80) + earlier * 3 + row) % 8 < 3;
					for (const dx of [-1, 1]) {
						const left = dx < 0 ? sx - 31 : sx + 24;
						box(left, sy - 23, 7, 1, lit ? PALE : AMBER);
						box(dx < 0 ? left : left + 6, sy - 22, 1, 4, lit ? AMBER : DIM);
					}
				}
			}
		});
	};
</script>

{#if teasing}
	<OnMount
		onmount={() => {
			context.eventEmitter.broadcast({ type: 'soundMusicDuck' });
			context.eventEmitter.broadcast({ type: 'crewVoice', hero: heroPick.hero, line: 'tease' });
			context.stateGame.castReaction = { kind: 'watch', seq: context.stateGame.castReaction.seq + 1 };
			return () => {
				context.eventEmitter.broadcast({ type: 'soundReelTensionStop' });
				context.eventEmitter.broadcast({ type: 'soundMusicRelease' });
			};
		}}
	/>
{/if}

<BoardContainer>
	{#if teasing}
		<Graphics label="vault-anticipation" draw={drawLamps} zIndex={12} />
	{/if}
</BoardContainer>
