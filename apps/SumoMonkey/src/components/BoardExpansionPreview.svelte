<script lang="ts">
 import { Container } from 'pixi-svelte';
 import { getContext } from '../game/context';
 import { SYMBOL_SIZE } from '../game/constants';
 import config from '../game/config';
 import { getSymbolX } from '../game/utils';
 import { getExpansionPreview } from '../game/expansionPreview';
 import type { RawSymbol } from '../game/types';
 import Symbol from './Symbol.svelte';
 import SymbolWrap from './SymbolWrap.svelte';
 const context = getContext();
 const removed = $derived(config.banditMeter.replacements.slice(0, context.stateGame.banditMeter.level));
 const offset = $derived(context.stateGameDerived.boardLayout().contentOffset);
 const previews = $derived(config.paddingReels[context.stateGame.gameType].map((padding, reelIndex) =>
  getExpansionPreview(offset, SYMBOL_SIZE, reelIndex, padding as RawSymbol[], removed)));
</script>

{#if offset > SYMBOL_SIZE}
 {#each previews as cells, reelIndex}
  <Container label={`expansion-preview-reel-${reelIndex}`}>
   {#each cells as cell}
    <SymbolWrap x={getSymbolX(reelIndex)} y={cell.y} animating={false}>
     <Symbol {reelIndex} rawSymbol={cell.rawSymbol} state="static" />
    </SymbolWrap>
   {/each}
  </Container>
 {/each}
{/if}
