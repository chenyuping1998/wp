<script lang="ts">
	/**
	 * The reels that keep spinning after two scatters (the expectation beat "one more card", house rule A6).
	 * Drawn OVER the spinning strip (Board.svelte), from the game's own painted parts only (2026-12-02; before,
	 * a code-drawn rounded rectangle and a pale fill under the reels showed only as a thin line between them):
	 *   - the reel framed in the striped rope (ypTeaseFrame: art batch B cell-frames a at one reel's proportions,
	 *     design/install_batch_b.py fx), breathing with an additive twin;
	 * 12-23 (Stone, qa/audit-1223/decide/2_respin.jpg): the two stars running round the frame and the sparkles rising
	 * inside the reel are gone; that beat had six layers moving at once.
	 * The stopped cells darken except the scatters (Symbol.svelte, teasing).
	 * Two copies in Board.svelte: one over the reel engine's strips, one (`respin`) over a respin board's own spinning
	 * cells (RespinCells.svelte). Which reels run is symbolWin.svelte.ts teaseLiveReels for both (2026-12-07: a
	 * respin's tease showed no frame).
	 */
	import { Container, Sprite } from 'pixi-svelte';
	import { clock } from '../game/clock.svelte';
	import { fx } from '../game/stateFx.svelte';
	import { teaseLiveReels } from '../game/symbolWin.svelte';
	import { SYMBOL_SIZE, BOARD_SIZES } from '../game/constants';

	const props: { respin?: boolean } = $props();
	// shown once the reels before the first teasing reel are down, on the teasing reels still running; one copy for
	// the reel engine's spin, the `respin` one for a respin board's own cells
	const live = $derived(!!fx.respin === !!props.respin ? teaseLiveReels() : []);
	const t = $derived(live.length ? clock.now / 1000 : 0);
	const pulse = $derived(0.5 + 0.5 * Math.sin(t * Math.PI * 4));
	const W = SYMBOL_SIZE - 4;
	const H = BOARD_SIZES.height - 4;
</script>

{#each live as r (r)}
	<Container x={r * SYMBOL_SIZE + SYMBOL_SIZE / 2} y={BOARD_SIZES.height / 2}>
		<Sprite key="ypTeaseFrame" anchor={0.5} width={W} height={H} />
		<!-- the frame breathes: an additive twin of the painted frame -->
		<Sprite key="ypTeaseFrame" anchor={0.5} width={W} height={H} blendMode="add" alpha={0.25 + 0.45 * pulse} />
	</Container>
{/each}
