<script lang="ts">
  import { type Snippet } from 'svelte';
  import { Authenticate } from 'components-shared';
  import { stateUrlDerived } from 'state-shared';
  import Game from '../components/Game.svelte';

  let { children }: { children: Snippet } = $props();
  const hosted = $derived(Boolean(stateUrlDerived.rgsUrl()));
</script>

{#if hosted}
  <Authenticate>
    <Game hosted />
  </Authenticate>
{:else}
  <Game />
{/if}

{@render children()}
