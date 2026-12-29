<script lang="ts">
	import { CanvasSizeRectangle } from 'components-layout';

	import { seatShow } from '../game/seatShow.svelte';
</script>

<!-- the swan's beat: the room goes dark, the seats above this layer stay lit -->
{#if seatShow.quiet > 0.01}
	<CanvasSizeRectangle backgroundColor={0x14201c} backgroundAlpha={0.55 * seatShow.quiet} />
{/if}
