<script lang="ts">
	import assets from '../../game/assets';
	import { WORDMARKS } from '../../game/wordmarks';

	type Props = { text: string; height?: string };
	const props: Props = $props();
	const art = $derived(WORDMARKS[props.text]);
	const src = $derived(art ? assets[art.key as keyof typeof assets].src : undefined);
</script>

{#if src}
	<img {src} alt="" style:height={props.height ?? '1.35em'} />
	<span class="transcript">{props.text}</span>
{:else}
	{props.text}
{/if}

<style>
	img { display: block; margin-inline: auto; max-width: 100%; object-fit: contain; image-rendering: pixelated; }
	.transcript { position: absolute; width: 1px; height: 1px; clip-path: inset(50%); overflow: hidden; white-space: nowrap; }
</style>
