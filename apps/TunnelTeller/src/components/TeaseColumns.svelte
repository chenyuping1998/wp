<script lang="ts">
	/**
	 * The reels that keep spinning after two dynamite (the expectation beat "one more stick", house rule A6).
	 * Drawn OVER the spinning strip (Board.svelte), from the game's own painted parts only (2026-12-02; before,
	 * a code-drawn rounded rectangle and a pale fill under the reels showed only as a thin line between them):
	 *   - the reel framed in the gilded timber (ttTeaseFrame: the cards' own frame recoloured gold, tiled to
	 *     a whole reel; design/win_1202/build_win_parts.py), breathing with an additive twin;
	 *   - two lit-fuse sparks (ttSpark) running round the frame;
	 *   - embers (ttFxSparkle) rising inside the reel.
	 * The stopped cells darken except the dynamite (Symbol.svelte, teasing).
	 */
	import { Container, Sprite } from 'pixi-svelte';
	import { getContext } from '../game/context';
	import { clock } from '../game/clock.svelte';
	import { SYMBOL_SIZE, BOARD_SIZES } from '../game/constants';
	import { beatPos, onBeat, jitterAt, drawnCycle } from '../game/drawnTime';

	const context = getContext();
	// shown once the reels before the first teasing reel are down, on the teasing reels still running
	const live = $derived.by(() => {
		const tease = context.stateGame.teaseReels;
		const board = context.stateGame.board;
		if (!tease.length) return [];
		for (let r = 0; r < tease[0]; r++) if (board[r]?.reelState.motion !== 'stopped') return [];
		return tease.filter((r) => board[r]?.reelState.motion !== 'stopped');
	});
	// 12-14 (hand-drawn timing): everything here is drawn on twos - the sparks take a place per drawing round the
	// frame, the embers rise a step and change size with it - and the frame's glow beats in four held states on
	// threes (the same two beats a second the sine had). Nothing fades.
	const t = $derived(live.length ? onBeat(clock.now / 1000, 2) : 0);
	const pulse = $derived(live.length ? drawnCycle([1, 0.55, 0.1, 0.55], clock.now / 1000, 3) : 0); // 12-16: eased between the four states
	const W = SYMBOL_SIZE - 4;
	const H = BOARD_SIZES.height - 4;
	/** a point on the frame's centre line, u in [0, 1) clockwise from the top-left, and its heading */
	const inset = 9;
	const perimeter = 2 * (W - 2 * inset) + 2 * (H - 2 * inset);
	const along = (u: number) => {
		const w = W - 2 * inset, h = H - 2 * inset;
		let d = (((u % 1) + 1) % 1) * perimeter;
		if (d < w) return { x: -w / 2 + d, y: -h / 2, rot: 0 };
		d -= w;
		if (d < h) return { x: w / 2, y: -h / 2 + d, rot: Math.PI / 2 };
		d -= h;
		if (d < w) return { x: w / 2 - d, y: h / 2, rot: Math.PI };
		d -= w;
		return { x: -w / 2, y: h / 2 - d, rot: -Math.PI / 2 };
	};
	const LOOP = 1.3; // seconds per lap
	const sparks = $derived([0, 0.5].map((o) => along(t / LOOP + o)));
	const EMBERS = [0, 1, 2, 3, 4];
	const ember = (i: number) => {
		const u = (t / 1.15 + i / EMBERS.length) % 1;
		const n = beatPos(t, 2); // 12-16: the wander and the turn run every frame
		// an ember is small, full, small as it rises and wanders a few px each drawing
		return { x: (((i * 37) % 5) - 2) * W * 0.16 + jitterAt(n, i) * 4, y: H / 2 - 30 - u * (H - 60), s: Math.sin(Math.PI * u), r: n * 0.5 + i };
	};
	const SPARK_W = SYMBOL_SIZE * 0.62;
</script>

{#each live as r (r)}
	<Container x={r * SYMBOL_SIZE + SYMBOL_SIZE / 2} y={BOARD_SIZES.height / 2}>
		{#each EMBERS as i (i)}
			<Sprite key="ttFxSparkle" anchor={0.5} x={ember(i).x} y={ember(i).y} rotation={ember(i).r} width={SYMBOL_SIZE * 0.2 * ember(i).s} height={SYMBOL_SIZE * 0.2 * ember(i).s} visible={ember(i).s > 0.2} />
		{/each}
		<Sprite key="ttTeaseFrame" anchor={0.5} width={W} height={H} />
		<!-- the frame breathes: an additive twin of the painted frame (12-24: 0.7 turned the gold lemon) -->
		<Sprite key="ttTeaseFrame" anchor={0.5} width={W} height={H} blendMode="add" alpha={0.14 * pulse} />
		{#each sparks as s, i (i)}
			<Sprite key="ttSpark" anchor={{ x: 0.84, y: 0.48 }} x={s.x} y={s.y} rotation={s.rot} width={SPARK_W} height={(SPARK_W * 312) / 593} />
		{/each}
	</Container>
{/each}
