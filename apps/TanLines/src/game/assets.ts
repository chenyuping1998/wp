import assetsHud from './assetsHud';
import assetsScene from './assetsScene';
import { barKitAssets } from './barKit';

// The asset registry. Every entry here is Wild Alchemy's own art; the
// inherited Hard Time keys (prison backdrops, plates, icons, win banners,
// splash titles, searchlight beam, the prisoner / warden cast and its Spine
// rigs) were removed on 2026-11-11 together with their files, after checking
// each key had no reader. HUD / bet-bar / big-win art lives in assetsHud.ts,
// backdrops, frames, logo and transition in assetsScene.ts.
//
// The `hm*` symbol keys keep their old names on purpose: the art behind them
// is this game's (sprites/wildAlchemy/symbols), and constants.ts, the pay
// table and the buy card all address the symbols by these keys.
export default {
	// A blank, non-paying card. Only reference-book replays use it: the reference
	// game's `B` symbol belonged to a card-flip bonus this game does not have.
	waBlank: {
		type: 'sprite',
		src: new URL('../../assets/sprites/wildAlchemy/blank.png', import.meta.url).href,
		preload: true,
	},
	// soft-falloff FX textures — every particle in the game is one of these,
	// tinted and drawn additively
	fxGlow: {
		type: 'sprite',
		src: new URL('../../assets/sprites/tanLines/fx/fx_glow.png', import.meta.url).href,
		preload: true,
	},
	fxStar: {
		type: 'sprite',
		src: new URL('../../assets/sprites/tanLines/fx/fx_star.png', import.meta.url).href,
		preload: true,
	},
	fxStreak: {
		type: 'sprite',
		src: new URL('../../assets/sprites/tanLines/fx/fx_streak.png', import.meta.url).href,
		preload: true,
	},
	fxVignette: {
		type: 'sprite',
		src: new URL('../../assets/sprites/tanLines/fx/fx_vignette.png', import.meta.url).href,
		preload: true,
	},
	// WILD conversion (art/game-ready-1110 keyed fx picks: mist a, seal b,
	// success ring a): the fog patch over each person, the failure seal, the
	// gold flame ring round a new WILD
	fxMist: {
		type: 'sprite',
		src: new URL('../../assets/sprites/tanLines/fx/fx_mist.png', import.meta.url).href,
		preload: true,
	},
	// a plain sand puff (the top of fx_mist, ball-free, fading into the ground): the big-win players' frame swaps and
	// the ball's landing (BigWinFx)
	fxSandPuff: {
		type: 'sprite',
		src: new URL('../../assets/sprites/tanLines/fx/fx_sand_puff.png', import.meta.url).href,
		preload: true,
	},
	fxSeal: {
		type: 'sprite',
		src: new URL('../../assets/sprites/tanLines/fx/fx_seal.png', import.meta.url).href,
		preload: true,
	},
	fxSuccessRing: {
		type: 'sprite',
		src: new URL('../../assets/sprites/tanLines/fx/fx_success_ring.png', import.meta.url).href,
		preload: true,
	},
	// ── symbols (sprites/wildAlchemy/symbols) ───────────────────────────────
	hmH1: {
		type: 'sprite',
		src: new URL('../../assets/sprites/tanLines/symbols/h1.png', import.meta.url).href,
		preload: true,
	},
	hmH2: {
		type: 'sprite',
		src: new URL('../../assets/sprites/tanLines/symbols/h2.png', import.meta.url).href,
		preload: true,
	},
	hmH3: {
		type: 'sprite',
		src: new URL('../../assets/sprites/tanLines/symbols/h3.png', import.meta.url).href,
		preload: true,
	},
	hmH4: {
		type: 'sprite',
		src: new URL('../../assets/sprites/tanLines/symbols/h4.png', import.meta.url).href,
		preload: true,
	},
	hmL1: {
		type: 'sprite',
		src: new URL('../../assets/sprites/tanLines/symbols/l1.png', import.meta.url).href,
		preload: true,
	},
	hmL2: {
		type: 'sprite',
		src: new URL('../../assets/sprites/tanLines/symbols/l2.png', import.meta.url).href,
		preload: true,
	},
	hmL3: {
		type: 'sprite',
		src: new URL('../../assets/sprites/tanLines/symbols/l3.png', import.meta.url).href,
		preload: true,
	},
	hmL4: {
		type: 'sprite',
		src: new URL('../../assets/sprites/tanLines/symbols/l4.png', import.meta.url).href,
		preload: true,
	},
	hmW: {
		type: 'sprite',
		src: new URL('../../assets/sprites/tanLines/symbols/w_h1.png', import.meta.url).href,
		preload: true,
	},
	// One WILD card per person: a WILD is always a converted person, and the card
	// is that person as a gilded statue (book cells carry `from`). `hmW` above is
	// the ace's (H1) card and doubles as the generic WILD in the pay table. 12-17 Tan Lines: the gilded cards
	// from batch B2 (art/2026-12-17-batch1/tools/make_wilds.py), word plate repainted taller and WILD baked in Titan One.
	waWH1: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbols/w_h1.png', import.meta.url).href, preload: true },
	waWH2: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbols/w_h2.png', import.meta.url).href, preload: true },
	waWH3: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbols/w_h3.png', import.meta.url).href, preload: true },
	waWH4: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbols/w_h4.png', import.meta.url).href, preload: true },
	// 12-17 (C7): the dark painted card under the bare letters and the Scatter (game/symbolCards.ts), plain and lit
	tlCardLow: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbols/card_low.png', import.meta.url).href, preload: true },
	tlCardLowLit: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbols/card_low_lit.png', import.meta.url).href, preload: true },
	hmS: {
		type: 'sprite',
		src: new URL('../../assets/sprites/tanLines/symbols/s.png', import.meta.url).href,
		preload: true,
	},

	// The cast as Spine 4.3 rigs (spine-motion-kit stand34, Tan Lines 12-16): design/build_game_cast.py
	// packs each figure's drawings into one sheet; frames are tl43ace_* / tl43cap_*.
	// The rigs themselves (castSpine43/<who>/cast.json) are fetched by game/castRig43.ts.
	tlCast43Ace: {
		type: 'sprites',
		src: new URL('../../assets/castSpine43/ace/cast_atlas.json', import.meta.url).href,
		preload: true,
	},
	tlCast43Captain: {
		type: 'sprites',
		src: new URL('../../assets/castSpine43/captain/cast_atlas.json', import.meta.url).href,
		preload: true,
	},

	// Drawn by design/build_coin_sheet.py: a twelve-frame coin spin for the
	// win-coin particles.
	coins: {
		type: 'spriteSheet',
		src: new URL('../../assets/sprites/coin/coin.json', import.meta.url).href,
	},
	sound: {
		type: 'audio',
		src: new URL('../../assets/audio/sounds.json', import.meta.url).href,
		preload: true,
	},
	...assetsHud,
	...assetsScene,
	// the bet bar's kit (Tan Lines 12-17, ported from Fishnet Fatale): keys, files and nine-slice numbers live in game/barKit.ts
	...barKitAssets,
	// symbolFrames:start (new-games/tan-lines/art/2026-12-17-batch1/tools/build_acts_F.py --game)
	tlAct_h1_f2: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/h1_f2.webp', import.meta.url).href, preload: true },
	tlAct_h1_f3: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/h1_f3.webp', import.meta.url).href, preload: true },
	tlAct_h1_f4: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/h1_f4.webp', import.meta.url).href, preload: true },
	tlAct_h1_f5: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/h1_f5.webp', import.meta.url).href, preload: true },
	tlAct_h1_f6: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/h1_f6.webp', import.meta.url).href, preload: true },
	tlAct_h1_f7: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/h1_f7.webp', import.meta.url).href, preload: true },
	tlAct_h2_f2: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/h2_f2.webp', import.meta.url).href, preload: true },
	tlAct_h2_f3: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/h2_f3.webp', import.meta.url).href, preload: true },
	tlAct_h2_f4: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/h2_f4.webp', import.meta.url).href, preload: true },
	tlAct_h2_f5: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/h2_f5.webp', import.meta.url).href, preload: true },
	tlAct_h2_f6: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/h2_f6.webp', import.meta.url).href, preload: true },
	tlAct_h2_f7: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/h2_f7.webp', import.meta.url).href, preload: true },
	tlAct_h3_f2: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/h3_f2.webp', import.meta.url).href, preload: true },
	tlAct_h3_f3: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/h3_f3.webp', import.meta.url).href, preload: true },
	tlAct_h3_f4: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/h3_f4.webp', import.meta.url).href, preload: true },
	tlAct_h3_f5: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/h3_f5.webp', import.meta.url).href, preload: true },
	tlAct_h3_f6: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/h3_f6.webp', import.meta.url).href, preload: true },
	tlAct_h3_f7: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/h3_f7.webp', import.meta.url).href, preload: true },
	tlAct_h4_f2: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/h4_f2.webp', import.meta.url).href, preload: true },
	tlAct_h4_f3: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/h4_f3.webp', import.meta.url).href, preload: true },
	tlAct_h4_f4: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/h4_f4.webp', import.meta.url).href, preload: true },
	tlAct_h4_f5: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/h4_f5.webp', import.meta.url).href, preload: true },
	tlAct_h4_f6: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/h4_f6.webp', import.meta.url).href, preload: true },
	tlAct_h4_f7: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/h4_f7.webp', import.meta.url).href, preload: true },
	tlAct_s_f2: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/s_f2.webp', import.meta.url).href, preload: true },
	tlAct_s_f3: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/s_f3.webp', import.meta.url).href, preload: true },
	tlAct_s_f4: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/s_f4.webp', import.meta.url).href, preload: true },
	tlAct_s_f5: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/s_f5.webp', import.meta.url).href, preload: true },
	tlAct_s_f6: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/s_f6.webp', import.meta.url).href, preload: true },
	tlAct_s_f7: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/s_f7.webp', import.meta.url).href, preload: true },
	tlAct_w_h1_f2: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/w_h1_f2.webp', import.meta.url).href, preload: true },
	tlAct_w_h1_f3: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/w_h1_f3.webp', import.meta.url).href, preload: true },
	tlAct_w_h1_f4: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/w_h1_f4.webp', import.meta.url).href, preload: true },
	tlAct_w_h1_f5: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/w_h1_f5.webp', import.meta.url).href, preload: true },
	tlAct_w_h1_f6: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/w_h1_f6.webp', import.meta.url).href, preload: true },
	tlAct_w_h1_f7: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/w_h1_f7.webp', import.meta.url).href, preload: true },
	tlAct_w_h2_f2: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/w_h2_f2.webp', import.meta.url).href, preload: true },
	tlAct_w_h2_f3: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/w_h2_f3.webp', import.meta.url).href, preload: true },
	tlAct_w_h2_f4: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/w_h2_f4.webp', import.meta.url).href, preload: true },
	tlAct_w_h2_f5: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/w_h2_f5.webp', import.meta.url).href, preload: true },
	tlAct_w_h2_f6: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/w_h2_f6.webp', import.meta.url).href, preload: true },
	tlAct_w_h2_f7: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/w_h2_f7.webp', import.meta.url).href, preload: true },
	tlAct_w_h3_f2: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/w_h3_f2.webp', import.meta.url).href, preload: true },
	tlAct_w_h3_f3: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/w_h3_f3.webp', import.meta.url).href, preload: true },
	tlAct_w_h3_f4: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/w_h3_f4.webp', import.meta.url).href, preload: true },
	tlAct_w_h3_f5: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/w_h3_f5.webp', import.meta.url).href, preload: true },
	tlAct_w_h3_f6: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/w_h3_f6.webp', import.meta.url).href, preload: true },
	tlAct_w_h3_f7: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/w_h3_f7.webp', import.meta.url).href, preload: true },
	tlAct_w_h4_f2: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/w_h4_f2.webp', import.meta.url).href, preload: true },
	tlAct_w_h4_f3: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/w_h4_f3.webp', import.meta.url).href, preload: true },
	tlAct_w_h4_f4: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/w_h4_f4.webp', import.meta.url).href, preload: true },
	tlAct_w_h4_f5: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/w_h4_f5.webp', import.meta.url).href, preload: true },
	tlAct_w_h4_f6: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/w_h4_f6.webp', import.meta.url).href, preload: true },
	tlAct_w_h4_f7: { type: 'sprite', src: new URL('../../assets/sprites/tanLines/symbolFrames/w_h4_f7.webp', import.meta.url).href, preload: true },
	// symbolFrames:end
	// castDrawn:start (export_game.py)
	tld_ace_rest: { type: 'sprite', src: new URL('../../assets/castDrawn/ace/ace_rest.webp', import.meta.url).href, preload: true },
	tld_ace_win01_f2: { type: 'sprite', src: new URL('../../assets/castDrawn/ace/ace-win01_f2.webp', import.meta.url).href, preload: true },
	tld_ace_win01_f3: { type: 'sprite', src: new URL('../../assets/castDrawn/ace/ace-win01_f3.webp', import.meta.url).href, preload: true },
	tld_ace_win01_f4: { type: 'sprite', src: new URL('../../assets/castDrawn/ace/ace-win01_f4.webp', import.meta.url).href, preload: true },
	tld_ace_win01_f5: { type: 'sprite', src: new URL('../../assets/castDrawn/ace/ace-win01_f5.webp', import.meta.url).href, preload: true },
	tld_ace_win01_f6: { type: 'sprite', src: new URL('../../assets/castDrawn/ace/ace-win01_f6.webp', import.meta.url).href, preload: true },
	tld_ace_win01_f7: { type: 'sprite', src: new URL('../../assets/castDrawn/ace/ace-win01_f7.webp', import.meta.url).href, preload: true },
	tld_ace_win01_m_f1_f2: { type: 'sprite', src: new URL('../../assets/castDrawn/ace/ace-win01_m_f1_f2.webp', import.meta.url).href, preload: true },
	tld_ace_win01_m_f2_f3: { type: 'sprite', src: new URL('../../assets/castDrawn/ace/ace-win01_m_f2_f3.webp', import.meta.url).href, preload: true },
	tld_ace_win01_m_f3_f4: { type: 'sprite', src: new URL('../../assets/castDrawn/ace/ace-win01_m_f3_f4.webp', import.meta.url).href, preload: true },
	tld_ace_win01_m_f4_f5: { type: 'sprite', src: new URL('../../assets/castDrawn/ace/ace-win01_m_f4_f5.webp', import.meta.url).href, preload: true },
	tld_ace_win01_m_f5_f6: { type: 'sprite', src: new URL('../../assets/castDrawn/ace/ace-win01_m_f5_f6.webp', import.meta.url).href, preload: true },
	tld_ace_win01_m_f6_f7: { type: 'sprite', src: new URL('../../assets/castDrawn/ace/ace-win01_m_f6_f7.webp', import.meta.url).href, preload: true },
	tld_ace_win01_m_f7_f8: { type: 'sprite', src: new URL('../../assets/castDrawn/ace/ace-win01_m_f7_f8.webp', import.meta.url).href, preload: true },
	// castDrawn:end
} as const;
