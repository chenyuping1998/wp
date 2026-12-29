// Approved-style imagegen art: symbols, background, character, UI and brand.
// Character poses are evaluated by the app-owned Spine 4.3 renderer.
// Paths stay literal: Vite only bundles new URL() with a static string.
import { barKitAssets } from './barKit';

export default {
	// the bet bar's kit (2026-12-09): keys, files and nine-slice numbers live in game/barKit.ts
	...barKitAssets,
	mgHypnoCastAtlas: { type:'sprite', src:new URL('../../assets/sprites/hypnoCast/mg-atlas.png',import.meta.url).href, preload:true },
	mgHypnoAssistantAtlas: { type:'sprite', src:new URL('../../assets/sprites/hypnoCast/fg-atlas.png',import.meta.url).href, preload:true },
	mgLoader: { type:'sprite', src:new URL('../../assets/sprites/hypnoSymbols/s.png',import.meta.url).href, preload:true },
	explosion: {
		type: 'spine',
		src: {
			atlas: new URL('../../assets/spines/symbols3/symbols3.atlas', import.meta.url).href,
			skeleton: new URL('../../assets/spines/symbols3/explosion.json', import.meta.url).href,
			scale: 2,
		},
	},

	// FX textures (12-09: the game's own set, design/art-1209/install/build_fx.py): soft light shapes tinted and
	// added, the painted star, the painted dial cracks, the big-win ray burst and confetti
	fxRayBurst: { type: 'sprite', src: new URL('../../assets/sprites/hypnoFx/ray_burst.png', import.meta.url).href, preload: true },
	fxConfetti1: { type: 'sprite', src: new URL('../../assets/sprites/hypnoFx/confetti_1.png', import.meta.url).href, preload: true },
	fxConfetti2: { type: 'sprite', src: new URL('../../assets/sprites/hypnoFx/confetti_2.png', import.meta.url).href, preload: true },
	fxConfetti3: { type: 'sprite', src: new URL('../../assets/sprites/hypnoFx/confetti_3.png', import.meta.url).href, preload: true },
	fxConfetti4: { type: 'sprite', src: new URL('../../assets/sprites/hypnoFx/confetti_4.png', import.meta.url).href, preload: true },
	fxGlow: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoFx/fx_glow.png', import.meta.url).href,
		preload: true,
	},
	fxStar: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoFx/fx_star.png', import.meta.url).href,
		preload: true,
	},
	fxStreak: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoFx/fx_streak.png', import.meta.url).href,
		preload: true,
	},
	fxVignette: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoFx/fx_vignette.png', import.meta.url).href,
		preload: true,
	},
	fxCrack1: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoFx/fx_crack_1.png', import.meta.url).href,
		preload: true,
	},
	fxCrack2: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoFx/fx_crack_2.png', import.meta.url).href,
		preload: true,
	},
	fxCrack3: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoFx/fx_crack_3.png', import.meta.url).href,
		preload: true,
	},

	// scene
	mgBgBase: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoBackground/bg_base.jpg', import.meta.url).href,
		preload: true,
	},
	mgBgFree: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoBackground/bg_free.jpg', import.meta.url).href,
		preload: true,
	},
	mgBgCloud: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoBackground/bunting.png', import.meta.url).href,
		preload: true,
	},
	// 12-09 overhaul: moving pieces split out of the new backgrounds (design/art-1209/install/build_bg.py)
	mgBgCloud1: { type: 'sprite', src: new URL('../../assets/sprites/hypnoBackground/cloud_1.png', import.meta.url).href, preload: true },
	mgBgCloud2: { type: 'sprite', src: new URL('../../assets/sprites/hypnoBackground/cloud_2.png', import.meta.url).href, preload: true },
	mgBgCloud3: { type: 'sprite', src: new URL('../../assets/sprites/hypnoBackground/cloud_3.png', import.meta.url).href, preload: true },
	mgBgBalloonsFloat: { type: 'sprite', src: new URL('../../assets/sprites/hypnoBackground/balloons_float.png', import.meta.url).href, preload: true },
	mgBgBulbs: { type: 'sprite', src: new URL('../../assets/sprites/hypnoBackground/bulbs.png', import.meta.url).href, preload: true },
	mgBgBeamL: { type: 'sprite', src: new URL('../../assets/sprites/hypnoBackground/beam_l.png', import.meta.url).href, preload: true },
	mgBgBeamR: { type: 'sprite', src: new URL('../../assets/sprites/hypnoBackground/beam_r.png', import.meta.url).href, preload: true },
	mgBgTourist: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoBackground/prop_spiral_sign.png', import.meta.url).href,
		preload: true,
	},
	mgBgIcecream: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoBackground/prop_balloons.png', import.meta.url).href,
		preload: true,
	},

	// the three loading-screen feature cards (MEDUSA_美術需求單 §6)
	mgIntro1: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoIntro/intro_1.png', import.meta.url).href,
		preload: true,
	},
	mgIntro2: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoIntro/intro_2.png', import.meta.url).href,
		preload: true,
	},
	mgIntro3: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoIntro/intro_3.png', import.meta.url).href,
		preload: true,
	},
	mgLogo: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoBrand/logo.png', import.meta.url).href,
		preload: true,
	},

	// bet bar plates and the free-game panels
	mgUiTicker: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoUi/ticker_plate.png', import.meta.url).href,
		preload: true,
	},
	mgUiBuyBonus: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoUi/buybonus_plate.png', import.meta.url).href,
		preload: true,
	},
	mgUiBuyBonusLit: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoUi/buybonus_plate_lit.png', import.meta.url).href,
		preload: true,
	},
	mgUiBarStrip: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoUi/bar_strip.png', import.meta.url).href,
		preload: true,
	},
	mgUiButton: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoUi/button_single.svg', import.meta.url).href,
		preload: true,
	},
	mgUiButtonOn: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoUi/button_single_on.svg', import.meta.url).href,
		preload: true,
	},
	mgTotalPlate: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoUi/total_plate.png', import.meta.url).href,
		preload: true,
	},
	mgTotalPlateMid: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoUi/total_plate_mid.png', import.meta.url).href,
		preload: true,
	},
	mgTotalPlateHigh: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoUi/total_plate_high.png', import.meta.url).href,
		preload: true,
	},
	// 12-09: the painted BASE WIN / MULTIPLIER plaque (game/multiplierReadout.ts READOUT_PLAQUE)
	mgReadoutPlaque: { type: 'sprite', src: new URL('../../assets/sprites/hypnoUi/readout_plaque.png', import.meta.url).href, preload: true },
	// 12-09 overhaul (style frame A): the board frame and the cards under the totems (game/symbolCards.ts)
	mgBoardFrame: { type: 'sprite', src: new URL('../../assets/sprites/hypnoCards/board_frame.png', import.meta.url).href, preload: true },
	mgCardHigh: { type: 'sprite', src: new URL('../../assets/sprites/hypnoCards/card_high.png', import.meta.url).href, preload: true },
	mgCardHighLit: { type: 'sprite', src: new URL('../../assets/sprites/hypnoCards/card_high_lit.png', import.meta.url).href, preload: true },
	mgCardL1: { type: 'sprite', src: new URL('../../assets/sprites/hypnoCards/card_l1.png', import.meta.url).href, preload: true },
	mgCardL2: { type: 'sprite', src: new URL('../../assets/sprites/hypnoCards/card_l2.png', import.meta.url).href, preload: true },
	mgCardL3: { type: 'sprite', src: new URL('../../assets/sprites/hypnoCards/card_l3.png', import.meta.url).href, preload: true },
	mgCardL4: { type: 'sprite', src: new URL('../../assets/sprites/hypnoCards/card_l4.png', import.meta.url).href, preload: true },
	mgCardL1Lit: { type: 'sprite', src: new URL('../../assets/sprites/hypnoCards/card_l1_lit.png', import.meta.url).href, preload: true },
	mgCardL2Lit: { type: 'sprite', src: new URL('../../assets/sprites/hypnoCards/card_l2_lit.png', import.meta.url).href, preload: true },
	mgCardL3Lit: { type: 'sprite', src: new URL('../../assets/sprites/hypnoCards/card_l3_lit.png', import.meta.url).href, preload: true },
	mgCardL4Lit: { type: 'sprite', src: new URL('../../assets/sprites/hypnoCards/card_l4_lit.png', import.meta.url).href, preload: true },
	// card + totem in one picture, for the pay table and the intro card (a cream suit alone vanishes on a pale panel)
	mgTileH1: { type: 'sprite', src: new URL('../../assets/sprites/hypnoCards/tile_h1.png', import.meta.url).href, preload: true },
	mgTileH2: { type: 'sprite', src: new URL('../../assets/sprites/hypnoCards/tile_h2.png', import.meta.url).href, preload: true },
	mgTileH3: { type: 'sprite', src: new URL('../../assets/sprites/hypnoCards/tile_h3.png', import.meta.url).href, preload: true },
	mgTileH4: { type: 'sprite', src: new URL('../../assets/sprites/hypnoCards/tile_h4.png', import.meta.url).href, preload: true },
	mgTileH5: { type: 'sprite', src: new URL('../../assets/sprites/hypnoCards/tile_h5.png', import.meta.url).href, preload: true },
	mgTileL1: { type: 'sprite', src: new URL('../../assets/sprites/hypnoCards/tile_l1.png', import.meta.url).href, preload: true },
	mgTileL2: { type: 'sprite', src: new URL('../../assets/sprites/hypnoCards/tile_l2.png', import.meta.url).href, preload: true },
	mgTileL3: { type: 'sprite', src: new URL('../../assets/sprites/hypnoCards/tile_l3.png', import.meta.url).href, preload: true },
	mgTileL4: { type: 'sprite', src: new URL('../../assets/sprites/hypnoCards/tile_l4.png', import.meta.url).href, preload: true },
	mgTransitionCurtain: { type: 'sprite', src: new URL('../../assets/sprites/hypnoBackground/curtain.png', import.meta.url).href, preload: true },
	mgFsSign: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoUi/fs_sign.png', import.meta.url).href,
	},
	mgFsPanel: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoUi/fs_counter_panel.png', import.meta.url).href,
	},

	// Hypno pocket watches: bronze / silver / gold; retain internal keys for FX compatibility.
	mgOrbGreen: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoWatches/watch-bronze.png', import.meta.url).href,
		preload: true,
	},
	mgOrbPurple: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoWatches/watch-silver.png', import.meta.url).href,
		preload: true,
	},
	mgOrbGold: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoWatches/watch-gold.png', import.meta.url).href,
		preload: true,
	},

	// Five watch tiers drawn on the board, one metal colour per multiplier band
	// (design/watch_art/build_tiers.py): green, blue, violet, crimson, gold.
	watchT1: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoWatches/watch-t1.png', import.meta.url).href,
		preload: true,
	},
	watchT2: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoWatches/watch-t2.png', import.meta.url).href,
		preload: true,
	},
	watchT3: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoWatches/watch-t3.png', import.meta.url).href,
		preload: true,
	},
	watchT4: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoWatches/watch-t4.png', import.meta.url).href,
		preload: true,
	},
	watchT5: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoWatches/watch-t5.png', import.meta.url).href,
		preload: true,
	},

	// win-tier plaques
	mgWinBannerBig: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoWinBanners/big.png', import.meta.url).href,
	},
	mgWinBannerSuperwin: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoWinBanners/superwin.png', import.meta.url).href,
	},
	mgWinBannerMega: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoWinBanners/mega.png', import.meta.url).href,
	},
	mgWinBannerEpic: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoWinBanners/epic.png', import.meta.url).href,
	},
	mgWinBannerMax: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoWinBanners/max.png', import.meta.url).href,
	},

	// symbols — no W: a wild in a pay-anywhere game joins every symbol's count at
	// once, so the maths ships none
	mgS: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoSymbols/s.png', import.meta.url).href,
		preload: true,
	},
	mgH1: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoSymbols/h1.png', import.meta.url).href,
		preload: true,
	},
	mgH2: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoSymbols/h2.png', import.meta.url).href,
		preload: true,
	},
	mgH3: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoSymbols/h3.png', import.meta.url).href,
		preload: true,
	},
	mgH4: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoSymbols/h4.png', import.meta.url).href,
		preload: true,
	},
	mgH5: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoSymbols/h5.png', import.meta.url).href,
		preload: true,
	},
	// hand-drawn frame acts, drawings 2..7 (symbolFrameAct.ts; design/圖騰逐格_20261120/export_game_frames.py).
	// One line each: design/check_symbol_frames.mjs reads them.
	mgH1f2: { type: 'sprite', src: new URL('../../assets/sprites/hypnoSymbols/frames/h1_f2.webp', import.meta.url).href, preload: true },
	mgH1f3: { type: 'sprite', src: new URL('../../assets/sprites/hypnoSymbols/frames/h1_f3.webp', import.meta.url).href, preload: true },
	mgH1f4: { type: 'sprite', src: new URL('../../assets/sprites/hypnoSymbols/frames/h1_f4.webp', import.meta.url).href, preload: true },
	mgH1f5: { type: 'sprite', src: new URL('../../assets/sprites/hypnoSymbols/frames/h1_f5.webp', import.meta.url).href, preload: true },
	mgH1f6: { type: 'sprite', src: new URL('../../assets/sprites/hypnoSymbols/frames/h1_f6.webp', import.meta.url).href, preload: true },
	mgH1f7: { type: 'sprite', src: new URL('../../assets/sprites/hypnoSymbols/frames/h1_f7.webp', import.meta.url).href, preload: true },
	mgH2f2: { type: 'sprite', src: new URL('../../assets/sprites/hypnoSymbols/frames/h2_f2.webp', import.meta.url).href, preload: true },
	mgH2f3: { type: 'sprite', src: new URL('../../assets/sprites/hypnoSymbols/frames/h2_f3.webp', import.meta.url).href, preload: true },
	mgH2f4: { type: 'sprite', src: new URL('../../assets/sprites/hypnoSymbols/frames/h2_f4.webp', import.meta.url).href, preload: true },
	mgH2f5: { type: 'sprite', src: new URL('../../assets/sprites/hypnoSymbols/frames/h2_f5.webp', import.meta.url).href, preload: true },
	mgH2f6: { type: 'sprite', src: new URL('../../assets/sprites/hypnoSymbols/frames/h2_f6.webp', import.meta.url).href, preload: true },
	mgH2f7: { type: 'sprite', src: new URL('../../assets/sprites/hypnoSymbols/frames/h2_f7.webp', import.meta.url).href, preload: true },
	mgH3f2: { type: 'sprite', src: new URL('../../assets/sprites/hypnoSymbols/frames/h3_f2.webp', import.meta.url).href, preload: true },
	mgH3f3: { type: 'sprite', src: new URL('../../assets/sprites/hypnoSymbols/frames/h3_f3.webp', import.meta.url).href, preload: true },
	mgH3f4: { type: 'sprite', src: new URL('../../assets/sprites/hypnoSymbols/frames/h3_f4.webp', import.meta.url).href, preload: true },
	mgH3f5: { type: 'sprite', src: new URL('../../assets/sprites/hypnoSymbols/frames/h3_f5.webp', import.meta.url).href, preload: true },
	mgH3f6: { type: 'sprite', src: new URL('../../assets/sprites/hypnoSymbols/frames/h3_f6.webp', import.meta.url).href, preload: true },
	mgH3f7: { type: 'sprite', src: new URL('../../assets/sprites/hypnoSymbols/frames/h3_f7.webp', import.meta.url).href, preload: true },
	mgH4f2: { type: 'sprite', src: new URL('../../assets/sprites/hypnoSymbols/frames/h4_f2.webp', import.meta.url).href, preload: true },
	mgH4f3: { type: 'sprite', src: new URL('../../assets/sprites/hypnoSymbols/frames/h4_f3.webp', import.meta.url).href, preload: true },
	mgH4f4: { type: 'sprite', src: new URL('../../assets/sprites/hypnoSymbols/frames/h4_f4.webp', import.meta.url).href, preload: true },
	mgH4f5: { type: 'sprite', src: new URL('../../assets/sprites/hypnoSymbols/frames/h4_f5.webp', import.meta.url).href, preload: true },
	mgH4f6: { type: 'sprite', src: new URL('../../assets/sprites/hypnoSymbols/frames/h4_f6.webp', import.meta.url).href, preload: true },
	mgH4f7: { type: 'sprite', src: new URL('../../assets/sprites/hypnoSymbols/frames/h4_f7.webp', import.meta.url).href, preload: true },
	mgH5f2: { type: 'sprite', src: new URL('../../assets/sprites/hypnoSymbols/frames/h5_f2.webp', import.meta.url).href, preload: true },
	mgH5f3: { type: 'sprite', src: new URL('../../assets/sprites/hypnoSymbols/frames/h5_f3.webp', import.meta.url).href, preload: true },
	mgH5f4: { type: 'sprite', src: new URL('../../assets/sprites/hypnoSymbols/frames/h5_f4.webp', import.meta.url).href, preload: true },
	mgH5f5: { type: 'sprite', src: new URL('../../assets/sprites/hypnoSymbols/frames/h5_f5.webp', import.meta.url).href, preload: true },
	mgH5f6: { type: 'sprite', src: new URL('../../assets/sprites/hypnoSymbols/frames/h5_f6.webp', import.meta.url).href, preload: true },
	mgH5f7: { type: 'sprite', src: new URL('../../assets/sprites/hypnoSymbols/frames/h5_f7.webp', import.meta.url).href, preload: true },
	mgSf2: { type: 'sprite', src: new URL('../../assets/sprites/hypnoSymbols/frames/s_f2.webp', import.meta.url).href, preload: true },
	mgSf3: { type: 'sprite', src: new URL('../../assets/sprites/hypnoSymbols/frames/s_f3.webp', import.meta.url).href, preload: true },
	mgSf4: { type: 'sprite', src: new URL('../../assets/sprites/hypnoSymbols/frames/s_f4.webp', import.meta.url).href, preload: true },
	mgSf5: { type: 'sprite', src: new URL('../../assets/sprites/hypnoSymbols/frames/s_f5.webp', import.meta.url).href, preload: true },
	mgSf6: { type: 'sprite', src: new URL('../../assets/sprites/hypnoSymbols/frames/s_f6.webp', import.meta.url).href, preload: true },
	mgSf7: { type: 'sprite', src: new URL('../../assets/sprites/hypnoSymbols/frames/s_f7.webp', import.meta.url).href, preload: true },
	mgL1: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoSymbols/l1.png', import.meta.url).href,
		preload: true,
	},
	mgL2: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoSymbols/l2.png', import.meta.url).href,
		preload: true,
	},
	mgL3: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoSymbols/l3.png', import.meta.url).href,
		preload: true,
	},
	mgL4: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hypnoSymbols/l4.png', import.meta.url).href,
		preload: true,
	},


	anticipation: {
		type: 'spine',
		src: {
			atlas: new URL('../../assets/spines/anticipation/anticipation.atlas', import.meta.url).href,
			skeleton: new URL('../../assets/spines/anticipation/anticipation.json', import.meta.url).href,
			scale: 2,
		},
	},
	reelhouse: {
		type: 'spine',
		src: {
			atlas: new URL('../../assets/spines/reelhouse/reelhouse_glow.atlas', import.meta.url).href,
			skeleton: new URL('../../assets/spines/reelhouse/reelhouse_glow.json', import.meta.url).href,
			scale: 2,
		},
	},
} as const;
