<script lang="ts">
	import { Container, Sprite } from 'pixi-svelte';
	import WarpSprite from './WarpSprite.svelte';
	import { hasFrameAct } from '../game/symbolFrameAct';

	import { SYMBOL_SIZE } from '../game/constants';
	import { getSymbolInfo } from '../game/utils';
	import { poseKeyAt, smearAt } from '../game/posePlan';
	import { HOLD_MS } from '../game/symbolWinMotion';
	import type { FrameActDraw } from '../game/symbolFrameAct';

	/**
	 * The symbol's art, drawn either as the single flat sprite it has always been
	 * or — where the art has been delivered cut into layers — as a stack of parts
	 * with their own transforms.
	 *
	 * Every place that used to write `<Sprite key={symbolInfo.assetKey} …/>` goes
	 * through here instead, so the rigged and unrigged paths cannot drift: the
	 * win animation, the landing and the resting board all get the same geometry,
	 * the same size ratios and the same additive overlay treatment.
	 *
	 * A symbol with no rig renders EXACTLY what it rendered before — one sprite,
	 * one draw call — so rigging one symbol costs nothing anywhere else.
	 */
	type Props = {
		symbolInfo: ReturnType<typeof getSymbolInfo>;
		/** board symbol name (H4, S, …); selects the rig */
		symbolName?: string;
		/** which motion the parts should run, if any */
		mode?: 'win' | 'land' | 'none';
		/** milliseconds into that motion */
		t?: number;
		/**
		 * Draw the art as an additive copy in this tint instead of normally — the
		 * white impact flash and the specular bloom both come through here so a
		 * rigged symbol's flash follows its parts instead of ghosting the
		 * un-rigged pose over the top of them.
		 */
		overlayTint?: number;
		overlayAlpha?: number;
		/** multiplies the drawn size, for callers that scale the art itself */
		scale?: number;
		/** Which reel cell this is; retained for the board placement contract. */
		cell?: { reel: number; row: number };
		/** this win is a big one: unlocks the rarer face */
		big?: boolean;
		/**
		 * Time on the shared idle clock, ms. Supplying it lets the two CHARACTER
		 * symbols sway while the board is settled (game/idleSway.ts) — they draw
		 * their part stack at rest instead of the flat sprite. Omitting it is the
		 * old behaviour for every symbol: one draw call and no motion but the
		 * ambient breath.
		 */
		swayT?: number;
		/**
		 * A hand-drawn act's drawing for this frame (game/symbolFrameAct.ts), or nothing. 'over' draws it on top
		 * of the symbol's own art (the moving part of an opaque card); 'swap' draws it instead, `scale` x the size.
		 */
		act?: FrameActDraw | null;
	};

	const props: Props = $props();
	const STATIC_CHARACTER_SYMBOLS = ['H1', 'H2', 'H3'];
	const keepCharacterArtStatic = $derived(STATIC_CHARACTER_SYMBOLS.includes(props.symbolName ?? ''));

	const width = $derived(SYMBOL_SIZE * props.symbolInfo.sizeRatios.width * (props.scale ?? 1));
	const height = $derived(SYMBOL_SIZE * props.symbolInfo.sizeRatios.height * (props.scale ?? 1));
	// Rigged only where the parts are actually doing something. At rest — the
	// spinning strip and the settled board, which is the overwhelming majority of
	// frames — a rigged symbol draws its ORIGINAL flat sprite: one draw call
	// instead of four per cell, and pixel-identical, because check_parts.py
	// requires the stack to match the artist's assembled _full.png (H4 measures
	// IoU 1.00). The stack only appears for the beats that need it.
	// Do not swap idle textures. The H2 blink and H3 beak variants are separate
	// drawings; showing either for one ~110ms frame reads as the whole symbol
	// flashing. Facial/beak variants remain available for deliberate win beats.
	const blinking = false;

	// Stop and idle always draw the exact same flat source sprite. Previously a
	// stopping symbol switched to its part stack for `land`, then H1/H2 switched
	// again to an idle-sway stack. Since those stacks are not pixel-identical to
	// the flat art, each transition appeared as a one-frame flash. Parts are now
	// reserved for deliberate win animation only.
	// Capo Nostra's object symbols use the new single-piece paintings. The
	// inherited Miami part rigs depict people, a flamingo, a boombox and a
	// convertible, so swapping to them during a win would flash the old theme.
	const mode = $derived(props.mode ?? 'none');
	// ── the pose sheet ─────────────────────────────────────────────────────────
	//
	// Three more DRAWINGS of this symbol, played as a timeline through the win
	// hold (game/posePlan.ts). When one is up it REPLACES the art entirely — flat
	// sprite and rigged stack alike — because a pose changes the silhouette, and
	// the parts stack is exactly the thing that cannot.
	//
	// Only h1 and h2 have sheets; every other symbol returns null here and renders
	// precisely what it rendered before.
	const poseKey = $derived(
		mode === 'win' && !keepCharacterArtStatic
			? poseKeyAt(props.symbolName ?? '', props.t ?? 0, HOLD_MS)
			: null,
	);
	// A cut between two drawings is a cut; a cut with one stretched frame either
	// side is a movement. Horizontal only — the stretch is along the direction the
	// character is moving, which is what a smear frame is.
	const smear = $derived(poseKey ? smearAt(props.t ?? 0, HOLD_MS) : 0);

	const overlay = $derived((props.overlayAlpha ?? 0) > 0.01);
	// a 'swap' act replaces the art (and its shadow and edge, which are its silhouette); an 'over' act adds to it
	// `key` null = the act's lead-in or settle: the symbol's own art, bent by `act.warp` (game/flowWarp.ts)
	const swap = $derived(props.act?.mode === 'swap' && props.act.key ? props.act : null);
	const over = $derived(props.act?.mode === 'over' && props.act.key ? props.act : null);
	const warp = $derived(props.act?.warp ?? null);
	// A symbol with a drawn act draws its art as a bendable mesh at all times (one quad while nothing bends it), so
	// nothing is mounted or unmounted when an act starts: a child created later would be appended on top of its siblings.
	const meshed = $derived(hasFrameAct(props.symbolInfo.assetKey));
	const baseKey = $derived(swap?.key ?? props.symbolInfo.assetKey);
	const actScale = $derived(swap?.scale ?? 1);
	// The symbol's own light, on only while it is paying. Skipped entirely when
	// this instance is drawing the flash or bloom copy — a light drawn three times
	// over itself is just a white blob.


	// Sizes are multiples of the symbol's own draw size, not pixels: the car is
	// 470px of art across and the J is 205, and one pixel value cannot be right
	// for both. 1.045 is a hair over 2px of edge on a 118px cell.
	const EDGE_COLOR = 0x12071f;
	const SHADOW_SCALE = 1.07;
	const SHADOW_OFFSET = { x: 3, y: 9 };
	const RIM_COLOR = 0xfff6e8;

	// The four lows get the heavier treatment, and it is not decoration.
	//
	// They are the most common symbols on the grid and they are the flattest art
	// in the game: an engraved suit on a dark chip. A thick light rim inside a
	// dark border is what makes a chip read as a struck disc with a raised edge
	// rather than as a printed circle. The premiums are already illustrations
	// with their own painted outlines, so they need a border to separate them
	// from the panel and nothing more.
	const RIM_SYMBOLS = ['L1', 'L2', 'L3', 'L4'];
	const hasRim = $derived(RIM_SYMBOLS.includes(props.symbolName ?? ''));
	const EDGE_SCALE = $derived(hasRim ? 1.105 : 1.05);
	const RIM_SCALE = 1.055;

	// Parts are authored on the same square canvas as the flat symbol, so a part
	// is drawn at the symbol's full size and lands in place by its own transparent
	// margins. Its pivot comes from the measured bbox (partsManifest.ts): the
	// container sits ON the pivot and the sprite is pushed back by the same
	// amount, which is what makes a rotation happen about the handle's mounting
	// point rather than about the middle of the cell.

