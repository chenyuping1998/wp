<script lang="ts">
	import type { Snippet } from 'svelte';

	import { getContextEventEmitter } from 'utils-event-emitter';
	import type { EmitterEventModal } from 'components-ui-html/src/types';

	import { gameText } from '../../game/i18nText';

	// Copy of components-ui-html's ModalSettingsSound with one change: the toggle
	// caption was the literal 'ON' / 'OFF' in every language (QA 11-11: German
	// settings read ON). It now comes from game/i18nText (16 locales).
	// 12-12 polish: one stone plaque per volume — pixel icon, name, value, a stepped gold track with a square
	// thumb, and a gold (on) / stone (off) toggle. The range input is still the control (0–100, drags to 0:
	// review 11-19), only its look changed.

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
	<span class="icon" aria-hidden="true">
		<svg viewBox="0 0 12 12" shape-rendering="crispEdges">
			{#if kind === 'master'}
				<path d="M1 4h2v4H1zM3 4h1V3h1V2h1v8H5V9H4V8H3z" />
				{#if value > 0}<path d="M8 4h1v4H8zM10 2h1v8h-1z" />{:else}<path d="M8 4h1v1H8zM9 5h1v2H9zM10 7h1v1h-1zM10 4h1v1h-1zM8 7h1v1H8z" />{/if}
			{:else if kind === 'music'}
				<path d="M4 1h7v2H6v6H5v1H2V9H1V7h1V6h3V3H4zM9 3h1v5H9v1H6V7h1V6h2z" />
			{:else}
				<path d="M10 1h1v2h-1v1H9v1H8v1H7v1H6V6h1V5h1V4h1V3h1zM3 6h1v1h1v1h1v1H5v1H4v1H2v-1H1V9h1V8h1zM5 6h1v1H5z" />
			{/if}
		</svg>
	</span>
	<span class="label">{@render children()}</span>
	<b class="val">{value}</b>
	<input bind:value type="range" min="0" max="100" class="range" style:--pct={`${value}%`} />
	<button type="button" class="tog" class:on={value > 0} aria-pressed={value > 0} onclick={toggle}>
		{value > 0 ? gameText('soundOn') : gameText('soundOff')}
	</button>
</div>

<style lang="scss">
	.lk-snd {
		display: grid;
		grid-template-columns: 2.6rem 1fr auto 5rem;
		grid-template-areas:
			'icon label val tog'
			'icon range range tog';
		align-items: center;
		column-gap: 0.7rem;
		row-gap: 0.35rem;
		padding: 0.6rem 0.8rem 0.65rem 0.6rem;
		background: linear-gradient(180deg, #2c3148 0%, var(--capo-ink-deep) 85%);
		box-shadow: inset 3px 3px 0 var(--lk-stone), inset -3px -3px 0 #000;
		transition: filter 0.15s steps(2);
		&.off { filter: saturate(0.35) brightness(0.85); }
	}
	.icon {
		grid-area: icon;
		display: flex;
		align-items: center;
		justify-content: center;
		width: 2.6rem;
		height: 2.6rem;
		background: var(--capo-ink-deep);
		box-shadow: inset 2px 2px 0 #000, inset -2px -2px 0 var(--lk-stone);
		svg { width: 1.6rem; height: 1.6rem; fill: var(--capo-gold-light); filter: drop-shadow(2px 2px 0 #000); }
	}
	.label {
		grid-area: label;
		font-family: var(--hm-title-font);
		font-size: 0.9rem;
		letter-spacing: 0.06em;
		text-transform: uppercase;
		color: var(--capo-parchment);
		text-align: start;
	}
	.val {
		grid-area: val;
		min-width: 2.2em;
		text-align: end;
		font-family: var(--hm-number-font);
		font-size: 1rem;
		font-variant-numeric: tabular-nums;
		color: var(--capo-gold-light);
		text-shadow: 2px 2px 0 #000;
	}

	/* a stepped track: gold up to the value, slate after, a square gold thumb */
	.range {
		grid-area: range;
		appearance: none;
		-webkit-appearance: none;
		width: 100%;
		height: 22px;
		margin: 0;
		padding: 0;
		background: transparent !important;
		border: 0 !important;
		cursor: pointer;
		&::-webkit-slider-runnable-track {
			height: 10px;
			background: linear-gradient(90deg, var(--capo-gold) 0 var(--pct), var(--lk-slate) var(--pct) 100%);
			box-shadow: inset 0 -3px 0 rgba(0, 0, 0, 0.35), 0 0 0 2px #000;
		}
		&::-moz-range-track {
			height: 10px;
			background: linear-gradient(90deg, var(--capo-gold) 0 var(--pct), var(--lk-slate) var(--pct) 100%);
			box-shadow: inset 0 -3px 0 rgba(0, 0, 0, 0.35), 0 0 0 2px #000;
		}
		&::-webkit-slider-thumb {
			-webkit-appearance: none;
			width: 14px;
			height: 22px;
			margin-top: -6px;
			border: 0;
			border-radius: 0;
			background: var(--capo-gold-light);
			box-shadow: inset -3px -3px 0 var(--capo-gold-dark), 0 0 0 2px #000, 2px 2px 0 2px rgba(0, 0, 0, 0.5);
		}
		&::-moz-range-thumb {
			width: 14px;
			height: 22px;
			border: 0;
			border-radius: 0;
			background: var(--capo-gold-light);
			box-shadow: inset -3px -3px 0 var(--capo-gold-dark), 0 0 0 2px #000;
		}
		&:focus-visible::-webkit-slider-thumb { background: #fff3c4; }
	}

	.tog {
		grid-area: tog;
		align-self: center;
		height: 2.6rem;
		padding: 0 0.2rem;
		border: 10px solid transparent;
		border-image: var(--lk-btn-stone) 32 fill / 10px stretch;
		image-rendering: pixelated;
		background: none;
		font-family: var(--hm-title-font);
		font-weight: 700;
		font-size: 0.85rem;
		letter-spacing: 0.08em;
		color: var(--capo-parchment);
		cursor: pointer;
		transition: transform 0.1s steps(2);
		&.on {
			border-image-source: var(--lk-btn-gold);
			color: var(--capo-ink-deep);
		}
		&:hover, &:focus-visible {
			transform: translateY(-2px);
			border-image-source: var(--lk-btn-stone-lit);
			&.on { border-image-source: var(--lk-btn-gold-lit); }
		}
	}

	@media (max-width: 420px) {
		.lk-snd { grid-template-columns: 2.2rem 1fr auto 4.2rem; column-gap: 0.5rem; }
	}
</style>
