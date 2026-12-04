<script lang="ts">
  import { MainContainer } from "components-layout";

  import { getContext } from "../game/context";
  import { castPlacement } from "../game/castPlacement";
  import { portraitBand, portraitCast } from "../game/cornerLogo";
  import { stateGame } from "../game/stateGame.svelte";
  import CastFigureV6 from "./CastFigureV6.svelte";

  /**
   * One figure at a time beside the board, like Turf War (Stone 2026-11-11:
   * 「人物也改回 MG FG 各一個」): the prisoner in the base game, the warden in
   * free games. Both stand in the band right of the board, behind its housing,
   * feet on one ground line above the bet strip; CastFigureV6 fits the whole
   * motion envelope between the board's ink and the screen edge.
   */
  const context = getContext();
  const cast = $derived(castPlacement(context));
  const who = $derived(stateGame.gameType === "freegame" ? "warden" : "prisoner");

  // ── portrait: upper body above the board (same as Turf, 2026-11-05) ──────
  // No side band, so the figure stands in the strip above the housing with its
  // body running down BEHIND it; the housing cuts it at the waist (prisoner's
  // shirt hem at 0.46 of the ink, the warden's belt at 0.40) rather than
  // wherever the width-limited scale leaves it.
  const portrait = $derived(
    cast.hasSideBand ? null : (() => {
      const band = portraitBand(context);
      return band ? portraitCast(context, band) : null;
    })(),
  );
</script>

{#if !stateGame.featureSplashShow && cast.hasSideBand}
  <MainContainer standard>
    {#key who}
      <CastFigureV6 {who} x={cast.x} topY={cast.topY} height={cast.height} groundY={cast.groundY}
        innerEdge={cast.boardInkRight} fitToGround />
    {/key}
  </MainContainer>
{:else if !stateGame.featureSplashShow && portrait}
  <MainContainer standard>
    {#key who}
      <CastFigureV6 {who} x={portrait.x} topY={portrait.topY} height={portrait.height} groundY={portrait.groundY}
        innerEdge={portrait.innerEdge}
        cut={{ y: portrait.groundY, fraction: who === "warden" ? 0.4 : 0.46, minTop: portrait.topY - 30 }} />
    {/key}
  </MainContainer>
{/if}
