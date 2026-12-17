<script lang="ts">
  import { stateModal, stateReplay, stateSound } from 'state-shared';
  import { eventEmitter } from '../game/eventEmitter';
  import type { mountRoundScreen } from '../game/laser-shrimp.js';

  let { actor }: { actor: ReturnType<typeof mountRoundScreen> } = $props();

  eventEmitter.subscribeOnMount({
    bet: () => actor.play(),
    autoBet: () => actor.auto(),
    stopButtonClick: () => actor.stop(),
    soundPressGeneral: () => actor.press(),
    soundPressBet: () => actor.press(),
  });

  $effect(() => actor.volume(stateSound.volumeValueSoundEffect, stateSound.volumeValueMusic));
  $effect(() => {
    if (!stateReplay.startRequested) return;
    stateReplay.startRequested = false;
    actor.play();
  });
  $effect(() => {
    const active = stateModal.modal;
    if (!active) return;
    if (active.name === 'buyBonus') actor.openModes();
    if (active.name === 'gameRules' || active.name === 'payTable') actor.openGuide();
  });
</script>
