<script lang="ts" module>
  /** the last pick-screen choice whose entrance has been played */
  let arrived = 0;
</script>

<script lang="ts">
  import { Rectangle, type Texture } from "pixi.js";
  import { getContextApp, getContextParent } from "pixi-svelte";
  import { stateBetDerived } from "state-shared";
  import { fetchJson, loadCastSheet } from "../game/castSheet";
  import { setLineThrower } from "../game/castThrow";
  import { PICK_FADE_MS, stateInmatePick } from "../game/inmatePick.svelte";
  import { getContext } from "../game/context";
  import { SpineCastFigure } from "../game/spineCastFigure";
  import type { CastSpineJson } from "../game/spineCastData";
  import { stateGame, type CastWho } from "../game/stateGame.svelte";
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
   *
   * v7 (2026-12-22): two more inmates for the base game, `digger` and
   * `bruiser`, built by design/cast_v7/. Theirs are cut-out rigs with several
   * drawings per slot on one sheet of their own; rig and sheet are fetched the
   * first time he is shown, so a player who never picks him never loads him.
   */
  type Who = CastWho;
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
    /** beside the board: a figure whose rig has a strike may reach over the
     *  housing's rail with it, up to here (standard-box x). He is then drawn in
     *  front of the housing and under the symbols; the rest of him keeps to
     *  `innerEdge` like everyone else */
    strikeEdge?: number;
    /** draw inside the enclosing pixi container (the free-game card puts the
     *  warden IN FRONT of its scrim); placement is canvas px either way, so
     *  that container must be untransformed */
    inline?: boolean;
    /** play this reaction once on mount (the free-game card's entrance) */
    enter?: "trigger";
    /** portrait: put this fraction of the ink height on `y` (the housing's
     *  top edge) so the reels cut the figure at the waist. Canvas px: nothing
     *  is drawn below `hideBelow`; a strike may cross `innerEdge` while it
     *  stays under `strikeBelow` (the logo beside him); he ends at `outerEdge` */
    cut?: { y: number; fraction: number; minTop: number; hideBelow: number; strikeBelow: number; outerEdge: number };
    /** canvas px: what a reaction raises (v7 rigs measure it) stays below this */
    headroom?: number;
    /** a tap on the figure (base game: opens the pick screen) */
    ontap?: () => void;
  };

  const props: Props = $props();
  const app = getContextApp();
  const parentContext = props.inline ? getContextParent() : null;
  const context = getContext();
  const std = $derived(context.stateLayoutDerived.mainLayoutStandard());

  type WhoV6 = "prisoner" | "warden";
  /** every drawing of the rig, in its own order (cast.layers); the last five of
   *  the prisoner's are swapped in while he flicks something at the board */
  const LAYERS: Record<WhoV6, string[]> = {
    prisoner: ["body", "towel", "arms_upper", "fore_under", "fore_over", "head", "blink", "flick_under", "flick_mid", "flick_hold", "flick_out", "prop_butt"],
    warden: ["bat_upper", "body", "free_arm", "cord", "head", "blink", "bat_fore"],
  };
  const RIG_URL: Record<Who, string> = {
    prisoner: new URL("../../assets/castLayers/v6/prisoner/cast.spine.json", import.meta.url).href,
    warden: new URL("../../assets/castLayers/v6/warden/cast.spine.json", import.meta.url).href,
    digger: new URL("../../assets/castLayers/v7/digger/cast.spine.json", import.meta.url).href,
    bruiser: new URL("../../assets/castLayers/v7/bruiser/cast.spine.json", import.meta.url).href,
  };
  /** v7: one sheet per figure (picture name -> frame) */
  const SHEET_URL: Partial<Record<Who, { frames: string; image: string }>> = {
    digger: {
      frames: new URL("../../assets/castLayers/v7/digger/cast_atlas.json", import.meta.url).href,
      image: new URL("../../assets/castLayers/v7/digger/cast_atlas.png", import.meta.url).href,
    },
    bruiser: {
      frames: new URL("../../assets/castLayers/v7/bruiser/cast_atlas.json", import.meta.url).href,
      image: new URL("../../assets/castLayers/v7/bruiser/cast_atlas.png", import.meta.url).href,
    },
  };
  const textureKey = (who: WhoV6, layer: string) =>
    `htV6${who[0].toUpperCase()}${who.slice(1)}${layer
      .split("_")
      .map((w) => w[0].toUpperCase() + w.slice(1))
      .join("")}` as keyof typeof app.stateApp.loadedAssets;
  let sheet = $state.raw<Record<string, Texture> | null>(null);
  const textures = $derived.by(() => {
    if (SHEET_URL[props.who]) return sheet;
    const who = props.who as WhoV6;
    const selected: Record<string, Texture> = {};
    for (const layer of LAYERS[who]) {
      const texture = app.stateApp.loadedAssets[textureKey(who, layer)] as Texture | undefined;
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
      pending = fetchJson<CastSpineJson>(url);
      rigs.set(url, pending);
    }
    return pending;
  };
  for (const who of ["prisoner", "warden"] as const) void loadRig(RIG_URL[who]);

  $effect(() => {
    const url = SHEET_URL[props.who];
    if (!url) return;
    let disposed = false;
    loadCastSheet(url)
      .then((pictures) => { if (!disposed) sheet = pictures; })
      .catch((error) => console.error(error));
    return () => {
      disposed = true;
      sheet = null;
    };
  });

  // its own derived: the mount below must run again only when this flips, not
  // every time the placement is worked out anew (a resize rebuilt the figure)
  const mayStrike = $derived(props.strikeEdge !== undefined);

  $effect(() => {
    const who = props.who;
    const besideBoard = mayStrike;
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
      const strikes = besideBoard && mounted.reach.stance !== undefined;
      figure = mounted;
      update = () => mounted?.update(performance.now());
      if (parentContext) parentContext.parent.addChild(mounted.view);
      else {
        // behind the board's housing, over the backdrop (the slot the Spine
        // cast has always used), so the reels win any overlap; a strike that
        // lands on the rail puts him between the housing and the symbols
        const symbols = strikes ? pixi.stage.children.findIndex((child) => child.children.some((c) => c.label === "ht-board")) : -1;
        if (strikes && symbols < 0) console.error("Cast: no ht-board to stand under");
        pixi.stage.addChildAt(mounted.view, symbols >= 0 ? symbols : Math.min(2, pixi.stage.children.length));
      }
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
    const ontap = props.ontap;
    const view = figure?.view;
    if (!view || !ontap) return;
    view.on("pointertap", ontap);
    return () => void view.off("pointertap", ontap);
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

  // chosen on the pick screen: he makes his entrance once he is on the stage
  // (his rig may still be loading when the screen closes)
  $effect(() => {
    const mounted = figure;
    if (!mounted || props.who !== stateGame.inmate || stateInmatePick.arrival === arrived) return;
    arrived = stateInmatePick.arrival;
    // the screen fades out over him for 0.26 s: start when he can be seen
    const wait = setTimeout(() => mounted.react("enter"), PICK_FADE_MS);
    return () => clearTimeout(wait);
  });

  $effect(() => {
    if (figure) figure.director.holdVariants = !context.stateXstateDerived.isIdle();
  });

  // the inmate beside the board starts the win lines with his throw
  $effect(() => {
    const who = props.who;
    const mounted = figure;
    if (who === "warden" || !mounted?.canThrow) return;
    return setLineThrower({ who, go: (speed, within) => mounted.throwNow(speed, within) });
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
    const [fullLo, envHi] = figure.envelope;
    const rightLimit = Math.min(context.stateLayoutDerived.canvasSizes().width - SCREEN_GAP * std.scale,
      props.cut?.outerEdge ?? Infinity);
    const leftLimit = props.innerEdge === undefined ? -Infinity : toCanvasX(props.innerEdge + BOARD_GAP);
    const natural = (props.height / contentHeight) * std.scale * 0.82;
    const verticalLimit = props.fitToGround
      ? (Math.max(0, props.groundY - props.topY) * std.scale) / contentHeight
      : Infinity;
    // v7: a raised hand reaches well above the head the box is measured from
    const { top, stance, strikeTop } = figure.reach;
    const base = props.cut ? y0 + props.cut.fraction * contentHeight : y1;
    const baseY = toCanvasY(props.cut ? props.cut.y : props.groundY);
    const raiseLimit = props.headroom === undefined || top === undefined ? Infinity : (baseY - props.headroom) / (base - top);
    const fit = (lo: number) => Math.min(natural, verticalLimit, raiseLimit, (rightLimit - leftLimit) / (envHi - lo));
    // v7 portrait: his punch may pass under the logo, so only his stance has to
    // fit the right half — unless the fist would be level with the logo
    const strikeClear = props.cut !== undefined && stance !== undefined && strikeTop !== undefined
      && baseY - (base - strikeTop) * fit(stance) >= props.cut.strikeBelow;
    // v7 beside the board: his stance keeps off the housing, the punch may land on it
    const strikeLimit = props.strikeEdge === undefined || stance === undefined ? undefined : toCanvasX(props.strikeEdge);
    const envLo = strikeClear || strikeLimit !== undefined ? stance! : fullLo;
    const drawScale = Math.min(fit(envLo), strikeLimit === undefined ? Infinity : (rightLimit - strikeLimit) / (envHi - fullLo));

    figure.view.scale.set(drawScale, drawScale);
    const wanted = toCanvasX(props.x) - contentCenterX * drawScale;
    figure.view.x = Math.max(leftLimit - envLo * drawScale, (strikeLimit ?? -Infinity) - fullLo * drawScale, Math.min(wanted, rightLimit - envHi * drawScale));
    figure.view.y = toCanvasY(props.fitToGround ? props.groundY : props.topY) - (props.fitToGround ? y1 : y0) * drawScale;
    if (props.cut) {
      const cutY = toCanvasY(props.cut.y) - (y0 + props.cut.fraction * contentHeight) * drawScale;
      if (cutY + y0 * drawScale >= toCanvasY(props.cut.minTop)) figure.view.y = cutY;
    }
    figure.cutBelow(props.cut ? (props.cut.hideBelow - figure.view.y) / drawScale : null);
    figure.view.alpha = props.alpha ?? 1;
    // tappable over what is seen of him: in portrait the housing hides his legs
    const seenTo = props.cut ? Math.min(y1, (props.cut.hideBelow - figure.view.y) / drawScale) : y1;
    figure.view.hitArea = new Rectangle(x0, y0, x1 - x0, seenTo - y0);
    figure.view.eventMode = props.ontap ? "static" : "none";
    figure.view.cursor = props.ontap ? "pointer" : "default";
  });
</script>
