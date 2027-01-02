<script lang="ts">
	import { onMount } from 'svelte';

	import { stateGame } from '../game/stateGame.svelte';
	import { idleCount } from '../game/idleClock.svelte';
	import { SYMBOL_SIZE, REEL_PADDING, BOARD_DIMENSIONS } from '../game/constants';
	import { WIN_GLOSS_COLOR } from '../game/winLayers';
	import TileSheen, { type SheenCell } from './TileSheen.svelte';
	import { hasIdleAct } from './SymbolFlipWin.svelte';
	import { hasFangSpineIdle } from './FangSymbolWin.svelte';
	import { getContextApp } from 'pixi-svelte';

	// THE SETTLED BOARD IS NOT A STILL PICTURE.
	//
	// Between spins a highlight crosses ONE tile, then, a few seconds later,
	// another: never the same one twice running, never two at once. It is the
	// same Blender-rendered sheen a winning tile gets (TileSheen), at rest and a
	// little fainter. Together with the breath in idleBreathe.ts this answers
	// the review note "static symbols" without making the board busy: most
	// tiles are still at any moment, and the eye is given one thing to follow.
	//
	// It runs only while the board is actually at rest: the symbols report that
	// themselves through the shared idle clock (they leave it while a reel blurs
	// or a landing plays), and a win presentation owns the board while it shows.
	//
	// Every other beat or so the chosen tile is one with an IDLE ACT instead (Blender, acts_mummy.py
	// MUMMY_IDLE: the sarcophagus lid creaks open, the jar's lid rattles, the fish flicks its tail...). Then
	// that tile performs and gets no sheen; acts are kept at least ACT_GAP_MS apart so the board never busies.
	const SWEEP_MS = 640, ACT_MS = 1000, ACT_GAP_MS = 5500;
	const app = getContextApp();
	const cellCount = BOARD_DIMENSIONS.x * BOARD_DIMENSIONS.y;
	const symbolAt = (pick: number) =>
		stateGame.board[pick % BOARD_DIMENSIONS.x]?.reelState.symbols[1 + Math.floor(pick / BOARD_DIMENSIONS.x)]?.rawSymbol.name;
	let cells = $state<SheenCell[]>([]);
	let last = -1, serial = 0;

	onMount(() => {
		let raf = 0, startedAt = 0, nextAt = performance.now() + 1800, busy = false, lastActAt = -ACT_GAP_MS, busyFor = SWEEP_MS;
		const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
		const tick = (now: number) => {
			raf = requestAnimationFrame(tick);
			const resting = !reduced && !stateGame.winLitCells && idleCount() >= BOARD_DIMENSIONS.x * BOARD_DIMENSIONS.y * 0.8;
			if (busy) {
				if (now - startedAt > busyFor || !resting) {
					busy = false; cells = []; nextAt = now + 2400 + Math.random() * 2200;
					if (!resting) stateGame.idleAct = null;
				}
			} else if (resting && now >= nextAt) {
				// No white sweep any more (it read as odd, see Fang): the settled board's life is the idle acts alone.
				const actors = now - lastActAt >= ACT_GAP_MS
					? Array.from({ length: cellCount }, (_, i) => i).filter((i) => {
						const name = symbolAt(i) ?? '';
						return i !== last && (hasFangSpineIdle(app.stateApp.loadedAssets, name) || hasIdleAct(app.stateApp.loadedAssets, name));
					})
					: [];
				if (!actors.length) { nextAt = now + 900; return; }
				const pick = actors[Math.floor(Math.random() * actors.length)];
				last = pick;
				const reel = pick % BOARD_DIMENSIONS.x, row = 1 + Math.floor(pick / BOARD_DIMENSIONS.x);
				startedAt = now; busy = true;
				lastActAt = now; busyFor = ACT_MS;
				stateGame.idleAct = { reel, row, key: serial++ };
			} else if (!resting) nextAt = Math.max(nextAt, now + 900);
		};
		raf = requestAnimationFrame(tick);
		return () => { cancelAnimationFrame(raf); stateGame.idleAct = null; };
	});
</script>


