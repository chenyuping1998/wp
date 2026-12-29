<script lang="ts" module>
	import { stateBet, stateBetDerived, stateConfig, stateModal, stateUi } from 'state-shared';
</script>

<script lang="ts">
	import OnHotkey from './OnHotkey.svelte';

	// the turbo the player had chosen before the hold: letting go gives it back
	let before: { turbo: boolean; level: 1 | 2 } | null = null;

	const spaceHoldOn = () => {
		before ??= { turbo: stateBetDerived.isTurboLocked(), level: stateBet.turboLevel };
		stateBet.autoSpinsCounter = 0;
		stateBet.isSpaceHold = true;
		// where the region switches turbo off, holding plays on at the normal pace
		if (!stateConfig.jurisdiction?.disabledTurbo) stateBetDerived.updateIsTurbo(true, { persistent: true });
	};

	const spaceHoldOff = () => {
		if (!before) return;
		stateBet.isSpaceHold = false;
		stateBetDerived.updateIsTurbo(before.turbo, { persistent: true });
		if (before.turbo) stateBet.turboLevel = before.level;
		before = null;
	};

	// The other way to play with the space key, and it needs the same guard as the
	// bet button: holding space over the feature-buy menu or the info panel used to
	// start continuous play behind the open dialog.
	//
	// disabled also RELEASES the hold when it becomes true (OnHotkey's effect), so
	// opening a modal mid-hold stops the run rather than leaving isSpaceHold stuck
	// on with no key to lift.
	// The same goes for a game bar's own panels (menu, autoplay), which are not
	// modals: Engine [228], Wild Alchemy self-check 2026-11-12.
	const modalOpen = $derived(stateModal.modal !== null || stateUi.menuOpen || stateUi.barPanelOpen);
</script>

<OnHotkey hotkey="Space" disabled={modalOpen || !!stateConfig.jurisdiction?.disabledSpacebar} onhold={spaceHoldOn} onholdend={spaceHoldOff} />
