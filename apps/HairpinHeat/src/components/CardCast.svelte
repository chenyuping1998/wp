<script lang="ts">
	/**
	 * A side character's Spine 4.3 rig standing on a feature card in place of the 1123C still (1126J,
	 * self-check 1126 H2, house rule B12: a character at a feature beat moves on that beat's clock). Used
	 * by FreeSpinIntro / FreeSpinOutro (the rival) and Win (base game: BIG / MEGA / MAX the driver, SUPER
	 * the rival; in GREEN FLAG / TITLE CHASE the rival on every level — 1126L).
	 * Logic: game/cardCast.ts.
	 *
	 * Placement is the still's: (x, y) is the bottom-centre of the still's drawn box and `height` its
	 * drawn height. The stills (people/driver.png, rival.png) are the rigs' master drawings cropped
	 * crown-to-sole, so the rig's rest pose (idle t = 0, measured from the rig: game/cardCast.inkTop) is
	 * scaled to exactly that height with its feet on (x, y) — same place, same size. Facing: the rigs are
	 * drawn looking left like the stills (castRig43.CAST_MIRROR, both false); `facing="right"` mirrors the
	 * figure on a card that wants her to look the other way (1126L: the FS cards in landscape).
	 *
	 * Clock: the figure advances on the card's own clock — real time × `rate` (the card's featureTimeScale
	 * in turbo when its clock runs on it) — and a new `act.seq` starts `act.clip` from its first frame
	 * (win_big -> idle, watch -> watch_loop, enter -> idle). Nothing waits on a clip: START, skip and
	 * turbo work exactly as they did with the still. The rig's keyed sound events are not wired here (the
	 * side cast plays them; the cards' sounds are the cards' own).
	 *
	 * Opacity: the rig is ~20 overlapping layers, and pixi multiplies every ancestor's alpha (a card's
	 * FadeContainer, its own fade-ins) into each layer, which would show the hidden ones (the far arm, the
	 * leg under the trousers) through. So the holder cancels the ancestors' alpha (1 / their product) and
	 * the figure is faded as one flattened picture (AlphaFilter) by their product × `alpha` — the same
	 * flatten-while-fading path CastSpine uses, extended to fades the figure does not own.
	 *
	 * Rig or still is decided when the card mounts (cardCastNow): not exported (the rival until her rig
	 * is in index.json), failed, or still loading -> `fallback` (the card's old still) for this showing.
	 *
	 * Drawn big reaction (11-27 review fix, "Poor animations"): when the figure has a hand-drawn sheet
	 * registered in game/castBigTimeline.ts and it has loaded, `win_big` plays those drawings instead of the
	 * rig's clip, on the card's clock — the same sheet, anchor and fit the side cast uses (CastSpine.svelte),
	 * in the rig's own view so it is placed, mirrored and faded exactly like the rig. Drawing 0 and the last
	 * drawing are the rig's rest drawing; after it the rig is back on idle t = 0. A card that needs a beat
	 * inside the reaction (FreeSpinIntro's slam) asks game/cardCast.ts cardPeakTime for it.
	 */
	import type { Snippet } from 'svelte';
	import { AlphaFilter, Container, Sprite, Texture } from 'pixi.js';
	import { getContextApp, getContextParent } from 'pixi-svelte';

	import { CastSpine43 } from '../game/castSpine43';
	import { CAST_MIRROR, boardDir, type CastWho } from '../game/castRig43';
	import { CAST_BIG, CAST_BIG_FPS, castBigDrawingAt, castBigHolds, castBigSequence } from '../game/castBigTimeline';
	import { SPINE_MOVES } from '../game/castSet';
	import { cardCastNow, cardClipChain, inheritedAlpha, inkTop, type CardAct } from '../game/cardCast';

	type Props = {
		who: CastWho;
		/** bottom-centre of the still's drawn box, parent units */
		x?: number;
		y?: number;
		/** the still's drawn height (crown to soles) */
		height: number;
		act: CardAct;
		/** the card's clock rate (1 = real time) */
		rate?: number;
		/** the figure's own opacity (what the card used to set on the still's container) */
		alpha?: number;
		/** drawn instead when there is no rig for this showing */
		fallback: Snippet;
		/**
		 * which way the figure looks: 'left' (default) like the still; 'right' mirrors it (1126L: the FS
		 * cards in landscape, where she stands left of the card and now looks at it)
		 */
		facing?: 'left' | 'right';
		/**
		 * seconds of idle after a drawn big reaction before it plays again, while the act is still `win_big`
		 * (11-27: a card that stays up for seconds — the big-win count, a card waiting for START / BACK — keeps
		 * moving instead of standing still after one reaction). Unset: once.
		 */
		again?: number;
	};
	const props: Props = $props();
	const app = getContextApp();

	// decided once, when the card shows (a later load never swaps the still out mid-card); a card that
	// changes figure re-keys this component (Win: {#key scene.person})
	const who = props.who;
	const loaded = cardCastNow(who) ?? null;
	const holder = loaded ? new Container({ label: `hh-card-cast-${who}` }) : null;
	if (holder) getContextParent().addToParent(holder);

	let figure = $state<CastSpine43 | null>(null);
	/** rest ink height above the feet, skeleton units (idle t = 0) */
	let restTop = 0;

	// ── the drawn big reaction (game/castBigTimeline.ts), when one is registered and loaded ──────────
	const sheet = CAST_BIG[who];
	/** rig x direction toward the board (the sheet's fit.dx is along it) */
	const dir = boardDir(who);
	const bigFrames = () => {
		if (!sheet) return null;
		const frames = (app.stateApp.loadedAssets as Record<string, unknown> | undefined)?.[sheet.key];
		return Array.isArray(frames) && frames.length > 0 ? (frames as Texture[]) : null;
	};
	/** the sequence playing on the card's clock (seconds since its start), or null */
	let big: { t: number; frames: Texture[]; holds: readonly number[]; sequence: readonly number[]; seconds?: number } | null = null;
	/** 12-26 (castSet.ts): the rig's own clip for the big reaction; the low one, as high as the v25 drawings on these cards */
	const bigClip = loaded?.spine ? (SPINE_MOVES.big.low ?? SPINE_MOVES.big.high) : null;
	/** card-clock seconds of idle left before the reaction plays again (props.again), or null */
	let againIn: number | null = null;
	let bigSprite: Sprite | null = null;
	const poseBig = () => {
		if (big?.seconds !== undefined) {
			if (big.t < big.seconds || !figure) return;
			big = null;
			figure.play('idle', [], true, true);
			againIn = props.again !== undefined && props.act.clip === 'win_big' ? props.again : null;
			return;
		}
		if (!big || !bigSprite || !sheet || !figure) return;
		const step = castBigDrawingAt(big.holds, Math.floor(big.t * CAST_BIG_FPS + 1e-6));
		if (step >= big.holds.length) {
			// the last drawing hands back to the rig's idle t = 0, no mix (it is the rest drawing)
			big = null;
			bigSprite.visible = false;
			figure.setRigVisible(true);
			figure.play('idle', [], true, true);
			againIn = props.again !== undefined && props.act.clip === 'win_big' ? props.again : null;
			return;
		}
		const texture = big.frames[big.sequence[step]] ?? big.frames[big.frames.length - 1];
		bigSprite.texture = texture;
		bigSprite.anchor.copyFrom(texture.defaultAnchor ?? { x: 0.5, y: 1 });
		bigSprite.position.set(dir * sheet.fit.dx, -sheet.fit.dy);
		bigSprite.scale.set(sheet.unitsPerPx * sheet.fit.scale);
	};
	/** start the drawings from their first frame; false when there is no loaded sheet (the rig's clip plays) */
	const startBig = () => {
		if (bigClip && figure && loaded?.clips.has(bigClip)) {
			big = { t: 0, frames: [], holds: [], sequence: [], seconds: figure.clipSeconds(bigClip) };
			figure.playMove(bigClip);
			return true;
		}
		const frames = bigFrames();
		if (!frames || !figure || !bigSprite) return false;
		big = { t: 0, frames, holds: castBigHolds(who, frames.length), sequence: castBigSequence(who, frames.length) };
		figure.play('idle', [], true, true);
		figure.setRigVisible(false);
		bigSprite.visible = true;
		poseBig();
		return true;
	};
	const stopBig = () => {
		againIn = null;
		if (!big) return;
		big = null;
		if (bigSprite) bigSprite.visible = false;
		figure?.setRigVisible(true);
	};

	$effect(() => {
		const pixi = app.stateApp.pixiApplication;
		if (!loaded || !holder || !pixi) return;
		const mounted = new CastSpine43(loaded.rig, loaded.data, loaded.texture, `hh-card-cast-${who}-rig`);
		restTop = loaded.rig.castPack.restTop ?? (inkTop(mounted.view) || loaded.measure.height);
		mounted.view.visible = false;
		const sprite = new Sprite(Texture.EMPTY);
		sprite.label = `hh-card-cast-big-${who}`;
		sprite.visible = false;
		mounted.view.addChild(sprite);
		bigSprite = sprite;
		holder.addChild(mounted.view);
		const fade = new AlphaFilter({ alpha: 1, resolution: 'inherit' });
		const fadeFilters = [fade];
		let filtered = false;
		let clockMs = 0;
		let lastWall = performance.now();
		const tick = () => {
			const wall = performance.now();
			const dt = Math.min(0.1, (wall - lastWall) / 1000);
			lastWall = wall;
			const step = dt * Math.max(0, props.rate ?? 1);
			clockMs += step * 1000;
			if (big) {
				big.t += step;
				poseBig();
			} else if (againIn !== null) {
				againIn -= step;
				if (againIn <= 0) {
					againIn = null;
					startBig();
				}
			}
			mounted.update(clockMs);
			// cancel the ancestors' alpha on the holder, fade the flattened figure by it instead
			const inherited = inheritedAlpha(holder.parent);
			const shown = inherited * Math.max(0, Math.min(1, props.alpha ?? 1));
			holder.alpha = inherited > 0.001 ? 1 / inherited : 1;
			mounted.view.visible = shown > 0.001;
			const fading = shown > 0.001 && shown < 0.999;
			if (fading) fade.alpha = shown;
			if (fading !== filtered) {
				mounted.view.filters = fading ? fadeFilters : [];
				filtered = fading;
			}
		};
		pixi.ticker.add(tick);
		figure = mounted;
		tick();
		if (import.meta.env.DEV)
			(window as unknown as { __HH_CARD_CAST__: unknown }).__HH_CARD_CAST__ = {
				who,
				figure: mounted,
				restTop,
				state: () => ({ current: mounted.current(), scale: mounted.view.scale.y, holderAlpha: holder.alpha, filtered }),
			};
		return () => {
			pixi.ticker.remove(tick);
			mounted.view.filters = [];
			fade.destroy();
			big = null;
			bigSprite = null;
			figure = null;
			mounted.destroy();
		};
	});

	// the act: its clip from the first frame — no blend into the very first one (the figure was not on
	// screen), the rig's 0.16 s mix into a later one (the outro's watch -> win_big)
	let playedSeq: number | null = null;
	$effect(() => {
		const { clip, seq } = props.act;
		if (!figure || !loaded || seq === playedSeq) return;
		const first = playedSeq === null;
		playedSeq = seq;
		// a win_big cue while the drawn reaction is still playing is the same celebration (the next big-win level
		// arriving with the same figure): it plays on rather than jumping back to its first drawing
		if (clip === 'win_big' && big) return;
		stopBig();
		if (clip === 'win_big' && startBig()) return;
		const chain = cardClipChain(loaded.clips, clip);
		if (!chain) return;
		figure.play(chain.first, chain.then, chain.loop, first);
	});

	// placement: feet on (x, y), the rest pose exactly `height` tall, facing as asked (the rig's x = 0 is
	// between the feet and its ink is symmetric about it to ±4 units, so a mirror does not move her)
	$effect(() => {
		if (!figure || !holder || restTop <= 0) return;
		const s = props.height / restTop;
		holder.position.set(props.x ?? 0, props.y ?? 0);
		// CAST_MIRROR: drawn facing right; otherwise drawn facing left like the stills
		const flip = (props.facing === 'right') !== CAST_MIRROR[who];
		figure.view.scale.set(flip ? -s : s, s);
	});
</script>

{#if !loaded}
	{@render props.fallback()}
{/if}
