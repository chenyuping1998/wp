<script lang="ts">
	import { zIndex } from 'constants-shared/zIndex';
	import { stateBet, stateBetDerived, stateModal, stateUi, INFINITY_MARK } from 'state-shared';
	import { getContextEventEmitter } from 'utils-event-emitter';
	import { numberToCurrencyString } from 'utils-shared/amount';
	import { stateBonus, stateBonusDerived } from 'components-ui-html/src/stateBonus.svelte';
	import { i18nDerived } from 'components-ui-html/src/i18n/i18nDerived';
	import type { EmitterEventModal } from 'components-ui-html/src/types';

	import { page } from '../../game/pageDot.svelte';
	import { rulesLang } from '../../game/rulesCommon';
	import type { EmitterEventSound } from '../Sound.svelte';
	import Panel from './Panel.svelte';
	import DisplayWord from './DisplayWord.svelte';
	import FeatureScene, { type Scene } from './FeatureScene.svelte';

	/** The buy menu's "are you sure": the shared one's logic (components-ui-html) in the game's own panel, with the scene of
	 *  what is bought and what it takes. */
	const { eventEmitter } = getContextEventEmitter<EmitterEventModal>();
	const { eventEmitter: voice } = getContextEventEmitter<EmitterEventSound>();
	const SCENE: Record<string, Scene> = { BUY_CAR: 'dash', BUY_VS: 'duel', BONUS: 'gate', SUPER_BONUS: 'lair' };
	const mode = $derived(stateBonusDerived.selectedBetModeData());

	const confirm = () => {
		eventEmitter.broadcast({ type: 'soundPressGeneral' });
		const previousMode = stateBet.activeBetModeKey;
		stateBet.activeBetModeKey = stateBonus.selectedBetModeKey;
		if (!stateBetDerived.isBetCostAvailable()) {
			stateBet.activeBetModeKey = previousMode;
			stateModal.modal = { name: 'message', message: 'insufficientFunds' };
			return;
		}
		if (mode.type === 'buy') {
			voice.broadcast({ type: 'soundVoice', cue: 'door', delay: 120 });
			eventEmitter.broadcast({ type: 'bet' });
		}
		if (mode.type === 'activate') {
			stateUi.autoSpinsLossLimitText = INFINITY_MARK;
			stateUi.autoSpinsSingleWinLimitText = INFINITY_MARK;
		}
		stateModal.modal = null;
	};
</script>

{#if stateModal.modal?.name === 'buyBonusConfirm'}
	<Panel title={mode.text.title} wide={page.shape === 'port' ? 212 : 236} over={zIndex.dialog - zIndex.modal} dir={rulesLang() === 'ar' ? 'rtl' : undefined} onclose={() => (stateModal.modal = { name: 'buyBonus' })}>
		<div class="ask">
			<div class="row">
				<FeatureScene scene={SCENE[stateBonus.selectedBetModeKey] ?? 'chest'} dot={page.dot} />
				<DisplayWord text={numberToCurrencyString(stateBet.betAmount * mode.costMultiplier)} dot={page.dot} maxWidth={page.dot * 88} />
			</div>
			<p>{mode.text.dialog}</p>
			<button type="button" data-test="confirm-button" onclick={confirm}>{i18nDerived.confirm()}</button>
		</div>
	</Panel>
{/if}

<style lang="scss">
	@function dots($n) {
		@return calc(var(--d) * #{$n});
	}
	.ask { display: flex; flex-direction: column; align-items: center; gap: dots(7); padding: dots(4) dots(6) dots(8); text-align: center; }
	.row { display: flex; align-items: center; justify-content: center; gap: dots(9); }
	p { margin: 0; }
	button {
		min-width: dots(120);
		box-sizing: border-box;
		min-height: dots(28);
		padding: 0 dots(8);
		border: solid transparent;
		border-width: dots(9) dots(10);
		border-image: var(--pl-gold);
		background: none;
		image-rendering: pixelated;
		font: 700 dots(6.667) / 1.2 var(--hm-title-font);
		color: var(--capo-ink-deep);
		cursor: pointer;
		&:hover { border-image: var(--pl-gold-lit); }
		&:active { border-image: var(--pl-gold-down); }
		&:focus-visible { outline: var(--d) solid var(--capo-bone); }
	}
</style>
