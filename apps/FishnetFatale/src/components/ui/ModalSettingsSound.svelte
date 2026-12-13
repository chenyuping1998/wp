<script lang="ts">
	import type { Snippet } from 'svelte';

	import { getContextEventEmitter } from 'utils-event-emitter';
	import { Button } from 'components-shared';

	import BaseIcon from 'components-ui-html/src/components/BaseIcon.svelte';
	import BaseButtonContent from 'components-ui-html/src/components/BaseButtonContent.svelte';
	import type { EmitterEventModal } from 'components-ui-html/src/types';

	import { gameText } from '../../game/i18nText';

	// Copy of components-ui-html's ModalSettingsSound (after Hairpin Heat 12-11, Tunnel Teller 12-13) with two changes:
	// - the ON / OFF chip reads game/i18nText (16 locales; the shared one said 'ON' in German too);
	// - Fishnet Fatale 12-13: the volume slider is the bar menu's painted one (navy groove in chrome, turquoise fill,
	//   chrome knob with a rhinestone: BAR_KIT.slider, as MummyBar's menu draws it), no longer the browser's range line
	//   (check_code_drawn WARN range, preflight A21).
	//   Mouse, finger and pen are read off the meter (press anywhere, drag, release): the hidden input's thumb is too small
	//   to grab and iOS only drags a range by its thumb. The real <input type="range"> stays, invisible, for the keyboard.

	type Props = {
		value: number;
		children: Snippet;
	};

	let { value = $bindable(), children: label }: Props = $props();
	const { eventEmitter } = getContextEventEmitter<EmitterEventModal>();
	const ICONS = { on: 'volumeOn', off: 'volumeOff' } as const;
	/** the value's span inside the groove: its round chrome ends take ~4 % each side */
	const SPAN = { x0: 0.04, x1: 0.96 };

	let dragging: number | null = null;
	const valueAt = (e: PointerEvent) => {
		const r = (e.currentTarget as HTMLElement).getBoundingClientRect();
		const t = ((e.clientX - r.left) / r.width - SPAN.x0) / (SPAN.x1 - SPAN.x0);
		return Math.round(Math.max(0, Math.min(1, t)) * 100);
	};
	const onDown = (e: PointerEvent) => {
		if (e.button !== 0) return;
		dragging = e.pointerId;
		(e.currentTarget as HTMLElement).setPointerCapture(e.pointerId);
		value = valueAt(e);
		e.preventDefault();
	};
	const onMove = (e: PointerEvent) => {
		if (dragging === e.pointerId) value = valueAt(e);
	};
	const onUp = (e: PointerEvent) => {
		if (dragging !== e.pointerId) return;
		dragging = null;
		(e.currentTarget as HTMLElement).releasePointerCapture?.(e.pointerId);
	};
</script>

<div class="col">
	<span>{@render label()}</span>
	<div class="row">
		<!-- button -->
		<div class="button-wrap">
			<Button
				onclick={() => {
					eventEmitter.broadcast({ type: 'soundPressGeneral' });
					if (value === 0) {
						value = 50;
					} else {
						value = 0;
					}
				}}
			>
				<BaseIcon width="3rem" height="3rem" />
				<BaseButtonContent>
					<span>{value > 0 ? gameText('soundOn') : gameText('soundOff')}</span>
				</BaseButtonContent>
			</Button>
		</div>

		<!-- range: the painted groove; pointer input read off it, the real input kept (invisible) for the keyboard -->
		<div class="meter" onpointerdown={onDown} onpointermove={onMove} onpointerup={onUp} onpointercancel={onUp}>
			<span class="fill" style:width={`${(SPAN.x0 + ((SPAN.x1 - SPAN.x0) * value) / 100) * 100}%`}></span>
			<input
				bind:value
				type="range"
				min="0"
				max="100"
				class="fn-range"
				style:left={`${SPAN.x0 * 100}%`}
				style:width={`${(SPAN.x1 - SPAN.x0) * 100}%`}
			/>
			<span class="knob" style:left={`${(SPAN.x0 + ((SPAN.x1 - SPAN.x0) * value) / 100) * 100}%`}></span>
		</div>

		<!-- value -->
		<div class="value">
			<span>{value}</span>
		</div>
	</div>
</div>

<style lang="scss">
	.col {
		display: flex;
		flex-direction: column;
	}

	.row {
		display: flex;
		flex-direction: row;
		gap: 0.5rem;
	}

	.button-wrap {
		flex: 0 0 auto;
		display: flex;
		align-items: center;
	}

	/* the groove three-sliced like the bar menu's (BAR_KIT.slider: 823x40 art, 20 px round ends) at 20 px tall */
	.meter {
		flex: 1 1 auto;
		min-width: 0;
		align-self: center;
		position: relative;
		height: 20px;
		margin: 0 8px;
		border-style: solid;
		border-color: transparent;
		border-width: 0 10px;
		border-image: var(--fn-slider-track) 0 20 fill / 0 10px stretch;
		box-sizing: border-box;
		cursor: pointer;
		touch-action: none;
		-webkit-tap-highlight-color: transparent;
	}

	/* a finger-sized target: the pseudo-element's hits land on .meter */
	.meter::before {
		content: '';
		position: absolute;
		inset: -18px -10px;
	}

	.fill {
		position: absolute;
		left: -10px;
		top: 0;
		bottom: 0;
		min-width: 20px;
		border-style: solid;
		border-color: transparent;
		border-width: 0 10px;
		border-image: var(--fn-slider-fill) 0 20 fill / 0 10px stretch;
		box-sizing: border-box;
		pointer-events: none;
	}

	/* the browser's own slider, kept for the keyboard, drawn by nothing */
	.fn-range {
		position: absolute;
		top: 0;
		height: 100%;
		margin: 0;
		padding: 0;
		-webkit-appearance: none;
		appearance: none;
		background: transparent;
		opacity: 0;
		pointer-events: none;
		z-index: 2;
	}

	.fn-range::-webkit-slider-thumb {
		-webkit-appearance: none;
		appearance: none;
		width: 1px;
		height: 100%;
	}

	.fn-range::-moz-range-thumb {
		width: 1px;
		height: 100%;
		border: 0;
	}

	.knob {
		position: absolute;
		top: 50%;
		width: 34px;
		height: 34px;
		transform: translate(-50%, -50%);
		background: var(--fn-slider-knob) center / contain no-repeat;
		pointer-events: none;
		z-index: 1;
	}

	/* keyboard focus on the hidden input shows as a glow round the knob */
	.fn-range:focus-visible ~ .knob {
		filter: drop-shadow(0 0 3px #3fe6df);
	}

	.value {
		flex: 0 0 2.6rem;
		display: flex;
		justify-content: center;
		align-items: center;
	}
</style>
