<script lang="ts">
	import type { Snippet } from 'svelte';

	import { getContextEventEmitter } from 'utils-event-emitter';
	import { Button } from 'components-shared';

	import BaseIcon from 'components-ui-html/src/components/BaseIcon.svelte';
	import BaseButtonContent from 'components-ui-html/src/components/BaseButtonContent.svelte';
	import type { EmitterEventModal } from 'components-ui-html/src/types';

	import { gameText } from '../../game/i18nText';

	// Copy of components-ui-html's ModalSettingsSound with two changes:
	// - the toggle caption was the literal 'ON' / 'OFF' in every language (QA 11-11: German settings read ON); it now
	//   comes from game/i18nText (16 locales);
	// - the volume meter is the bar menu's painted slider (BAR_KIT.slider via game/htmlKit.ts), not the browser's range
	//   line and dot (preflight A21).
	//   Mouse, finger and pen are read off the meter (press anywhere, drag, release): a native thumb is too small to
	//   grab and iOS only drags a range by its thumb. The real <input type="range"> stays, invisible, for the keyboard.
	//   Knob, fill and pointer all measure the same box (the meter's own), so the knob lands under the pointer.

	type Props = {
		value: number;
		children: Snippet;
	};

	let { value = $bindable(), children }: Props = $props();
	const { eventEmitter } = getContextEventEmitter<EmitterEventModal>();

	/** where 0 and 100 sit, px in from each end of the meter: the centre of the groove's round end (half its 20 px
	 * height), so the knob rests on the cap at either extreme, as the bar menu's does */
	const INSET = 10;
	/** the knob's centre (and the fill's leading round end) for a value, as a CSS length inside the meter */
	const at = (v: number) => `calc(${INSET}px + (100% - ${2 * INSET}px) * ${v / 100})`;

	let dragging: number | null = null;
	const valueAt = (e: PointerEvent) => {
		const r = (e.currentTarget as HTMLElement).getBoundingClientRect();
		const t = (e.clientX - r.left - INSET) / Math.max(1, r.width - 2 * INSET);
		return Math.round(Math.max(0, Math.min(1, t)) * 100);
	};
	const onDown = (e: PointerEvent) => {
		if (e.button !== 0) return;
		dragging = e.pointerId;
		(e.currentTarget as HTMLElement).setPointerCapture?.(e.pointerId);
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
	<span>{@render children()}</span>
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
				<!-- the longest caption (PÄÄLLÄ, KAPALI) is 53 px wide -->
				<BaseIcon width="78px" height="3rem" />
				<BaseButtonContent>
					<span>{value > 0 ? gameText('soundOn') : gameText('soundOff')}</span>
				</BaseButtonContent>
			</Button>
		</div>

		<!-- range: the painted groove; pointer input read off it, the real input kept (invisible) for the keyboard -->
		<div
			class="meter"
			role="presentation"
			onpointerdown={onDown}
			onpointermove={onMove}
			onpointerup={onUp}
			onpointercancel={onUp}
		>
			<span class="track"></span>
			<span class="fill" style:width={`calc(${INSET}px + ${at(value)})`}></span>
			<input
				bind:value
				type="range"
				min="0"
				max="100"
				class="lake-range"
				style:left={`${INSET}px`}
				style:width={`calc(100% - ${2 * INSET}px)`}
			/>
			<span class="knob" style:left={at(value)}></span>
		</div>

		<!-- value -->
		<div class="value">
			<span>{value}</span>
		</div>
	</div>
</div>

<style lang="scss">
	@use './nine';

	.col {
		display: flex;
		flex-direction: column;
		gap: 0.25rem;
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

	/* the meter's box: the track, the fill, the hidden input and the knob are all placed inside it */
	.meter {
		flex: 1 1 auto;
		min-width: 0;
		align-self: center;
		position: relative;
		height: 20px;
		/* the 34 px knob stands 7 px past either end at 0 / 100 */
		margin: 0 10px;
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

	/* the groove three-sliced like the bar menu's (BAR_KIT.slider: 761x40 art, 20 px round ends) at 20 px tall */
	.track,
	.fill {
		position: absolute;
		left: 0;
		top: 0;
		bottom: 0;
		box-sizing: border-box;
		border-style: solid;
		border-color: transparent;
		border-width: 0 10px;
		pointer-events: none;
	}

	.track {
		right: 0;
		@include nine.groove(track);
	}

	/* the fill runs from the left end to INSET past the knob's centre, so its round end sits under the knob */
	.fill {
		min-width: 20px;
		@include nine.groove(fill);
	}

	/* the browser's own slider, kept for the keyboard, drawn by nothing */
	.lake-range {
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

	.lake-range::-webkit-slider-thumb {
		-webkit-appearance: none;
		appearance: none;
		width: 1px;
		height: 100%;
	}

	.lake-range::-moz-range-thumb {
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
		background: var(--lake-kit-slider-knob) center / contain no-repeat;
		pointer-events: none;
		z-index: 1;
	}

	/* keyboard focus on the hidden input: the knob grows a little in a two-tone glow (the field is light,
	   so one tone alone barely reads) */
	.lake-range:focus-visible ~ .knob {
		transform: translate(-50%, -50%) scale(1.12);
		filter: drop-shadow(0 0 1.5px var(--lake-ink)) drop-shadow(0 0 3px var(--lake-accent))
			drop-shadow(0 0 6px var(--lake-accent));
	}

	.value {
		flex: 0 0 2.6rem;
		display: flex;
		justify-content: center;
		align-items: center;
		font-family: var(--lake-number-font, var(--gb-display-font));
		font-weight: 700;
		font-size: 1.1rem;
	}

	/* a phone on its side: three rows in a low card (ModalSettings) */
	@media (max-height: 420px) {
		.col {
			gap: 0.1rem;
			line-height: 1.2;
		}
		.button-wrap :global(.rectangle) {
			height: 2.25rem !important;
		}
		.meter::before {
			inset-block: -8px;
		}
	}
	@media (max-height: 300px) {
		.knob {
			width: 26px;
			height: 26px;
		}
		.meter::before {
			inset-block: -3px;
		}
	}
</style>
