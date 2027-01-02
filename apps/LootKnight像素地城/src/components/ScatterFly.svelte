<script lang="ts" module>
	import type { Position } from '../game/types';

	export type EmitterEventScatterFly = { type: 'scatterFly'; from: Position; to: 'centre' | 'counter' };
</script>

<script lang="ts">
	import { MainContainer } from 'components-layout';
	import { Sprite } from 'pixi-svelte';

	import { getContext } from '../game/context';
	import { hudLayout } from '../game/hudLayout';
	import { featureScaled } from '../game/timeScale';
	import { REF_TIMING } from '../game/refTiming';
	import { musicClock } from '../game/musicClock';
	import { restDrawing } from '../game/symbolFrameAct';
	import { reelCenterX, rowCenterY, SYMBOL_HEIGHT, SYMBOL_INFO_MAP } from '../game/constants';

	/**
	 * A scatter lifting off its cell and flying (SPEC §2.6): to the screen centre on a free-game entry, to the spin
	 * counter on a retrigger. While there is music it arrives on an eighth of it.
	 */
	const context = getContext();

	/** the drawing the cell shows, at the size it has there */
	const scatter = restDrawing('S');
	type Flight = { id: number; x: number; y: number; scale: number; alpha: number };
	let flights = $state<Flight[]>([]);
	let nextId = 0;

	context.eventEmitter.subscribeOnMount({
		scatterFly: ({ from, to }) =>
			new Promise<void>((resolve) => {
				const b = context.stateGameDerived.boardLayout();
				const main = context.stateLayoutDerived.mainLayout();
				const sx = b.x + (reelCenterX(from.reel) - b.pivot.x) * b.scale;
				const sy = b.y + (rowCenterY(from.row) - b.pivot.y) * b.scale;
				const counter = hudLayout(context).counter;
				const tx = to === 'centre' ? main.width / 2 : counter.x + counter.width / 2;
				const ty = to === 'centre' ? main.height / 2 : counter.y + counter.height / 2;
				const size = SYMBOL_HEIGHT * SYMBOL_INFO_MAP.S.static.sizeRatios.width * scatter.canvas * b.scale;
				const id = nextId++;
				const start = performance.now();
				const ms = musicClock.next(featureScaled((to === 'centre' ? REF_TIMING.enter.fly : REF_TIMING.retriggerFly) * 1000), 2) - start;
				flights = [...flights, { id, x: sx, y: sy, scale: size, alpha: 1 }];
				const step = (now: number) => {
					const p = Math.min(1, (now - start) / ms);
					const e = p * p * (3 - 2 * p);
					const grow = to === 'centre' ? 1 + 1.4 * e : 1 - 0.6 * e;
					flights = flights.map((f) =>
						f.id === id
							? { id, x: sx + (tx - sx) * e, y: sy + (ty - sy) * e - Math.sin(p * Math.PI) * 60, scale: size * grow, alpha: to === 'counter' && p > 0.85 ? (1 - p) / 0.15 : 1 }
							: f,
					);
					if (p < 1) requestAnimationFrame(step);
					else {
						if (to === 'counter') flights = flights.filter((f) => f.id !== id);
						else setTimeout(() => (flights = flights.filter((f) => f.id !== id)), 400);
						resolve();
					}
				};
				requestAnimationFrame(step);
			}),
	});
</script>

<MainContainer>
	{#each flights as flight (flight.id)}
		<Sprite key={scatter.key} anchor={0.5} x={flight.x} y={flight.y} width={flight.scale} height={flight.scale} alpha={flight.alpha} />
	{/each}
</MainContainer>
