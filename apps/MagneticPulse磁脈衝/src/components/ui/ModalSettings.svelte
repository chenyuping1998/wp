<script lang="ts">
 import { Popup } from 'components-shared';
 import { zIndex } from 'constants-shared/zIndex';
 import { stateModal, stateSound } from 'state-shared';
 import { i18nDerived } from 'components-ui-html/src/i18n/i18nDerived';
 import { getContext } from '../../game/context';
 import './pulse-panel.css';

 const { eventEmitter } = getContext();
 const channels = $derived([
  { key: 'volumeValueMaster', label: i18nDerived.masterVolume() },
  { key: 'volumeValueMusic', label: i18nDerived.musicVolume() },
  { key: 'volumeValueSoundEffect', label: i18nDerived.soundEffectVolume() },
 ] as const);
 const close = () => stateModal.modal = null;
 const closeOnEscape = (event: KeyboardEvent) => {
  if (event.key !== 'Escape') return;
  event.stopPropagation();
  close();
 };
 const toggle = (key: (typeof channels)[number]['key']) => {
  eventEmitter.broadcast({ type: 'soundPressGeneral' });
  stateSound[key] = stateSound[key] > 0 ? 0 : 50;
 };
</script>

{#if stateModal.modal?.name === 'settings'}
 <Popup zIndex={zIndex.modal} onclose={close}>
  <section class="pulse-panel settings-panel" role="dialog" aria-modal="true" aria-label={i18nDerived.settings()}>
   <header class="panel-header">
    <h1>{i18nDerived.settings()}</h1>
    <button class="panel-close" aria-label={i18nDerived.settings()+' ×'} onclick={close}>×</button>
   </header>
   <div class="volume-channels">
    {#each channels as {key,label} (key)}
     <div class="volume-channel">
      <label for={'pulse-'+key}>{label}</label>
      <output for={'pulse-'+key}>{stateSound[key]}%</output>
      <button class="volume-toggle" aria-label={label} aria-pressed={stateSound[key]>0} onclick={()=>toggle(key)}>
       {stateSound[key]>0?'ON':'OFF'}
      </button>
      <input id={'pulse-'+key} bind:value={stateSound[key]} type="range" min="0" max="100"
       style:--level={stateSound[key]+'%'} onkeydown={closeOnEscape} />
     </div>
    {/each}
   </div>
  </section>
 </Popup>
{/if}

<style>
 .settings-panel{display:none;flex-direction:column;width:min(450px,calc(100vw - 24px));max-height:92dvh;overflow:auto;padding:14px 16px 16px}
 :global(.top-layer)>.settings-panel{display:flex}
 :global(.pop-up-wrap:has(.settings-panel) .close-button-wrap){display:none}
 .volume-channels{display:grid;gap:8px;margin-top:12px}
 .volume-channel{display:grid;grid-template-columns:52px 1fr auto;align-items:center;gap:5px 10px;padding:10px 12px;border:1px solid #395760;border-radius:6px;background:linear-gradient(150deg,#213943,#111f27 72%);box-shadow:inset 0 1px #a9f2ff18}
 label{grid-column:1/-2;color:var(--pulse-cyan);font-size:13px;font-weight:800;letter-spacing:.045em}
 output{color:var(--pulse-gold);font-size:13px;font-weight:900;font-variant-numeric:tabular-nums;text-align:right}
 .volume-toggle{min-height:36px;border:1px solid var(--pulse-rail);border-radius:4px;background:#0c1a22;color:var(--pulse-muted);font:900 12px Nunito,Arial,sans-serif;cursor:pointer}
 .volume-toggle[aria-pressed='true']{background:#2d4952;border-color:#6cb6c4;color:#dcf8ff}
 input{grid-column:2/-1;appearance:none;width:100%;height:36px;margin:0;background:none;cursor:pointer}
 input:focus-visible{outline:2px solid var(--pulse-cyan);outline-offset:1px;border-radius:4px}
 input::-webkit-slider-runnable-track{height:7px;border-radius:5px;background:linear-gradient(90deg,#46bdd3,var(--pulse-cyan) var(--level),#0a1720 var(--level));box-shadow:0 0 0 1px #395760}
 input::-webkit-slider-thumb{appearance:none;width:17px;height:17px;margin-top:-5px;border:2px solid #10242b;border-radius:4px;background:var(--pulse-gold);box-shadow:0 0 0 1px #dbbf6c}
 input::-moz-range-track{height:7px;border-radius:5px;background:#0a1720;box-shadow:0 0 0 1px #395760}
 input::-moz-range-progress{height:7px;border-radius:5px;background:#67d4e7}
 input::-moz-range-thumb{width:14px;height:14px;border:2px solid #10242b;border-radius:4px;background:var(--pulse-gold)}
</style>
