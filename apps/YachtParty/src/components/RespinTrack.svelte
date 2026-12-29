<script lang="ts">
	/**
	 * The respin track (fx.respinTrack; a base hand with a scatterRespin only), board units:
	 *   - every cell a paired scatter will drop into, framed in the painted gold rope (art batch C ypCellFrame; it flares
	 *     for a moment each time the track moves on and then breathes, both as the same drawing laid over itself
	 *     additively: the lit drawing, ypCellFrameLit, differs from it by 2.8 % of its outline and is not loaded, a
	 *     megabyte saved for the phone) with two painted chevrons (ypChevron) flowing down into it from its top edge;
	 *   - three painted row lamps on the housing's left rope, one per row: the rows the deciding scatter has left are
	 *     out (ypLampOff), its own row white (ypLampWhite), the rows it can still drop to gold (ypLampGold); their glow
	 *     is the lamp drawn again additively, larger. On the bottom row (the last respin) the frames go and every lamp
	 *     goes out after a short white flash.
	 * Drawn in Board.svelte over the respin's own spinning cells and under the unmasked layer, so a held scatter
	 * standing 1.2x out of its cell stays over its frame. Always mounted (a fixed pool of frames, shown or hidden):
	 * a pixi child mounted later would be appended over the layers after it. Adds no time: the handlers only set it.
	 */
	import { Container, Sprite } from 'pixi-svelte';
	import { fx } from '../game/stateFx.svelte';
	import { clock } from '../game/clock.svelte';
	import { TIMING } from '../game/refTiming';
	import { SYMBOL_SIZE, SYMBOL_SCALE, BOARD_DIMENSIONS } from '../game/constants';
	import PaintedPlate from './PaintedPlate.svelte';

	const S = SYMBOL_SIZE;
	const TILE = S * SYMBOL_SCALE;
	const FADE = TIMING.yacht.respinTrackFade * 1000;
	/** a frame: the cell plus 4 units a side (the rope sits on the tile's edge); the texture is 512 square */
	const W = TILE + 8;
	/** the frames flare this long after the track moves on (ms) */
	const LIT_MS = 420;
	/** the housing's left rope runs 30 units outside the board's edge (stageLayout FRAME_SCALE_X): the lamps sit on it */
	const LAMP_X = -15;
	/** a lamp's drawn height (ypLampOff/White/Gold, 108 x 128) */
	const LAMP_H = 24;
	const LAMP_W = (LAMP_H * 108) / 128;
	/** a chevron 30 units wide (ypChevron, 160 x 85) */
	const CHEV_W = 30;
	const CHEV_H = (CHEV_W * 85) / 160;
	/** enough frames for two paired kinds */
	const POOL = 6;
	const now = $derived(clock.now);
	const track = $derived(fx.respinTrack);
	/** the whole track: in from its start, out from fadeAt */
	const alpha = $derived.by(() => {
		const t = track;
		if (!t) return 0;
		const a = Math.min(1, (now - t.start) / FADE);
		return t.fadeAt ? a * Math.max(0, 1 - (now - t.fadeAt) / FADE) : a;
	});
	/** the frames: in from the last change, out when the track closes */
	const frameAlpha = $derived.by(() => {
		const t = track;
		if (!t || !alpha) return 0;
		const a = Math.min(1, (now - t.at) / FADE);
		return alpha * (t.closedAt ? 0 : a);
	});
	const flare = $derived(track ? 0.6 * Math.max(0, 1 - (now - track.at) / LIT_MS) : 0);
	const pulse = $derived(0.5 + 0.5 * Math.sin((now / 1000) * Math.PI * 2.5));
	const flow = $derived(((now / 1000) % 0.8) / 0.8);
	/** a lamp's state: 0 out, 1 the deciding scatter's row (white), 2 a row it can still drop to (gold) */
	const lamp = (row: number) => (!track || track.closedAt ? 0 : row < track.row ? 0 : row === track.row ? 1 : 2);
	const LAMP_KEY = ['ypLampOff', 'ypLampWhite', 'ypLampGold'] as const;
	/** a closing track: every lamp goes out together, a quick flash first */
	const closing = $derived(track?.closedAt ? Math.max(0, 1 - (now - track.closedAt) / 350) : 0);
	const slots = $derived(Array.from({ length: POOL }, (_, i) => track?.frames[i] ?? null));
</script>

<Container alpha={alpha} visible={!!track && alpha > 0}>
	{#each slots as f, i (i)}
		{@const cx = f ? S * (f.reel + 0.5) : 0}
		{@const cy = f ? S * (f.row + 0.5) : 0}
		<Container x={cx} y={cy} visible={!!f && frameAlpha > 0} alpha={frameAlpha}>
			<PaintedPlate key="ypCellFrame" centred width={W} height={W} border={W / 512} />
			<PaintedPlate key="ypCellFrame" centred width={W} height={W} border={W / 512} blendMode="add" alpha={Math.max(flare, 0.12 + 0.22 * pulse)} />
			<!-- two chevrons flowing down into the cell from its top edge (the scatter above stands 1.2x out of its
			     cell, over this layer, so they run below its ribbon) -->
			{#each [0, 0.5] as k (k)}
				{@const u = (flow + k) % 1}
				<Sprite key="ypChevron" anchor={0.5} y={-W / 2 + 25 + u * 46} width={CHEV_W} height={CHEV_H} alpha={Math.sin(Math.PI * u)} />
			{/each}
		</Container>
	{/each}
	<!-- the row lamps on the rope -->
	{#each Array.from({ length: BOARD_DIMENSIONS.y }) as _l, row (row)}
		{@const state = lamp(row)}
		<Container x={LAMP_X} y={S * (row + 0.5)}>
			<Sprite key={LAMP_KEY[state]} anchor={0.5} width={LAMP_W} height={LAMP_H} />
			<!-- its glow: the same lamp drawn again, larger and additive (gold breathing, white steadier) -->
			<Sprite
				key={LAMP_KEY[state]}
				anchor={0.5}
				width={LAMP_W * 1.45}
				height={LAMP_H * 1.45}
				blendMode="add"
				visible={state > 0}
				alpha={state === 1 ? 0.3 + 0.2 * pulse : 0.2 + 0.25 * pulse}
			/>
			<Sprite key="ypLampWhite" anchor={0.5} width={LAMP_W * 1.6} height={LAMP_H * 1.6} blendMode="add" visible={closing > 0} alpha={0.7 * closing} />
		</Container>
	{/each}
</Container>
