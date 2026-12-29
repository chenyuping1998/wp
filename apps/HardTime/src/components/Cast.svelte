<script lang="ts">
  import { MainContainer } from "components-layout";

  import { getContext } from "../game/context";
  import { castPlacement } from "../game/castPlacement";
  import { housingRect, portraitBand, portraitCast } from "../game/cornerLogo";
  import { cornerLogoFloor, portraitLogoFloor } from "../game/logoArt";
  import { inmatePickEnabled, openInmatePick } from "../game/inmatePick.svelte";
  import { stateGame, type CastWho } from "../game/stateGame.svelte";
  import { stateBetDerived, stateReplay } from "state-shared";
  import CastFigureV6 from "./CastFigureV6.svelte";

  /**
   * One figure at a time beside the board, like Turf War (Stone 2026-11-11:
   * 「人物也改回 MG FG 各一個」): the chosen inmate in the base game
   * (stateGame.inmate; the crossed-arms prisoner unless chosen otherwise), the
   * warden in free games. Both stand in the band right of the board, behind its housing
   * (the bruiser in front of it, under the symbols: his punch lands on the rail),
   * feet on one ground line above the bet strip; CastFigureV6 fits the whole
   * motion envelope between the board's ink and the screen edge.
   */
  const context = getContext();
  const cast = $derived(castPlacement(context));
  const who = $derived(stateGame.gameType === "freegame" ? "warden" : stateGame.inmate);

  // Tapping the inmate opens the pick screen, between base-game rounds only
  // (the bet bar's change button has the same rule).
  const ontap = $derived(
    inmatePickEnabled && who !== "warden" && !stateReplay.enabled && context.stateXstateDerived.isIdle() && !stateBetDerived.hasAutoBetCounter()
      ? () => {
          context.eventEmitter.broadcast({ type: "soundPressGeneral" });
          openInmatePick();
        }
      : undefined,
  );

  // ── portrait: upper body above the board (same as Turf, 2026-11-05) ──────
  // No side band, so the figure stands in the strip above the housing with its
  // body running down BEHIND it; the housing cuts it at the waist (prisoner's
  // shirt hem at 0.46 of the ink, the warden's belt at 0.40) rather than
  // wherever the width-limited scale leaves it.
  const portrait = $derived(
    cast.hasSideBand ? null : (() => {
      const band = portraitBand(context);
      if (!band) return null;
      const housing = housingRect(context);
      return {
        ...portraitCast(context, band),
        // his legs would show past the housing's side (the prisoner's shoe did
        // until 2026-12-22): nothing is drawn below the housing's top rail
        hideBelow: housing.top + (housing.bottom - housing.top) * 0.03,
        strikeBelow: portraitLogoFloor(band),
        // near-square popouts leave room beside the housing: he stays behind
        // it, or that line would cut him off in mid-air
        // (a sleeve may pass its side by 3%, his waist does not reach that far)
        outerEdge: housing.right + (housing.right - housing.left) * 0.03,
      };
    })(),
  );

  // How much of him stands above the housing in portrait, as a fraction of his
  // height: each one's garment hem.
  const PORTRAIT_CUT: Record<CastWho, number> = { warden: 0.4, prisoner: 0.46, digger: 0.46, bruiser: 0.46 };
</script>

{#if !stateGame.featureSplashShow && cast.hasSideBand}
  <MainContainer standard>
    {#key who}
      <CastFigureV6 {who} {ontap} x={cast.x} topY={cast.topY} height={cast.height} groundY={cast.groundY}
        innerEdge={cast.boardInkRight} strikeEdge={cast.strikeEdge} headroom={cornerLogoFloor(context)} fitToGround />
    {/key}
  </MainContainer>
{:else if !stateGame.featureSplashShow && portrait}
  <MainContainer standard>
    {#key who}
      <CastFigureV6 {who} {ontap} x={portrait.x} topY={portrait.topY} height={portrait.height} groundY={portrait.groundY}
        innerEdge={portrait.innerEdge} headroom={8}
        cut={{ y: portrait.groundY, fraction: PORTRAIT_CUT[who], minTop: portrait.topY - 30,
          hideBelow: portrait.hideBelow, strikeBelow: portrait.strikeBelow, outerEdge: portrait.outerEdge }} />
    {/key}
  </MainContainer>
{/if}
