<script lang="ts">
  import type { Texture } from "pixi.js";
  import { getContextApp, getContextParent } from "pixi-svelte";
  import { stateBetDerived } from "state-shared";
  import { getContext } from "../game/context";
  import { SpineCastFigure } from "../game/spineCastFigure";
  import type { CastSpineJson } from "../game/spineCastData";
  import { stateGame } from "../game/stateGame.svelte";
  import { featureTimeScale } from "../game/timeScale";

  /**
   * The v6 cast (2026-11-12, Stone: 「人物動作跟節奏那些全部學 turf」): Turf
   * War's v6 figure — own skeleton, harmonic weights over a few whole drawings,
   * physics on the towel / keys / whistle, one 2 s idle clock that a reaction
   * never restarts (game/castDirector.ts). Built by design/cast_v6/
   * (compose.py → build_v6.py → motions.py → assemble.py → finalize.mjs).
   *
   * One figure at a time, as in Turf: the prisoner in the base game, the
   * warden in free games. Both pictures look left, so standing right of the
   * board they face it as drawn (no mirror).
   */
  type Who = "prisoner" | "warden";
  type Props = {
    who: Who;
    x: number;
    topY: number;
    height: number;
    groundY: number;
    fitToGround?: boolean;
    alpha?: number;
    /** board ink's outer edge in standard-box x; the figure's ink across its
     *  whole motion envelope never crosses it */
    innerEdge?: number;
    /** draw inside the enclosing pixi container (the free-game card puts the
     *  warden IN FRONT of its scrim); placement is canvas px either way, so
     *  that container must be untransformed */
    inline?: boolean;
    /** play this reaction once on mount (the free-game card's entrance) */
    enter?: "trigger";
    /** portrait: put this fraction of the ink height on `y` (the housing's
     *  top edge) so the reels cut the figure at the waist */
    cut?: { y: number; fraction: number; minTop: number };
  };

  const props: Props = $props();
  const app = getContextApp();
  const parentContext = props.inline ? getContextParent() : null;
  const context = getContext();
  const std = $derived(context.stateLayoutDerived.mainLayoutStandard());

  const LAYERS: Record<Who, string[]> = {
    prisoner: ["body", "towel", "arms_upper", "fore_under", "fore_over", "head", "blink"],
    warden: ["bat_upper", "body", "free_arm", "cord", "head", "blink", "bat_fore"],
  };
  const RIG_URL: Record<Who, string> = {
    prisoner: new URL("../../assets/castLayers/v6/prisoner/cast.spine.json", import.meta.url).href,
    warden: new URL("../../assets/castLayers/v6/warden/cast.spine.json", import.meta.url).href,
  };
  const textureKey = (who: Who, layer: string) =>
    `htV6${who[0].toUpperCase()}${who.slice(1)}${layer
      .split("_")
      .map((w) => w[0].toUpperCase() + w.slice(1))
      .join("")}` as keyof typeof app.stateApp.loadedAssets;
  const textures = $derived.by(() => {
    const selected: Record<string, Texture> = {};
    for (const layer of LAYERS[props.who]) {
      const texture = app.stateApp.loadedAssets[textureKey(props.who, layer)] as Texture | undefined;
      if (!texture) return null;
      selected[layer] = texture;
    }
    return selected;
  });
  let figure = $state<SpineCastFigure | null>(null);

  // Daylight between the board's ink and the figure's widest reach, and
  // between that reach and the screen edge (standard-box units / canvas px).
  const BOARD_GAP = 14;
  const SCREEN_GAP = 12;
  let seenReactionSeq = stateGame.castReaction.seq;
  let seenWildSeq = stateGame.wardenReaction.seq;

  // Both rigs are fetched up front, so the swap at the start and end of the
  // feature does not leave a gap while one loads.
  const rigs = new Map<string, Promise<CastSpineJson>>();
  const loadRig = (url: string) => {
    let pending = rigs.get(url);
    if (!pending) {
      pending = fetch(url).then((response) => {
        if (!response.ok) throw new Error(`Unable to load Spine cast: ${response.status}`);
        return response.json() as Promise<CastSpineJson>;
      });
      rigs.set(url, pending);
    }
    return pending;
  };
  for (const who of ["prisoner", "warden"] as const) void loadRig(RIG_URL[who]);

  $effect(() => {
    const who = props.who;
    const mountTextures = textures;
    if (!mountTextures) return;
    let disposed = false;
    let mounted: SpineCastFigure | null = null;
    let update: (() => void) | null = null;

    void loadRig(RIG_URL[who]).then((rig) => {
      if (disposed) return;
      const pixi = app.stateApp.pixiApplication;
      if (!pixi) throw new Error("Pixi application is unavailable for the cast");
      mounted = new SpineCastFigure(rig, mountTextures, `ht-cast-${who}`);
      figure = mounted;
      update = () => mounted?.update(performance.now());
      if (parentContext) parentContext.parent.addChild(mounted.view);
      // behind the board's housing, over the backdrop (the slot the Spine
      // cast has always used), so the reels win any overlap
      else pixi.stage.addChildAt(mounted.view, Math.min(2, pixi.stage.children.length));
      pixi.ticker.add(update);
      mounted.update(performance.now());
      if (props.enter) mounted.react(props.enter, performance.now(), featureTimeScale());
    });

    return () => {
      disposed = true;
      const pixi = app.stateApp.pixiApplication;
      if (update && pixi) pixi.ticker.remove(update);
      mounted?.destroy();
      figure = null;
    };
  });

  $effect(() => {
    if (!figure || stateGame.castReaction.seq === seenReactionSeq) return;
    seenReactionSeq = stateGame.castReaction.seq;
    const kind = stateGame.castReaction.kind;
    if (kind === "idle") return;
    // `trigger` rides the feature-open sequence, which runs at the gentler
    // feature scale; win reactions follow the everyday win volley's scale.
    const speed = kind === "trigger" ? featureTimeScale() : stateBetDerived.timeScale();
    figure.react(kind, performance.now(), speed);
  });

  // a searchlight landing: whoever stands beside the board glances at it
  $effect(() => {
    if (!figure || stateGame.wardenReaction.seq === seenWildSeq) return;
    seenWildSeq = stateGame.wardenReaction.seq;
    figure.react("wild", performance.now(), stateBetDerived.timeScale());
  });

  $effect(() => {
    if (!figure) return;
    const [x0, y0, x1, y1] = figure.figureBox;
    const contentHeight = y1 - y0;
    const contentCenterX = (x0 + x1) * 0.5;
    const anchor = std.anchor;
    const toCanvasX = (x: number) => std.x + (x - std.width * anchor) * std.scale;
    const toCanvasY = (y: number) => std.y + (y - std.height * anchor) * std.scale;
    const [envLo, envHi] = figure.envelope;
    const rightLimit = context.stateLayoutDerived.canvasSizes().width - SCREEN_GAP * std.scale;
    const leftLimit = props.innerEdge === undefined ? -Infinity : toCanvasX(props.innerEdge + BOARD_GAP);
    const natural = (props.height / contentHeight) * std.scale * 0.82;
    const verticalLimit = props.fitToGround
      ? (Math.max(0, props.groundY - props.topY) * std.scale) / contentHeight
      : Infinity;
    const drawScale = Math.min(natural, verticalLimit, (rightLimit - leftLimit) / (envHi - envLo));

    figure.view.scale.set(drawScale, drawScale);
    const wanted = toCanvasX(props.x) - contentCenterX * drawScale;
    figure.view.x = Math.max(leftLimit - envLo * drawScale, Math.min(wanted, rightLimit - envHi * drawScale));
    figure.view.y = toCanvasY(props.fitToGround ? props.groundY : props.topY) - (props.fitToGround ? y1 : y0) * drawScale;
    if (props.cut) {
      const cutY = toCanvasY(props.cut.y) - (y0 + props.cut.fraction * contentHeight) * drawScale;
      if (cutY + y0 * drawScale >= toCanvasY(props.cut.minTop)) figure.view.y = cutY;
    }
    figure.view.alpha = props.alpha ?? 1;
  });
</script>
