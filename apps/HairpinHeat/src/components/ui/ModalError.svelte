<script lang="ts">
	import { Popup } from 'components-shared';
	import { zIndex } from 'constants-shared/zIndex';
	import { stateModal, stateUrlDerived } from 'state-shared';
	import { i18nDerived } from 'components-ui-html/src/i18n/i18nDerived';

	import assets from '../../game/assets';
	import { gameText } from '../../game/i18nText';

	/**
	 * The game's own error notice, replacing the shared ModalError (which prints
	 * "Sorry, something went wrong." over the raw error, e.g. "TypeError: Failed
	 * to fetch" when the RGS cannot be reached; self-check 2026-11-14 [274]).
	 *
	 *   no RGS answer (a thrown fetch / network error, anything without an RGS
	 *   error code)  -> "The game could not reach its server. Please check your
	 *                   connection and reload the game."  + RELOAD
	 *   ERR_IPB / "insufficient …" -> the shared insufficient-balance notice (16 languages, social wording at
	 *                   ?social=true) + OK: the round never started, nothing to reload
	 *   an unplayable replay link (ReplayModeGuard) -> "This round cannot be replayed. Please check the replay link." + OK
 *   any other RGS error -> "The game server reported an error. Please reload the game." + RELOAD
	 *
	 * 12-09 (ported from Starboard Sweetheart's package QA via Tunnel Teller 12-08): the player reads plain words
	 * only. The RGS code and message used to follow in small type ("ERR_IPB · Insufficient balance"); the raw error
	 * is already logged by the request handler. The box now wears the painted parchment card and red pill of the
	 * other notices (ModalMessage) instead of the old dark gradient panel (house-rules D8: no code-drawn panels).
	 *
	 * It stands above the opening card (which sits at zIndex.modal + 20), so a failed authenticate is said at once
	 * instead of after the player has tapped the card away.
	 */
	const rtl = stateUrlDerived.lang() === 'ar' ? 'rtl' : undefined;

	/** every string the error carries, however it is nested ({ error, message }, { error: { code, message } }, Error, string) */
	const strings = (e: unknown, depth = 0): string[] => {
		if (e == null || depth > 4) return [];
		if (typeof e === 'string') return [e];
		if (typeof e !== 'object') return [String(e)];
		if (e instanceof Error) return [e.name, e.message];
		return Object.values(e as Record<string, unknown>).flatMap((v) => strings(v, depth + 1));
	};
	type RgsError = { error?: unknown };
	const error = $derived(stateModal.modal?.name === 'error' ? (stateModal.modal.error as unknown) : undefined);
	/** an RGS answer: an object (not a thrown Error) carrying an error code */
	const rgs = $derived.by(() => {
		const e = error as RgsError | undefined;
		return !!e && typeof e === 'object' && !(e instanceof Error) && typeof e.error === 'string' && !!e.error;
	});
	const lowBalance = $derived(strings(error).some((s) => /ERR_IPB|insufficient/i.test(s)));
	/** a replay link the game cannot play (ReplayModeGuard: unknown mode): say so, OK leaves the game on BASE */
	const badReplay = $derived(strings(error).some((s) => /cannot be replayed|unknown replay mode/i.test(s)));
	const src = (key: string) => (assets as unknown as Record<string, { src?: string }>)[key]?.src ?? '';
	const close = () => (stateModal.modal = null);
	const reload = () => window.location.reload();
</script>

{#if stateModal.modal?.name === 'error'}
	<Popup zIndex={zIndex.modal + 40} persistent onclose={close}>
		<div
			class="hh-error"
			role="alertdialog"
			aria-labelledby="hh-error-title"
			dir={rtl}
			style:--frame={`url("${src('bbPanel')}")`}
		>
			{#if badReplay}
				<h2 id="hh-error-title">{i18nDerived.notification()}</h2>
				<p class="lead">{gameText('errorReplay')}</p>
				<button type="button" class="pill" onclick={close}>{gameText('msgOk')}</button>
			{:else if lowBalance}
				<h2 id="hh-error-title">{i18nDerived.notification()}</h2>
				<p class="lead">{i18nDerived.insufficientFunds()}</p>
				<button type="button" class="pill" onclick={close}>{gameText('msgOk')}</button>
			{:else}
				<h2 id="hh-error-title">{rgs ? i18nDerived.notification() : gameText('errorTitle')}</h2>
				<p class="lead">{gameText(rgs ? 'errorServer' : 'errorConnection')}</p>
				<button type="button" class="pill" onclick={reload}>{gameText('errorReload')}</button>
			{/if}
		</div>
	</Popup>
{/if}

<style lang="scss">
	/* the same parchment card as ModalMessage (bbPanel = hud_1206 popup frame, nine-sliced with its own fill) */
	.hh-error {
		/* above Popup's click-to-close layer (z 2 in the same stacking context) */
		position: relative;
		z-index: 100;
		box-sizing: border-box;
		width: min(92vw, 30rem);
		max-height: 92vh;
		overflow-y: auto;
		display: flex;
		flex-direction: column;
		align-items: center;
		gap: 0.8rem;
		padding: 1.1rem 1.4rem 1.2rem;
		border-style: solid;
		border-width: 22px;
		/* 70: past the 12-06 panel corners (62–69 px; the checker squares must not stretch along the edges) */
		border-image: var(--frame) 70 fill stretch;
		color: var(--capo-ink);
		text-align: center;
		font-family: var(--gb-body-font);
		filter: drop-shadow(0 8px 20px rgba(0, 0, 0, 0.5));
	}

	h2 {
		margin: 0;
		font-family: var(--hm-title-font, var(--gb-display-font));
		font-size: 1.35rem;
		letter-spacing: 0.06em;
		color: var(--capo-wine-deep);
	}

	.lead {
		margin: 0;
		font-size: 1.02rem;
		line-height: 1.45;
		font-weight: 700;
		white-space: normal;
		overflow-wrap: anywhere;
	}

	/* the painted red pill (hud_1206/cta_btn.png, lit on hover), like every other action button */
	.pill {
		min-width: 8rem;
		padding: 0.1rem 1.2rem 0;
		border: solid transparent;
		border-width: var(--hh-btn-w);
		border-image: var(--hh-btn) var(--hh-btn-cut) fill / var(--hh-btn-w) stretch;
		border-radius: 0;
		background: none;
		color: #f4ead2;
		font-family: var(--hm-title-font, var(--gb-display-font));
		font-size: 1.05rem;
		font-weight: 700;
		letter-spacing: 0.08em;
		cursor: pointer;

		&:hover,
		&:focus-visible {
			border-image-source: var(--hh-btn-lit);
			outline: none;
		}
	}

	@media (max-width: 500px) {
		.pill {
			border-width: var(--hh-btn-w-s);
			border-image-width: var(--hh-btn-w-s);
		}
		.hh-error {
			border-width: 16px;
			padding: 0.8rem 0.9rem 0.9rem;
		}
		h2 {
			font-size: 1.15rem;
		}
		.lead {
			font-size: 0.95rem;
		}
	}

	@media (max-height: 17rem) {
		.hh-error {
			gap: 0.45rem;
			padding: 0.6rem 0.9rem 0.7rem;
		}
		h2 {
			font-size: 1rem;
		}
		.lead {
			font-size: 0.8rem;
		}
	}
</style>
