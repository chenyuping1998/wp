<script lang="ts">
	import type { Snippet } from 'svelte';

	import { getContextEventEmitter } from 'utils-event-emitter';
	import type { EmitterEventModal } from 'components-ui-html/src/types';

	import { gameText } from '../../game/i18nText';
	import KitArt from './KitArt.svelte';
	import VolumeRange from './VolumeRange.svelte';

	// One volume: its icon, name and figure, a track that drags to 0 (review 11-19), and a switch in the player's language.

	type Props = {
		value: number;
		kind?: 'master' | 'music' | 'fx';
		children: Snippet;
	};

	let { value = $bindable(), kind = 'master', children }: Props = $props();
	const { eventEmitter } = getContextEventEmitter<EmitterEventModal>();
	const toggle = () => {
		eventEmitter.broadcast({ type: 'soundPressGeneral' });
		value = value === 0 ? 50 : 0;
	};
</script>

<div class="lk-snd" class:off={value === 0}>
	<span class="icon"><KitArt name={kind === 'music' ? (value ? 'ic_lute' : 'ic_lute_off') : kind === 'master' ? (value ? 'ic_horn' : 'ic_horn_off') : 'ic_bolt'} /></span>
	<span class="label">{@render children()}</span>
	<b class="val">{value}</b>
	<span class="track"><VolumeRange bind:value label={kind} /></span>
	<button type="button" class="tog" class:on={value > 0} aria-pressed={value > 0} onclick={toggle}>
		{value > 0 ? gameText('soundOn') : gameText('soundOff')}
	</button>
</div>

<style lang="scss">
	@function dots($n) {
		@return calc(var(--d) * #{$n});
	}
	.lk-snd {
		display: grid;
		grid-template: 'icon label val tog' 'icon range range tog' / dots(20) 1fr auto dots(38);
		align-items: center;
		gap: dots(2) dots(5);
		border: dots(8) solid transparent;
		border-image: var(--pl-well);
		margin-bottom: dots(4);
		&.off { filter: saturate(0.3) brightness(0.85); }
	}
	.icon { grid-area: icon; display: grid; place-items: center; }
	.label { grid-area: label; font: 700 max(10px, dots(6.667)) / 1.2 var(--hm-title-font); }
	.val { grid-area: val; font: 700 max(10px, dots(6.667)) / 1 var(--hm-number-font); color: var(--capo-gold-light); }
	.track { grid-area: range; display: flex; }
	.tog {
		grid-area: tog;
		box-sizing: border-box;
		height: dots(24);
		padding: 0;
		border: solid transparent;
		border-width: dots(9) dots(6);
		border-image: var(--pl-stone);
		background: none;
		image-rendering: pixelated;
		font: 700 max(10px, dots(6.667)) / #{dots(6)} var(--hm-title-font);
		white-space: nowrap;
		display: flex;
		align-items: center;
		justify-content: center;
		color: var(--capo-bone);
		cursor: pointer;
		&:hover { border-image: var(--pl-stone-lit); }
		&.on { border-image: var(--pl-gold); color: var(--capo-ink-deep); &:hover { border-image: var(--pl-gold-lit); } }
		&:focus-visible { outline: var(--d) solid var(--capo-gold-light); }
	}
</style>
