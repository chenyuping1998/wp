<script>
  import { fade } from 'svelte/transition';
  let { art, progress, ready, phase, onenter, reduced } = $props();
</script>

<section class="dock-intro" class:departing={phase==='departing'} aria-label="Fjord Haul loading"
  style:--intro-shore={`url("${art}/harbor-shore.webp")`}
  style:--intro-boards={`url("${art}/harbor-boards.webp")`} out:fade|global={{duration:reduced?0:270}}>
  <div class="intro-layout">
    <div class="intro-copy">
      <h1>Fjord <span>Haul</span></h1>
      <div class="intro-action">
        {#if ready}
          <button type="button" class="intro-start" disabled={phase!=='ready'} onclick={onenter}>Start fishing <span aria-hidden="true">→</span></button>
        {:else}
          <label for="dock-progress">Loading game <span>{progress}%</span></label>
          <progress id="dock-progress" max="100" value={progress}>{progress}%</progress>
        {/if}
      </div>
    </div>
    <img class="intro-rod" src={`${art}/intro-rod.webp`} alt="" />
  </div>
</section>
