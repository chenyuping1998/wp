import { Container, Graphics, Sprite, Texture, TextureSource } from 'pixi.js';
import { BACKGROUND_SIZE } from './backgroundMotion';
import LAYOUT from './bgLayout.json';

// Delft Tulips backdrops (art 2026-11-25-delft-batch1 F, built by design/delft/build_delft_art.py backgrounds):
// the canal with its gabled houses, the windmill and the bulb field for the base game; the painter's studio
// (window on the canal, Delftware shelves, easel, an empty vase) for the free game. Crossfaded on setNight.
// The cast strip (right of FX_RIGHT) is faded toward paper in both plates (cast-reads-off-background) and the
// right foreground tulips are baked in there, still.
//
// Background must move (house rule C2), the props delivered as separate layers (kick-off answer 14):
// base game: ripples drift on the canal, a boat drifts along it, two cloud rows drift, the left foreground tulips
// sway. Free game: a boat passes on the canal outside the window (under the glazing bars), the tulips in the vase
// sway, the drawing pinned on the easel lifts at its free corner, sunlight from the window falls across the room
// with dust turning in it (code: soft beams + motes). The middle third (what a phone held upright shows) has the
// clouds, and in the studio the motes above the board.
//
// Nothing that moves reaches the cast strip right of FX_RIGHT (design/check_background.mjs). The windmill's sails
// were tried turning (11-26): at 16:9 they swept behind the broker's bulb hand, arm and torso in every sample and at
// 4:3 only loose blade tips showed at the edge (qa-1126-delft), so they are painted still into the plate.

/** the painted props, loaded with the backdrops */
export const PROP_KEYS = ['bgMgWater', 'bgMgBoat', 'bgMgCloud1', 'bgMgCloud2', 'bgMgTulipsLeft',
	'bgFgVaseTulips', 'bgFgPaper', 'bgFgBoat', 'bgFgWindowBars', 'bgLightShaft'] as const;

/** nothing that moves may reach the cast strip right of this backdrop x */
export const FX_RIGHT = 1500;

/** dust motes use the game's soft white glow (fx_glow.png) */
export const SMOKE_KEY = 'fxGlow';
const SMOKE_SIZE = 128;

type Sway = { s: Sprite; k: number; phase: number; amp: number; speed: number };