</script>

<!--
	WEIGHT: a shadow and an edge, drawn under whichever art follows.

	A reference build Stone pointed at (same 5x4/14-line shape, same engine,
	passed review) draws every symbol with a hard drop shadow and a heavy
	border, and its royals with a bright rim inside that border. Ours were flat
	art dropped straight onto a flat panel. The difference does not read as a
	different style: theirs are objects sitting on a board, ours are stickers
	printed on it.

	Done as two extra draws of the SYMBOL'S OWN TEXTURE rather than as baked
	art, for three reasons that all turned out to matter:

	  · the art already fills its 512 canvas (h2/h3/h4 run to within 20px of the
	    edge), so a baked outline would be clipped flat across the flamingo's
	    beak and the boombox's handle;
	  · scaling a tinted copy gives an outline PROPORTIONAL to the symbol, so
	    one number is right for a wide car and a narrow letter;
	  · it applies to the rigged path for free. The parts stack replaces the flat
	    art during a win, which is exactly when the symbol is biggest — a baked
	    edge would vanish at that moment, or would have to be baked into every
	    part and would then draw a seam around each one.

	The silhouette used is always the flat symbol, so it stays put while parts
	move on top of it. That is also how it should behave: the shadow belongs to
	the symbol's footprint, not to its head turning.

	Not drawn for the flash/bloom copies (`overlay`) — those are additive passes
	of the same art, and a black shadow added to a white flash is a grey smear.
