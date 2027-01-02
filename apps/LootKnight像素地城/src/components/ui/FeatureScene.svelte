<script lang="ts">
	/**
	 * What a feature does as a small live picture, made of the game's own drawings: the knight running (`dash`), him and the
	 * boss eye to eye (`duel`), the gates (`gate`), the chest (`chest`), the boss in his lair (`lair`). 88 x 56 dots at the
	 * page's `--d`; `--cut` takes that many dots off either side in a narrow place.
	 */
	import { assetSrc, figureIdle, symbolAct } from '../../game/htmlActs';
	import PixelAnim from './PixelAnim.svelte';
	import DisplayWord from './DisplayWord.svelte';

	export type Scene = 'dash' | 'duel' | 'gate' | 'chest' | 'lair';
	type Props = { scene: Scene; dot: number };
	const props: Props = $props();
</script>

<div class="window" aria-hidden="true">
	<div class="view {props.scene}">
		{#if props.scene === 'dash'}
			<i class="wall"></i>
			<div class="run"><PixelAnim atlas={assetSrc('hhCarDrive')} fps={15} flip /></div>
		{:else if props.scene === 'duel'}
			<i class="far"></i>
			<div class="left"><PixelAnim {...figureIdle('driver')} flip /></div>
			<div class="right"><PixelAnim {...figureIdle('rival')} /></div>
			<div class="versus"><DisplayWord text="VS" dot={props.dot} /></div>
		{:else if props.scene === 'gate'}
			{#each [0, 1, 2] as k (k)}
				<div class="act" style:left={`calc(var(--d) * ${44 + (k - 1) * 46})`}><PixelAnim {...symbolAct('S')} pauseMs={1900} delayMs={500 + k * 260} /></div>
			{/each}
		{:else if props.scene === 'lair'}
			<div class="boss"><PixelAnim {...figureIdle('rival')} /></div>
		{:else}
			<div class="act"><PixelAnim {...symbolAct('KILL')} pauseMs={1300} delayMs={1200} /></div>
		{/if}
	</div>
	<b></b>
</div>

<style lang="scss">
	@function dots($n) {
		@return calc(var(--d) * #{$n});
	}
	@keyframes wall {
		to { background-position-x: dots(-64); }
	}
	.window {
		position: relative;
		flex: none;
		width: calc(var(--d) * (88 - 2 * var(--cut, 0)));
		height: dots(56);
		overflow: hidden;
		background: var(--capo-ink-deep);
		image-rendering: pixelated;
	}
	.view { position: absolute; top: 0; left: calc(var(--d) * var(--cut, 0) * -1); width: dots(88); height: dots(56); }
	/* its sunken frame, over everything in it */
	b { position: absolute; inset: 0; box-shadow: inset 0 0 0 var(--d) var(--capo-ink-deep), inset 0 0 0 dots(2) var(--capo-gold-dark), inset 0 0 0 dots(3) var(--capo-ink-deep); }
	.view div { position: absolute; }
	i { position: absolute; display: block; }
	.window :global(canvas) { height: auto; }

	.act { left: dots(44); top: dots(29); transform: translate(-50%, -50%); :global(canvas) { width: dots(72); } }
	.gate, .chest, .lair { background: var(--lk-cell-special) center / dots(88) dots(58); }
	/* the wall goes by behind him */
	.wall { inset: 0; background: var(--lk-cell-high) 0 0 / dots(64) dots(56); animation: wall 0.5s steps(16) infinite; }
	.run { left: dots(-94); top: dots(-42); :global(canvas) { width: dots(280); } }
	.duel { background: var(--lk-cell-high) left / dots(70) dots(58) no-repeat; }
	.far { inset: 0 0 0 50%; background: var(--lk-cell-special) right / dots(70) dots(58); box-shadow: dots(-1) 0 0 var(--capo-ink-deep); }
	.left { left: dots(-86); top: dots(-56); :global(canvas) { width: dots(200); } }
	.right { right: dots(-66); top: dots(-66); :global(canvas) { width: dots(160); } }
	.boss { left: dots(-34); top: dots(-66); :global(canvas) { width: dots(160); } }
	.versus { left: dots(44); bottom: dots(4); transform: translateX(-50%); }
	@media (prefers-reduced-motion: reduce) {
		.wall { animation: none; }
	}
</style>