export function createBackgroundScene(textures: Record<string, Texture>) {
	const root = new Container(); root.label = 'Delft Tulips / canal + painter\'s studio'; root.eventMode = 'none';
	const canal = new Sprite(textures.mgBgBase), studio = new Sprite(textures.mgBgFree);
	for (const sprite of [canal, studio]) { sprite.width = BACKGROUND_SIZE.width; sprite.height = BACKGROUND_SIZE.height; root.addChild(sprite); }
	studio.alpha = 0;
	const tex = (key: string) => textures[key] ?? Texture.EMPTY;   // a missing prop draws nothing rather than throwing
	const rnd = (i: number, k: number) => { const s = Math.sin(i * 127.1 + k * 311.7) * 43758.5453; return s - Math.floor(s); };
	const glow = textures[SMOKE_KEY] ?? new Texture({ source: new TextureSource({ width: SMOKE_SIZE, height: SMOKE_SIZE }) });

	// --- base game ----------------------------------------------------------------------------
	const canalFx = new Container(); canalFx.label = 'Clouds / canal ripples + boat / tulips'; root.addChild(canalFx);
	// two cloud rows: the big one over the houses and the board, the small one lower behind the board (a phone
	// held upright sees it above the board); both drift slowly, kept left of the cast strip
	const clouds = [
		{ key: 'bgMgCloud1', x: 150, y: 112, w: 980, drift: 90, alpha: 1, phase: 0 },
		// (11-26 QA: 760 wide it poked out of the board's right edge as a half cloud at 16:9)
		{ key: 'bgMgCloud2', x: 680, y: 300, w: 560, drift: 50, alpha: 0.9, phase: 2.1 },
	].map((c) => {
		const s = new Sprite(tex(c.key)); s.anchor.set(0, 0.5); s.scale.set(c.w / Math.max(1, s.texture.width)); s.alpha = c.alpha;
		canalFx.addChild(s);
		return { s, ...c };
	});
	// canal ripples: two rows of the white marks drifting against each other, clipped to the painted water
	const water = new Container(); water.label = 'canal ripples'; canalFx.addChild(water);
	const canalShape = new Graphics().poly(LAYOUT.mg_canal.flat()).fill(0xffffff); canalFx.addChild(canalShape); water.mask = canalShape;
	const ripples = [{ y: 850, k: 0.62, drift: 26, speed: 0.55, phase: 0 }, { y: 925, k: 0.56, drift: -22, speed: 0.42, phase: 1.7 }].map((r) => {
		const s = new Sprite(tex('bgMgWater')); s.anchor.set(0, 0); s.scale.set(r.k); s.alpha = 0.7; water.addChild(s);
		return { s, ...r };
	});
	// the boat drifts along the canal below the quay and back, bobbing
	const boat = new Sprite(tex('bgMgBoat')); boat.anchor.set(0.5, 0.8); boat.scale.set(0.42); canalFx.addChild(boat);
	// left foreground tulips, bottom-left corner, swaying from their roots
	const tulips: Sway[] = [];
	const tl = new Sprite(tex('bgMgTulipsLeft')); tl.anchor.set(0.5, 1); const tlk = 300 / Math.max(1, tl.texture.width || 600);
	tl.scale.set(tlk); tl.position.set(130, 1084); canalFx.addChild(tl);
	tulips.push({ s: tl, k: tlk, phase: 0.4, amp: 0.045, speed: 0.9 });

	// --- free game ----------------------------------------------------------------------------
	const studioFx = new Container(); studioFx.label = 'Window boat / sun beams + dust / vase tulips / easel drawing'; root.addChild(studioFx);
	// a small boat passes on the canal outside the window, under the glazing bars
	const glass = new Graphics().poly(LAYOUT.fg_window_glass.flat()).fill(0xffffff); studioFx.addChild(glass);
	const fgBoat = new Sprite(tex('bgFgBoat')); fgBoat.anchor.set(0.5, 0.85); fgBoat.scale.set(0.42); fgBoat.mask = glass; studioFx.addChild(fgBoat);
	const bars = new Sprite(tex('bgFgWindowBars')); bars.position.set(0, 440); studioFx.addChild(bars);
	// sunlight from the window across the room onto the floor (warm, normal blend: the wall is near white)
	const beams = [
		{ x: 120, y: 60, len: 1250, w: 280, rot: -0.78, a: 0.42 },
		{ x: 70, y: 260, len: 1150, w: 180, rot: -0.82, a: 0.32 },
		{ x: 150, y: -40, len: 1300, w: 130, rot: -0.74, a: 0.26 },
	].map(({ x, y, len, w, rot, a }, i) => {
		const s = new Sprite(tex('bgLightShaft')); s.anchor.set(0.5, 0); s.position.set(x, y); s.rotation = rot;
		s.width = w; s.height = len; s.tint = 0xffcf6b; s.alpha = 0; studioFx.addChild(s);
		return { s, x, a, phase: i * 2.2 };
	});
	// dust: in the window light on the left wall (left of the board in landscape) and in the band above the board a
	// phone held upright shows (11-26 QA: spread along the beams, ~30 of 34 were behind the opaque board)
	const motes = Array.from({ length: 40 }, (_, i) => {
		const s = new Sprite(glow); s.anchor.set(0.5); s.tint = 0xe8a92e; s.alpha = 0; studioFx.addChild(s);
		const u = rnd(i, 3), v = rnd(i, 5);
		const [x, y] = i < 24 ? [200 + u * 300, 160 + v * 700] : [640 + u * 640, 70 + v * 170];
		// v22 QA: 8-16 px drew 2-4 px dull specks at 1:1 (the glow is soft): one size up, a warmer gold
		return { s, x, y, size: 13 + rnd(i, 7) * 11, rise: 5 + rnd(i, 9) * 9, phase: rnd(i, 11) * 6.28, a: 0.7 + rnd(i, 13) * 0.3 };
	});
	// (11-26: warm floor-light patches were tried here; over the cobalt checker they read as smudges and lightened
	// the easel's ink outlines, and the bet bar covers most of the floor - v22 QA. Removed.)
	// the vase's tulips: stems into the painted vase mouth
	const vt = new Sprite(tex('bgFgVaseTulips')); vt.anchor.set(0.5, 0.985); const vtk = 176 / Math.max(1, vt.texture.width || 360);
	vt.scale.set(vtk); vt.position.set(88, 846); studioFx.addChild(vt);
	tulips.push({ s: vt, k: vtk, phase: 1.9, amp: 0.035, speed: 0.75 });
	// the drawing pinned on the easel canvas: its free lower edge lifts in the draught
	const paper = new Sprite(tex('bgFgPaper')); paper.anchor.set(0.5, 0.06); const pk = 150 / Math.max(1, paper.texture.width || 320);
	paper.scale.set(pk); paper.position.set(280, 574); paper.rotation = -0.09; studioFx.addChild(paper);

	let elapsed = 0, nightness = 0, target = 0, reduced = false, disposed = false, burstAge = 2;
	function update(seconds: number) {
		if (disposed) return;
		const dt = Math.min(0.1, Math.max(0, seconds));
		if (!reduced) { elapsed += dt; burstAge = Math.min(2, burstAge + dt); }
		nightness += Math.sign(target - nightness) * Math.min(Math.abs(target - nightness), dt / 0.7);
		studio.alpha = nightness;
		const t = elapsed, burst = 1 + 0.35 * Math.max(0, 1 - burstAge / 1.5);
		canalFx.alpha = 1 - nightness; canalFx.visible = nightness < 0.999;
		studioFx.alpha = nightness; studioFx.visible = nightness > 0.001;
		// base game
		for (const c of clouds) {
			c.s.position.set(c.x + c.drift * Math.sin(t * 0.07 + c.phase), c.y + 4 * Math.sin(t * 0.19 + c.phase));
			c.s.alpha = c.alpha * (0.9 + 0.1 * Math.sin(t * 0.13 + c.phase));
		}
		for (const r of ripples) {
			r.s.position.set(-30 + r.drift * Math.sin(t * r.speed + r.phase), r.y + 3 * Math.sin(t * r.speed * 1.7 + r.phase));
			r.s.alpha = 0.55 + 0.25 * Math.sin(t * r.speed * 1.3 + r.phase * 2);
		}
		{
			// 46 s there and back between x 40 and 430, easing at both ends; turned to face the way it goes
			const p = (t / 46) % 1, go = p < 0.5, q = go ? p * 2 : (1 - p) * 2, e = q * q * (3 - 2 * q);
			boat.position.set(40 + 390 * e, 866 + 2.5 * Math.sin(t * 1.6));
			boat.scale.set((go ? 1 : -1) * 0.42, 0.42); boat.rotation = 0.025 * Math.sin(t * 1.3);
		}
		for (const s of tulips) {
			// rooted at the bottom: lean (skew) with a quicker flutter on top, more during a big win
			s.s.skew.x = (Math.sin(t * s.speed + s.phase) * s.amp + Math.sin(t * s.speed * 2.6 + s.phase) * s.amp * 0.3) * burst;
		}
		// free game
		{
			const every = 24, dur = 13, into = (t + 5) % every, p = into / dur;
			fgBoat.visible = !reduced && into < dur;
			fgBoat.position.set(-60 + 290 * p, 634 + 1.2 * Math.sin(t * 1.8));
		}
		for (const b of beams) {
			b.s.alpha = b.a * (0.72 + 0.28 * Math.sin(t * 0.31 + b.phase)) * (1 + 0.3 * (burst - 1));
			b.s.x = b.x + Math.sin(t * 0.09 + b.phase) * 18;
		}
		for (const m of motes) {
			const climb = (t * m.rise) % 220, wrap = climb / 220;
			m.s.position.set(m.x + Math.sin(t * 0.4 + m.phase) * 18, m.y - climb);
			m.s.scale.set(m.size * (0.85 + 0.15 * Math.sin(t * 2.1 + m.phase)) / SMOKE_SIZE);
			m.s.alpha = m.a * (0.55 + 0.45 * Math.sin(t * 1.2 + m.phase * 2)) * Math.min(1, wrap / 0.15, (1 - wrap) / 0.15);
		}
		paper.skew.x = 0.025 * Math.sin(t * 1.1) * burst;
		paper.scale.set(pk * (1 + 0.012 * Math.sin(t * 1.7 + 0.6)), pk * (1 - 0.018 * (0.5 + 0.5 * Math.sin(t * 1.1 + 1.2)) * burst));
	}
	function setBounds(width: number, height: number) {
		const scale = Math.max(width / BACKGROUND_SIZE.width, height / BACKGROUND_SIZE.height);
		root.scale.set(scale); root.position.set((width - BACKGROUND_SIZE.width * scale) / 2, (height - BACKGROUND_SIZE.height * scale) / 2);
		update(0);
	}
	update(0);
	return {
		root, update, setBounds,
		setNight(value: boolean) { target = value ? 1 : 0; },
		setReducedMotion(value: boolean) { reduced = value; update(0); },
		/** big win: the tulips and the drawing sway harder and the light swells for a moment */
		burstProps() { if (disposed || reduced || burstAge < 2) return false; burstAge = 0; update(0); return true; },
		snapshot() { return { elapsed, nightness, burstAge, reduced }; },
		destroy() { if (disposed) return; disposed = true; root.destroy({ children: true }); },
	};
}
