<script lang="ts">
	/** A volume's track, 0 to 100, which drags all the way to 0 (review 11-19). On the dots of `--d`. */
	type Props = { value: number; label: string };
	let { value = $bindable(), label }: Props = $props();
</script>

<input bind:value type="range" min="0" max="100" class="range" aria-label={label} style:--pct={`${value}%`} />

<style lang="scss">
	@function dots($n) {
		@return calc(var(--d) * #{$n});
	}
	.range {
		-webkit-appearance: none;
		appearance: none;
		width: 100%;
		height: dots(14);
		margin: 0;
		padding: 0 !important;
		background: none !important;
		border: 0 !important;
		cursor: pointer;
		@mixin track {
			height: dots(4);
			background: linear-gradient(90deg, var(--capo-gold) 0 var(--pct), var(--lk-stone) var(--pct) 100%);
			box-shadow: inset 0 var(--d) 0 rgba(255, 255, 255, 0.25), 0 0 0 var(--d) var(--capo-ink-deep);
		}
		@mixin knob {
			-webkit-appearance: none;
			box-sizing: border-box;
			width: dots(7);
			height: dots(12);
			border: 0;
			border-radius: 0;
			background: var(--capo-gold);
			box-shadow: inset var(--d) var(--d) 0 var(--capo-bone), inset dots(-1) dots(-1) 0 var(--capo-gold-dark), 0 0 0 var(--d) var(--capo-ink-deep);
		}
		&::-webkit-slider-runnable-track { @include track; }
		&::-moz-range-track { @include track; }
		&::-webkit-slider-thumb { @include knob; margin-top: dots(-4); }
		&::-moz-range-thumb { @include knob; }
	}
</style>
