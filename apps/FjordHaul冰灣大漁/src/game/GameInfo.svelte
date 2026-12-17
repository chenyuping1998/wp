<script>
  import { FEATURES, MODES, PAYS, POINTS } from './round.js';
  let { rtp, maxWin, names, onpress } = $props();
  let dialog=$state();
  let showPaytable=$state(false);
  export function open() {
    showPaytable=false;
    dialog.showModal();
  }
</script>

<dialog class="mode-dialog info-dialog" bind:this={dialog} aria-labelledby="info-title">
  <header>
    <h2 id="info-title">{showPaytable ? 'Paytable' : 'Game Info'}</h2>
    <button type="button" aria-label="Close Game Info" onclick={()=>{onpress();dialog.close();}}>×</button>
  </header>
  {#if showPaytable}
    <button class="info-link" onclick={()=>{onpress();showPaytable=false;}}>← Game Info</button>
    <p>Match from the left. Values are in base-bet multiples.</p>
    <table class="info-table">
      <thead><tr><th scope="col">Symbol</th>{#each [3,4,5] as count}<th scope="col">{count}</th>{/each}</tr></thead>
      <tbody>
        {#each Object.entries(PAYS) as [symbol,pays]}
          <tr><th scope="row">{names[symbol]??symbol}</th>{#each pays as payout}<td>{payout/POINTS}×</td>{/each}</tr>
        {/each}
      </tbody>
    </table>
  {:else}
    <dl class="info-metrics">
      <div><dt>Weighted RTP</dt><dd>{rtp}%</dd></div>
      <div><dt>Max win</dt><dd>{maxWin}×</dd></div>
    </dl>
    <p class="info-note">Max win is based on the base bet. Demo rounds use sample draws.</p>
    <section class="info-block" aria-labelledby="info-rules">
      <h3 id="info-rules">How to win</h3>
      <ul>
        <li>Match 3 or more from the left. Arctic char lines pay their fish values.</li>
        <li>Nets collect Arctic char and fish in open ice slots. Augers break ice before collecting.</li>
      </ul>
    </section>
    <section class="info-block" aria-labelledby="info-spins">
      <h3 id="info-spins">Free spins</h3>
      <table class="info-table">
        <thead><tr><th scope="col">Beacons</th><th scope="col">Feature</th><th scope="col">Spins</th></tr></thead>
        <tbody>
          {#each Object.entries(FEATURES) as [tier,feature]}
            <tr><td>{tier}</td><th scope="row">{feature.name}</th><td>{feature.count}</td></tr>
          {/each}
        </tbody>
      </table>
      <p>Harbor and Breakwater add 3 spins once when 4 collectors fill the Ice Meter. Breakwater and Deep Drift keep opened ice between spins.</p>
    </section>
    <section class="info-block" aria-labelledby="info-modes">
      <h3 id="info-modes">Mode options</h3>
      <p>Beacon Boost (5×) and Surge (10×) increase your chance of landing beacons.</p>
      <ul>
        {#each MODES.filter(mode=>mode.activeRule) as mode}
          <li><strong>{mode.label} ({mode.cost}×)</strong> · {mode.activeRule}</li>
        {/each}
      </ul>
      <p>Spin modes stay enabled until changed.</p>
      <ul>
        {#each MODES.filter(mode=>mode.entry).sort((a,b)=>a.cost-b.cost) as mode}
          <li><strong>{mode.label} ({mode.cost}×)</strong> · {mode.spins} starting spins and ×{mode.catchMultiplier} catches.
            {#if mode.openingIce} Two slots open before the first free spin, which guarantees one char and one collector. Ice resets before the next spin.
            {:else if mode.entry===5} Every free spin guarantees a char and a collector.{/if}
          </li>
        {/each}
      </ul>
    </section>
    <button class="info-link" onclick={()=>{onpress();showPaytable=true;}}>View paytable <span aria-hidden="true">→</span></button>
  {/if}
</dialog>
