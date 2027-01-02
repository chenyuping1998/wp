<script lang="ts">
	/** A piece of the interface's own art in a menu (design/build_ui_kit.py), `dot` css pixels to the dot or as large as the
	 *  page's own dot, `--d`. Decoration: what it stands for is said beside it. */
	import { KIT_ART, KIT_SIZE } from '../../game/kitArt';
	import { assetSrc } from '../../game/htmlActs';

	type Props = { name: keyof typeof KIT_ART; dot?: number };
	const props: Props = $props();
	const spot = $derived(KIT_ART[props.name]);
	const url = `url("${assetSrc('lkUiKit').replace(/json$/, 'webp')}")`;
	const unit = $derived(props.dot ? `${props.dot}px` : 'var(--d, 2px)');
</script>

<span
	aria-hidden="true"
	style:width={`calc(${unit} * ${spot[2]})`}
	style:height={`calc(${unit} * ${spot[3]})`}
	style:background-image={url}
	style:background-size={`calc(${unit} * ${KIT_SIZE[0]}) calc(${unit} * ${KIT_SIZE[1]})`}
	style:background-position={`calc(${unit} * ${-spot[0]}) calc(${unit} * ${-spot[1]})`}
></span>

<style>
	span {
		display: inline-block;
		flex: none;
		image-rendering: pixelated;
		vertical-align: middle;
	}
</style>
