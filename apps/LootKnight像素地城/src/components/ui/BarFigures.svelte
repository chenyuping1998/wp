<script lang="ts">
	/** An amount on the bar, in the metal face or the plain one (game/barFigures.ts). Its capitals stand centred on y. */
	import { Container } from 'pixi-svelte';
	import type { FigureSetting } from '../../game/barFigures';
	import type { Metal } from '../../game/displayText';
	import { DISPLAY_RAMPS } from '../../game/displayGlyphs';
	import DisplayText from '../DisplayText.svelte';
	import PixelText from '../PixelText.svelte';

	type Props = { text: string; x?: number; y?: number; anchor?: number; metal?: Metal; setting: FigureSetting; maxWidth?: number };
	const { text, x = 0, y = 0, anchor = 0.5, metal = 'bone', setting, maxWidth }: Props = $props();
</script>

<Container {x} {y}>
	<Container visible={setting.metal}><DisplayText {text} {anchor} {metal} dot={setting.dot} even {maxWidth} /></Container>
	<Container visible={!setting.metal}><PixelText {text} {anchor} dot={setting.dot} fill={DISPLAY_RAMPS[metal][3]} {maxWidth} /></Container>
</Container>
