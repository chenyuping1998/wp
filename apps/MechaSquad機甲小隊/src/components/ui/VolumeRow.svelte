<script lang="ts">
	/**
	 * One volume: the glyph is an on/off switch that remembers its level, the track drags all the way to a true 0 (Stake
	 * review 2026-11: "the music continues to play even after it has been disabled"). `named` writes the name and the level
	 * over the track (the settings page); the menu's two rows are glyph and track only.
	 */
	import BarIcon from './BarIcon.svelte';

	type Props = { kind: 'master' | 'sfx' | 'music'; label: string; value: number; named?: boolean };
	let { kind, label, value = $bindable(), named = false }: Props = $props();

	const SNAP_TO_OFF = 4;
	let lastOn = 75;
	const set = (v: number) => {
		value = v <= SNAP_TO_OFF ? 0 : v;
		if (value > 0) lastOn = value;
	};
	const toggle = () => {
		if (value > 0) {
			lastOn = value;
			value = 0;
		} else value = lastOn;
	};
</script>

<div class="volume">
	<button type="button" class="glyph" class:off={value === 0} aria-pressed={value > 0} aria-label={label} onclick={toggle}>
		<BarIcon kind={kind === 'master' ? 'sfx' : kind} bare />
		{#if value === 0}<svg viewBox="-20 -20 40 40" aria-hidden="true"><path d="M-14 12 L14 -12" /></svg>{/if}
	</button>
	<div class="track">
		{#if named}<div class="name"><span>{label}</span><b>{value}</b></div>{/if}
		<input
			type="range"
			min="0"
			max="100"
			aria-label={label}
			{value}
			oninput={(e) => {
				set(Number(e.currentTarget.value));
				// the snap leaves the knob where the finger is unless it is told
				e.currentTarget.value = String(value);
			}}
			style:--pct={`${value}%`}
		/>
	</div>
</div>

<style lang="scss">
	.volume { display: flex; align-items: center; gap: 12px; padding: 0 14px; }
	.glyph { position: relative; flex: none; width: 32px; height: 40px; display: grid; place-items: center; padding: 0; border: 0; background: none; color: #fff; cursor: pointer; }
	.glyph :global(.bar-icon) { width: 30px; height: 30px; }
	.glyph.off :global(.bar-icon) { opacity: 0.5; }
	.glyph > svg { position: absolute; width: 32px; height: 32px; }
	.glyph path { stroke: var(--gs-accent); stroke-width: 4.5; stroke-linecap: round; }
	.track { flex: 1; min-width: 0; }
	.name { display: flex; justify-content: space-between; gap: 12px; font-size: 14px; line-height: 1.2; }
	.name b { font-weight: 900; font-variant-numeric: tabular-nums; }
	input {
		-webkit-appearance: none;
		appearance: none;
		display: block;
		width: 100%;
		height: 32px;
		margin: 0;
		background: none;
		cursor: pointer;
		@mixin rail { height: 6px; border-radius: 3px; background: linear-gradient(var(--way, 90deg), var(--gs-accent) var(--pct), #ffffff40 var(--pct)); }
		@mixin knob { -webkit-appearance: none; box-sizing: border-box; width: 20px; height: 20px; border: 0; border-radius: 50%; background: #fff; box-shadow: 0 0 0 1.5px #0007; }
		&::-webkit-slider-runnable-track { @include rail; }
		&::-moz-range-track { @include rail; }
		&::-webkit-slider-thumb { @include knob; margin-top: -7px; }
		&::-moz-range-thumb { @include knob; }
		&:focus-visible { outline: 2px solid #fff; outline-offset: 0; border-radius: 6px; }
	}
	:global([dir='rtl']) input { --way: 270deg; }
	@media (hover: hover) {
		.glyph:hover { color: var(--gs-accent); }
	}
	@media (max-height: 499px) {
		.glyph { height: 32px; }
		input { height: 26px; }
		.name { font-size: 13px; }
	}
</style>
