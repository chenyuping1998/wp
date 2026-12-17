<script lang="ts">
  import type { Snippet } from 'svelte';
  import Game from '../components/Game.svelte';
  import { setContext } from '../game/context';
  import { stateI18nDerived } from 'state-shared';
  import messages from '../i18n/messagesMap';

  const { children }: { children: Snippet } = $props();
  setContext();
  stateI18nDerived.init('en', messages.en);
</script>

<Game />
{@render children()}
