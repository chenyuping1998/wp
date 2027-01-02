<script lang="ts">
	// The settled board: every few seconds ONE symbol plays its own idle act (the revolver twirls, the boot taps, the
	// watch ticks round...), then it is still again. Never two at once, never the same cell twice running, and never
	// while a reel turns or a win shows. Posters answer with a flutter of their own (PosterSymbol).
	import { onMount } from 'svelte';
	import { getContextApp } from 'pixi-svelte';
	import { stateGame } from '../game/stateGame.svelte';
	import { idleCount } from '../game/idleClock.svelte';
	import { BOARD_DIMENSIONS } from '../game/constants';
	import { hasFangSpineIdle } from './FangSymbolWin.svelte';

	const ACT_MS = 2450;
	const CELLS = BOARD_DIMENSIONS.x * BOARD_DIMENSIONS.y;
	const app = getContextApp();
	const symbolAt = (pick: number) =>
		stateGame.board[pick % BOARD_DIMENSIONS.x]?.reelState.symbols[1 + Math.floor(pick / BOARD_DIMENSIONS.x)]?.rawSymbol.name ?? '';

	onMount(() => {
		if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
		let last = -1, serial = 1, endAt = 0, nextAt = performance.now() + 2200;
		const timer = setInterval(() => {
			const now = performance.now();
			const resting = !document.hidden && !stateGame.winLitCells && idleCount() >= CELLS * 0.75;
			if (stateGame.idleAct) {
				if (now < endAt && resting) return;
				stateGame.idleAct = null;
				nextAt = now + 1500 + Math.random() * 1900;
				return;
			}
			if (!resting) { nextAt = Math.max(nextAt, now + 1100); return; }
			if (now < nextAt) return;
			const actors = Array.from({ length: CELLS }, (_, i) => i).filter((i) => {
				const name = symbolAt(i);
				return i !== last && (name === 'B' || hasFangSpineIdle(app.stateApp.loadedAssets, name));
			});
			if (!actors.length) { nextAt = now + 900; return; }
			// the picture symbols carry the show; the letters take a turn now and then
			const high = actors.filter((i) => !symbolAt(i).startsWith('L'));
			const pool = high.length && Math.random() < 0.7 ? high : actors;
			last = pool[Math.floor(Math.random() * pool.length)];
			endAt = now + ACT_MS;
			stateGame.idleAct = { reel: last % BOARD_DIMENSIONS.x, row: 1 + Math.floor(last / BOARD_DIMENSIONS.x), key: serial++ };
		}, 120);
		return () => { clearInterval(timer); stateGame.idleAct = null; };
	});
</script>
