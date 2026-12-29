<script lang="ts">
	import type { Snippet } from 'svelte';

	import { getContextEventEmitter } from 'utils-event-emitter';
	import { Button } from 'components-shared';

	import BaseIcon from 'components-ui-html/src/components/BaseIcon.svelte';
	import BaseButtonContent from 'components-ui-html/src/components/BaseButtonContent.svelte';
	import type { EmitterEventModal } from 'components-ui-html/src/types';

	import { gameText } from '../../game/i18nText';
	import { HOLDER_ART, METER_SOCKETS, PIP_ART, SOCKET_INDICES, socketFill } from '../../game/meterArt';

	// Copy of components-ui-html's ModalSettingsSound with one change: the toggle
	// caption was the literal 'ON' / 'OFF' in every language (QA 11-11: German
	// settings read ON). It now comes from game/i18nText (16 locales).
	// 12-11: the volume slider is the EXTRA LAP meter's painted holder (hud/meter_holder.png), a lit pip per 10 % and the
	// round button's disc as the knob, the same as the bar menu's sliders (MummyBar) — no longer the browser's bare
	// range line (preflight A21 / house-rules D8). Mouse, finger and pen are read here off the meter (pointer events:
	// press anywhere on it, drag, release) — the hidden input's own thumb is too small to grab, and iOS only drags a
	// range by its thumb. The real <input type="range"> stays, invisible and out of the pointer's way, for the keyboard.

	type Props = {
		value: number;
		children: Snippet;
	};

	let { value = $bindable(), children }: Props = $props();
	const { eventEmitter } = getContextEventEmitter<EmitterEventModal>();
	const ICONS = { on: 'volumeOn', off: 'volumeOff' } as const;
	/** % of the holder's width / height: socket centres, the value's span (socket 0's left edge .. socket 9's right) */
	const pct = (v: number, of: number) => `${(v / of) * 100}%`;
	const SOCK = SOCKET_INDICES.map((i) => pct(METER_SOCKETS[i][0] + METER_SOCKETS[i][2] / 2, HOLDER_ART.w));
	const SPAN = { x0: METER_SOCKETS[0][0] / HOLDER_ART.w, x1: (METER_SOCKETS[9][0] + METER_SOCKETS[9][2]) / HOLDER_ART.w };
	const PIP_Y = pct(METER_SOCKETS[0][1] + METER_SOCKETS[0][3] / 2, HOLDER_ART.h);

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
				<BaseIcon width="3rem" height="3rem" />
				<BaseButtonContent>
					<span>{value > 0 ? gameText('soundOn') : gameText('soundOff')}</span>
				</BaseButtonContent>
			</Button>
		</div>

		<!-- range: the painted meter; pointer input read off it, the real input kept (invisible) for the keyboard -->
		<div
			class="meter"
			onpointerdown={onDown}
			onpointermove={onMove}
			onpointerup={onUp}
			onpointercancel={onUp}
			style:--pip-w={pct(PIP_ART.w, HOLDER_ART.w)} style:--pip-h={pct(PIP_ART.h, HOLDER_ART.h)} style:--pip-y={PIP_Y}>
			{#each SOCKET_INDICES as i (i)}
				<span class="pip" style:left={SOCK[i]}><span class="lit" style:opacity={socketFill(i, value)}></span></span>
			{/each}
			<input
				bind:value
				type="range"
				min="0"
				max="100"
				class="range"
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

	/* 12-07: the toggle keeps its own width, the slider takes the rest (15% of a phone row cut ON to "DN") */
	.button-wrap {
		flex: 0 0 auto;
		display: flex;
		align-items: center;
	}

	.meter {
		flex: 1 1 auto;
		min-width: 0;
		align-self: center;
		position: relative;
		aspect-ratio: 1561 / 198;
		background: var(--hh-meter) center / 100% 100% no-repeat;
		cursor: pointer;
		touch-action: none;
		-webkit-tap-highlight-color: transparent;
	}

	/* a finger-sized target: the meter is ~24 px tall on a phone; the pseudo-element's hits land on .meter */
	.meter::before {
		content: '';
		position: absolute;
		inset: -12px -6px;
	}

	.pip {
		position: absolute;
		top: var(--pip-y);
		width: var(--pip-w);
		height: var(--pip-h);
		transform: translate(-50%, -50%);
		background: var(--hh-pip-unlit) center / 100% 100% no-repeat;
		pointer-events: none;
	}

	.lit {
		position: absolute;
		inset: 0;
		background: var(--hh-pip-lit) center / 100% 100% no-repeat;
	}

	/* the browser's own slider, kept for dragging / clicking / the keyboard, drawn by nothing */
	.range {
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

	.range::-webkit-slider-thumb {
		-webkit-appearance: none;
		appearance: none;
		width: 1px;
		height: 100%;
	}

	.range::-moz-range-thumb {
		width: 1px;
		height: 100%;
		border: 0;
	}

	.knob {
		position: absolute;
		top: 50%;
		height: 130%;
		aspect-ratio: 709 / 727;
		transform: translate(-50%, -50%);
		background: var(--hh-disc) center / 100% 100% no-repeat;
		pointer-events: none;
		z-index: 1;
	}

	/* keyboard focus on the hidden input shows on the knob */
	.range:focus-visible ~ .knob {
		background-image: var(--hh-disc-lit);
	}

	.value {
		flex: 0 0 2.6rem;
		display: flex;
		justify-content: center;
		align-items: center;
	}
</style>