-->
<Container>
	{#if !overlay}
		{#if meshed}
			<!-- a 'swap' act changes the silhouette, so its shadow and edge bend with it; an 'over' card's edge is pinned -->
			<WarpSprite
				key={baseKey}
				width={width * actScale * SHADOW_SCALE}
				height={height * actScale * SHADOW_SCALE}
				x={SHADOW_OFFSET.x}
				y={SHADOW_OFFSET.y}
				tint={0x000000}
				alpha={0.5}
				{warp}
			/>
			<WarpSprite key={baseKey} width={width * actScale * EDGE_SCALE} height={height * actScale * EDGE_SCALE} tint={EDGE_COLOR} {warp} />
		{:else}
			<Sprite
				anchor={0.5}
				key={baseKey}
				width={width * actScale * SHADOW_SCALE}
				height={height * actScale * SHADOW_SCALE}
				x={SHADOW_OFFSET.x}
				y={SHADOW_OFFSET.y}
				tint={0x000000}
				alpha={0.5}
			/>
			<Sprite anchor={0.5} key={baseKey} width={width * actScale * EDGE_SCALE} height={height * actScale * EDGE_SCALE} tint={EDGE_COLOR} />
		{/if}
		{#if hasRim}
			<!--
				The four card-suit chips only. A bright inner edge is what makes a chip
				read as a struck disc with a milled edge rather than as a flat coloured
				circle. Warm white rather than pure white, which over the wine-red
				suits goes pink and looks like a mis-print.
			-->
			<Sprite
				anchor={0.5}
				key={props.symbolInfo.assetKey}
				width={width * RIM_SCALE}
				height={height * RIM_SCALE}
				tint={RIM_COLOR}
			/>
		{/if}
	{/if}

	{#if meshed}
		<!-- the art, and on top of it the moving part of an 'over' act: both on the same grid, so the card bends as one
		     picture and its resting pose never shows through under the drawing -->
		<WarpSprite
			key={baseKey}
			width={width * actScale}
			height={height * actScale}
			tint={overlay ? props.overlayTint : undefined}
			alpha={overlay ? props.overlayAlpha : 1}
			blendMode={overlay ? 'add' : undefined}
			{warp}
		/>
		<WarpSprite
			key={over?.key ?? props.symbolInfo.assetKey}
			visible={!!over}
			{width}
			{height}
			tint={overlay ? props.overlayTint : undefined}
			alpha={overlay ? props.overlayAlpha : 1}
			blendMode={overlay ? 'add' : undefined}
			{warp}
		/>
	{:else}
		<Sprite
			anchor={0.5}
			key={poseKey ?? props.symbolInfo.assetKey}
			width={width * (1 + 0.16 * smear)}
			height={height * (1 - 0.05 * smear)}
			tint={overlay ? props.overlayTint : undefined}
			alpha={overlay ? props.overlayAlpha : 1}
			blendMode={overlay ? 'add' : undefined}
		/>
	{/if}
</Container>
