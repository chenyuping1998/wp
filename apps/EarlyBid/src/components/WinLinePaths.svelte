<script lang="ts">
	import { birdX, LEAVE, RIBBON_X0, winLines, type WinLine } from '../game/winLines.svelte';
	import WinRibbon from './WinRibbon.svelte';

	/**
	 * The ribbons of the pay lines: OVER the paying cards and UNDER their pictures, so they can be as wide as a ribbon and
	 * still cover no word and no face. A bird pulls each of them in (WinLines.svelte); up to four of them stay and ripple
	 * until the volley leaves, more of them only stream through.
	 */
	const count = $derived(winLines.lines.length);
	const width = $derived(count >= 9 ? 17 : count > 4 ? 20 : count >= 3 ? 23 : 27);
	/** how much of a passing ribbon is out at once */
	const STREAM = 330;

	const stretch = (line: WinLine) => {
		const flown = winLines.at - line.launch;
		const head = Math.min(line.endX, birdX(flown));
		if (winLines.streaming) return { from: Math.max(RIBBON_X0, birdX(flown) - STREAM), to: head };
		// at the end it runs out to the right, after its bird
		const u = Math.max(0, Math.min(1, (winLines.at - (winLines.total_ms - LEAVE)) / (LEAVE - 20)));
		return { from: RIBBON_X0 + (line.endX - RIBBON_X0) * u ** 1.6, to: head };
	};
</script>

{#each winLines.lines as line (line.lineIndex)}
	{@const s = stretch(line)}
	<WinRibbon {line} from={s.from} to={s.to} {width} at={winLines.at} />
{/each}
