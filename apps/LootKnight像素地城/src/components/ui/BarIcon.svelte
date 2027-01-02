<script lang="ts">
	/** A control of the bet bar as the rules' guide shows it: the bar's own pieces (ui/MummyBar.svelte), half the page's dot. */
	import { assetSrc } from '../../game/htmlActs';
	import { page } from '../../game/pageDot.svelte';
	import KitArt from './KitArt.svelte';

	type Kind = 'buy' | 'menu' | 'info' | 'paytable' | 'settings' | 'sfx' | 'music' | 'readout' | 'bet' | 'step' | 'spin' | 'auto' | 'turbo';
	const { kind, label = '' }: { kind: Kind; label?: string } = $props();
	const dot = $derived(Math.max(1, Math.round(page.dot * 0.62)));
	const ICON = { menu: 'ic_menu', info: 'ic_info', paytable: 'ic_pays', settings: 'ic_gear', sfx: 'ic_horn', music: 'ic_lute' } as const;
</script>

<span class="control {kind}" style:--d={`${dot}px`}>
	{#if kind === 'buy'}
		<KitArt name="bt_tile" /><img src={assetSrc('bbKILL')} alt="" />
	{:else if kind === 'spin'}
		<KitArt name="sb_shield" /><KitArt name="sb_arrows_00" />
	{:else if kind === 'auto' || kind === 'turbo'}
		<KitArt name="dk_disc" /><KitArt name={kind === 'auto' ? 'ic_auto' : 'ic_bolt_off'} />
	{:else if kind === 'step'}
		<span class="column"><KitArt name="ic_up" /><KitArt name="ic_down" /></span>
	{:else if kind === 'readout' || kind === 'bet'}
		<small class:long={label.length > 8}>{label}</small>
	{:else}
		<KitArt name={ICON[kind]} />
	{/if}
</span>

<style lang="scss">
	.control {
		display: grid;
		place-items: center;
		width: calc(var(--d) * 55);
		min-height: calc(var(--d) * 30);
		background: #1e2234;
		box-shadow: inset 0 0 0 var(--d) #151321, inset 0 0 0 calc(var(--d) * 2) #b87b39;
		image-rendering: pixelated;
		> :global(*) { grid-area: 1 / 1; }
	}
	.buy, .spin { background: none; box-shadow: none; }
	.column { display: grid; gap: calc(var(--d) * 3); }
	img { width: calc(var(--d) * 42); image-rendering: pixelated; }
	small { font: 700 calc(var(--d) * 10) / 1 var(--hm-title-font); color: #ffce73; text-align: center; &.long { font-size: 10px; } }
</style>
