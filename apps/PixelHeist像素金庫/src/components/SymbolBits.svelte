<script lang="ts">
	import { Graphics } from 'pixi-svelte';

	import { BOARD_ART_DOT as U } from '../game/constants';
	import { bitsAt } from '../game/symbolBits';

	/** What a symbol sheds while it acts (game/symbolBits.ts), on the art-pixel grid round the cell's centre. Mounted from the
	 *  start, drawn empty: a layer mounted late would come up over the amount. */
	type Props = { name: string; phase: 'win' | 'land'; t: number };
	const props: Props = $props();
	const dots = $derived(bitsAt(props.name, props.phase, props.t));
</script>

<Graphics
	draw={(g) => {
		g.clear();
		for (const [x, y, color, alpha] of dots) g.rect(x * U, y * U, U, U).fill({ color, alpha });
	}}
/>
