/**
 * The WILD cell's hand-drawn act (12-02; house-rules C1b; audit qa/1202-vs-bounty item 7, Stone 問答「WILD 補逐格動作」).
 * WILD never lands from the reels here: it is the road the feature reels pave (tile + hud/wild_wordmark.png).
 * A small chequered pennant on a pole pops up from BEHIND the wordmark, whips right, whips left, loops and
 * ducks back (art new-games/hairpin-heat/art/2026-12-02-wild-flag, process.py: drawings 2..7; 1 and 8 are the
 * word alone). The frames are in the wordmark's own pixel space: canvas 1200x700, anchor (0.5, 1) on the word's
 * ink top (4 px under the wordmark's top edge), so a frame drawn at the wordmark sprite's scale lines up.
 * Plays when a cell is paved, on a paying WILD cell, and when a duel / extra-lap reel turns WILD.
 */
import * as PIXI from 'pixi.js';

export const PENNANT = {
	keys: [2, 3, 4, 5, 6, 7].map((n) => `hhWildPennant${n}`),
	/** frames at 60 fps per drawing (2..7) */
	holds: [4, 5, 5, 6, 5, 5],
	/** the wordmark's ink top in its own px (wild_wordmark.png 753x313 since the 12-11 redraw, bbox from y 4) */
	wordTop: 4,
	wordH: 313,
} as const;

export const PENNANT_S = PENNANT.holds.reduce((a, b) => a + b, 0) / 60;

export type Pennant = { sprite: PIXI.Sprite; start: number };

/** a pennant behind `word` (a wordmark sprite, anchor 0.5) inside `parent`, just under the word */
export const makePennant = (parent: PIXI.Container, word: PIXI.Sprite): Pennant => {
	const sprite = new PIXI.Sprite(PIXI.Texture.EMPTY);
	sprite.anchor.set(0.5, 1);
	sprite.visible = false;
	parent.addChildAt(sprite, Math.max(0, parent.getChildIndex(word)));
	return { sprite, start: -1 };
};

/** start (or restart) the act at time t */
export const playPennant = (p: Pennant, t: number) => {
	p.start = t;
};

/** draw the pennant for time t (seconds on the same clock as playPennant) */
export const updatePennant = (p: Pennant, t: number, word: PIXI.Sprite, textures: PIXI.Texture[]) => {
	if (p.start < 0 || t < p.start || textures.length === 0) return void (p.sprite.visible = false);
	let f = (t - p.start) * 60;
	let i = 0;
	while (i < PENNANT.holds.length && f >= PENNANT.holds[i]) {
		f -= PENNANT.holds[i];
		i++;
	}
	if (i >= PENNANT.holds.length) return void (p.sprite.visible = false);
	const tex = textures[i];
	if (!tex || tex === PIXI.Texture.EMPTY) return void (p.sprite.visible = false);
	p.sprite.texture = tex;
	p.sprite.visible = word.visible && word.alpha > 0.05;
	p.sprite.alpha = word.alpha;
	p.sprite.scale.set(word.scale.x, word.scale.y);
	// the word's ink top: its centre minus half its height, plus the wordmark's 4 px margin at its scale
	p.sprite.position.set(word.x, word.y - word.height / 2 + PENNANT.wordTop * word.scale.y);
};

/** the six textures from the loaded assets */
export const pennantTextures = (assets: Record<string, unknown>) =>
	PENNANT.keys.map((k) => (assets[k] as PIXI.Texture | undefined) ?? PIXI.Texture.EMPTY);
