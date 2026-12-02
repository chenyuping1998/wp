<script lang="ts" module>
	export type EmitterEventBoardFrame =
		| { type: 'boardFrameGlowShow' }
		| { type: 'boardFrameGlowHide' }
		// something slammed into the frame — kick it and flash the brass
		| { type: 'boardFrameImpact'; strength?: number };
</script>

<script lang="ts">
	import { onMount } from 'svelte';
	import InkFinish from './InkFinish.svelte';
	import { Container, Graphics, Rectangle, Sprite, Text } from 'pixi-svelte';
	import type { Graphics as PixiGraphics } from 'pixi.js';
	import { stateBet } from 'state-shared';

	import { getContext } from '../game/context';
	import { GAME_FONT } from '../game/fonts';
	import { SYMBOL_SIZE } from '../game/constants';
	import { gameText } from '../game/i18nText';

	const context = getContext();
	// frame art is 1280×1280 with the board occupying the centered 1000×1000
	const FRAME_SCALE = 1280 / 1000;

	// mode ambience: the frame breathes gold in the free game and cool
	// moonlight in hold and spin; the base game stays clean
	const isSuperspin = false;
	const ambienceColor = $derived(
		isSuperspin ? 0xefeadc : context.stateGame.gameType === 'freegame' ? 0xefeadc : null,
	);

	onMount(() => {
		return () => cancelAnimationFrame(impactRaf);
	});

	// ── frame impact: a short recoil plus a hot flash along the brass, so a
	// wild slamming into the housing is felt and not just seen ────────────────
	let impact = $state({ x: 0, y: 0, flash: 0 });
	let impactRaf = 0;
	const IMPACT_MS = 420;

	// Energy still left in the impact currently playing, so a weaker one cannot
	// cut it short. Reel stops now request a light 0.12 rattle on every reel; a
	// wild explode (1) or a transition slam (1.4) can overlap one, and without
	// this the small request would cancel the big recoil mid-swing.
	let impactEnergy = 0;

	const runImpact = (strength: number) => {
		if (strength < impactEnergy) return;
		cancelAnimationFrame(impactRaf);
		impactEnergy = strength;
		const start = performance.now();
		const step = (now: number) => {
			const p = (now - start) / IMPACT_MS;
			if (p >= 1) {
				impact = { x: 0, y: 0, flash: 0 };
				impactEnergy = 0;
				return;
			}
			// decay the gate alongside the motion, so a later hit of similar size
			// can still take over once this one has mostly spent itself
			impactEnergy = strength * (1 - p);
			// decaying rattle: fast wobble under an exponential envelope
			const decay = (1 - p) ** 2.2;
			const amp = 9 * strength * decay;
			impact = {
				x: Math.sin(p * 46) * amp * 0.45,
				y: Math.sin(p * 38 + 1.1) * amp,
				flash: 0.55 * strength * (1 - p) ** 3,
			};
			impactRaf = requestAnimationFrame(step);
		};
		impactRaf = requestAnimationFrame(step);
	};

	const drawAmbience = (g: PixiGraphics) => {
		g.clear();
		if (ambienceColor === null) return;
		const layout = context.stateGameDerived.boardLayout();
		const w = layout.width * layout.scale * 1.06;
		const h = layout.height * layout.scale * 1.06;
		const x = layout.x - w / 2;
		const y = layout.y - h / 2;
		const layers: [number, number][] = [[4, 0.75]];
		for (const [width, alpha] of layers) {
			g.lineStyle(width, ambienceColor, alpha);
			g.drawRoundedRect(x, y, w, h, 40);
		}
	};

	context.eventEmitter.subscribeOnMount({
		boardFrameImpact: ({ strength }) => runImpact(strength ?? 1),
	});

	// ── board backing (11-24, review 5.7 "Low quality assets": the cells stood on one flat cream square) ──────────
	// Stained planks with a paper well under every cell, in the board's own coordinates (the same transform as
	// BoardContainer) and masked to the visible rows exactly as BoardMask masks the symbols. Cells sit on multiples
	// of SYMBOL_SIZE whatever the row count or the dohyo-rise progress, so the wells follow the symbol grid and
	// a partly risen top row is clipped like its symbols. Drawn here, under gbFrameEdge, so the frame posts, rope
	// and shide stay in front of the backing; the symbols (Board) are drawn above all of it.
	const PLANKS_H = SYMBOL_SIZE * 12;
	const WELLS = ['smCellWell1', 'smCellWell2', 'smCellWell3'];
	const wellRows = $derived.by(() => {
		const L = context.stateGameDerived.boardLayout();
		const top = -L.contentOffset;
		const bottom = L.height - L.contentOffset;
		const rows: number[] = [];
		for (let k = Math.floor(top / SYMBOL_SIZE + 1e-6); k * SYMBOL_SIZE < bottom - 1e-6; k++) rows.push(k);
		return rows;
	});
	const reels = Array.from({ length: 5 }, (_, i) => i);
</script>

<Graphics zIndex={-2} draw={drawAmbience} />

<Container
	x={context.stateGameDerived.boardLayout().x}
	y={context.stateGameDerived.boardLayout().y + context.stateGameDerived.boardLayout().contentOffset * context.stateGameDerived.boardLayout().scale}
	scale={context.stateGameDerived.boardLayout().scale}
	pivot={context.stateGameDerived.boardLayout().pivot}
>
	<Rectangle
		isMask
		y={-context.stateGameDerived.boardLayout().contentOffset}
		width={context.stateGameDerived.boardLayout().width}
		height={context.stateGameDerived.boardLayout().height}
	/>
	<Sprite
		key="smBoardPlanks"
		y={context.stateGameDerived.boardLayout().height - context.stateGameDerived.boardLayout().contentOffset - PLANKS_H}
		width={context.stateGameDerived.boardLayout().width}
		height={PLANKS_H}
	/>
	<InkFinish role="wells">
	{#each wellRows as k (k)}
		{#each reels as c (c)}
			<Sprite
				key={WELLS[(((c * 7 + k * 3) % 3) + 3) % 3]}
				x={c * SYMBOL_SIZE}
				y={k * SYMBOL_SIZE}
				width={SYMBOL_SIZE}
				height={SYMBOL_SIZE}
			/>
		{/each}
	{/each}
	</InkFinish>
</Container>

<InkFinish role="frame">
<Sprite
	key="gbFrameEdge"
	anchor={0.5}
	x={context.stateGameDerived.boardLayout().x + impact.x}
	y={context.stateGameDerived.boardLayout().y + impact.y}
	width={context.stateGameDerived.boardLayout().width * context.stateGameDerived.boardLayout().scale * FRAME_SCALE}
	height={context.stateGameDerived.boardLayout().height * context.stateGameDerived.boardLayout().scale * FRAME_SCALE}
/>

</InkFinish>

{#if context.stateGame.boardExpansion.active}
	<Text text={gameText('dohyoRise', { n: context.stateGame.boardExpansion.rows })} anchor={.5}
		x={context.stateGameDerived.boardLayout().x}
		y={context.stateGameDerived.boardLayout().y - context.stateGameDerived.boardLayout().height * context.stateGameDerived.boardLayout().scale / 2 - 35}
		style={{fontFamily: GAME_FONT, fontSize: 32, fill: 0xefeadc, stroke: {color: 0xc47d60, width: 6}}} />
{/if}
