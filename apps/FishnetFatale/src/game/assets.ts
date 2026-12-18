// Approved-style imagegen art: symbols, background, character, UI and brand.
// Character poses are evaluated by the app-owned Spine 4.3 renderer.
// Paths stay literal: Vite only bundles new URL() with a static string.
import { barKitAssets } from './barKit';

export default {
	// the bet bar's kit (Fishnet 12-13, ported from Hypno 12-09): keys, files and nine-slice numbers live in game/barKit.ts
	...barKitAssets,
	// Dragon Tide: r12 cast, H1-H4 v3, backdrops v2, and the gen-order-1109 delivery
	// (UI, panels, pearls, L1-L5, S, banners, cards, backdrop props) cut and registered by
	// design/art1109/build_final_art.py into dragonArt/ + dragonSymbols/.
	// r11 cast, packed by design/cast_dragon/build_runtime.py (one 2048 page each)
	dragonKingAtlas: { type:'sprite', src:new URL('../../assets/sprites/dragonCast/mg-atlas.png',import.meta.url).href, preload:true },
	dragonPrincessAtlas: { type:'sprite', src:new URL('../../assets/sprites/dragonCast/fg-atlas.png',import.meta.url).href, preload:true },
	mgLoader: { type:'sprite', src:new URL('../../assets/sprites/dragonArt/loader.webp',import.meta.url).href, preload:true },
	explosion: {
		type: 'spine',
		src: {
			atlas: new URL('../../assets/spines/symbols3/symbols3.atlas', import.meta.url).href,
			skeleton: new URL('../../assets/spines/symbols3/explosion.json', import.meta.url).href,
			scale: 2,
		},
	},

	// soft FX textures — every particle in the game is one of these, tinted and
	// usually drawn additively
	fxGlow: {
		type: 'sprite',
		src: new URL('../../assets/sprites/medusaFx/fx_glow.png', import.meta.url).href,
		preload: true,
	},
	fxStar: {
		type: 'sprite',
		src: new URL('../../assets/sprites/medusaFx/fx_star.png', import.meta.url).href,
		preload: true,
	},
	fxStreak: {
		type: 'sprite',
		src: new URL('../../assets/sprites/medusaFx/fx_streak.png', import.meta.url).href,
		preload: true,
	},
	fxVignette: {
		type: 'sprite',
		src: new URL('../../assets/sprites/medusaFx/fx_vignette.png', import.meta.url).href,
		preload: true,
	},
	fxCrack1: {
		type: 'sprite',
		src: new URL('../../assets/sprites/medusaFx/fx_crack_1.png', import.meta.url).href,
		preload: true,
	},
	fxCrack2: {
		type: 'sprite',
		src: new URL('../../assets/sprites/medusaFx/fx_crack_2.png', import.meta.url).href,
		preload: true,
	},
	fxCrack3: {
		type: 'sprite',
		src: new URL('../../assets/sprites/medusaFx/fx_crack_3.png', import.meta.url).href,
		preload: true,
	},

	// tumble splash: eight frames, 256 px each (GoldBurst)
	mgBurstSheet: { type: 'sprite', src: new URL('../../assets/sprites/dragonArt/burst_sheet.webp', import.meta.url).href, preload: true },
	// the tumble's landing glint (ImpactDust.svelte): one painted chrome sparkle from the burst pieces (12-13)
	fnGlint: { type: 'sprite', src: new URL('../../assets/sprites/dragonArt/glint.webp', import.meta.url).href, preload: true },
	// backdrop props (Fishnet Fatale, design/fishnet/build_fishnet_art.py backgrounds), moved by backgroundScene: all
	// left of x 1500 (the cast strip)
	bgMgChandelier: { type: 'sprite', src: new URL('../../assets/sprites/dragonArt/bg/mg_chandelier.webp', import.meta.url).href, preload: true },
	bgMgStarSign: { type: 'sprite', src: new URL('../../assets/sprites/dragonArt/bg/mg_star_sign.webp', import.meta.url).href, preload: true },
	bgMgArrow: { type: 'sprite', src: new URL('../../assets/sprites/dragonArt/bg/mg_arrow.webp', import.meta.url).href, preload: true },
	bgMgStar: { type: 'sprite', src: new URL('../../assets/sprites/dragonArt/bg/mg_star.webp', import.meta.url).href, preload: true },
	bgMgBeam: { type: 'sprite', src: new URL('../../assets/sprites/dragonArt/bg/mg_beam.webp', import.meta.url).href, preload: true },
	bgFgChandelier: { type: 'sprite', src: new URL('../../assets/sprites/dragonArt/bg/fg_chandelier.webp', import.meta.url).href, preload: true },
	bgFgStarSign: { type: 'sprite', src: new URL('../../assets/sprites/dragonArt/bg/fg_star_sign.webp', import.meta.url).href, preload: true },
	bgFgMoon: { type: 'sprite', src: new URL('../../assets/sprites/dragonArt/bg/fg_moon.webp', import.meta.url).href, preload: true },
	bgFgCocktail: { type: 'sprite', src: new URL('../../assets/sprites/dragonArt/bg/fg_cocktail.webp', import.meta.url).href, preload: true },

	// scene
	mgBgBase: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonBackground/bg_base.jpg', import.meta.url).href,
		preload: true,
	},
	mgBgFree: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonBackground/bg_free.jpg', import.meta.url).href,
		preload: true,
	},

	// full-screen big win (11-18): one painted scene per tier (design/bigwin_fullscreen/build_scenes.py,
	// art order 2026-11-18-bigwin-scenes) + the calendar stone turning behind title and amount
	bigWinSceneBig: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonArt/bigwin/scene_big.jpg', import.meta.url).href,
		preload: true,
	},
	bigWinSceneSuper: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonArt/bigwin/scene_super.jpg', import.meta.url).href,
		preload: true,
	},
	bigWinSceneMega: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonArt/bigwin/scene_mega.jpg', import.meta.url).href,
		preload: true,
	},
	bigWinSceneEpic: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonArt/bigwin/scene_epic.jpg', import.meta.url).href,
		preload: true,
	},
	bigWinSceneMax: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonArt/bigwin/scene_max.jpg', import.meta.url).href,
		preload: true,
	},
	// the coin shower's stone (the bare flower glyph; the L1 symbol is a framed tile since 11-19)
	bigWinCoin: { type: 'sprite', src: new URL('../../assets/sprites/dragonArt/bigwin/coin.webp', import.meta.url).href, preload: true },
	// painted board wells (art 2026-11-18-low-frames-board), drawn under the symbols by boardFrameScene
	boardWellMg: { type: 'sprite', src: new URL('../../assets/sprites/dragonArt/well_mg.jpg', import.meta.url).href, preload: true },
	boardWellFg: { type: 'sprite', src: new URL('../../assets/sprites/dragonArt/well_fg.jpg', import.meta.url).href, preload: true },
	bigWinSunwheel: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonArt/bigwin/sunwheel.webp', import.meta.url).href,
		preload: true,
	},

	// the three loading-screen feature cards (MEDUSA_美術需求單 §6)
	mgIntro1: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonArt/intro_1.jpg', import.meta.url).href,
		preload: true,
	},
	mgIntro2: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonArt/intro_2.jpg', import.meta.url).href,
		preload: true,
	},
	mgIntro3: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonArt/intro_3.jpg', import.meta.url).href,
		preload: true,
	},
	mgLogo: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonArt/logo.webp', import.meta.url).href,
		preload: true,
	},

	// bet bar plates and the free-game panels
	mgUiTicker: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonArt/ticker.webp', import.meta.url).href,
		preload: true,
	},
	// 12-13 self-check: these five still preloaded Delft's paintings (tulip sack, blue/gold discs, Delft strip) that
	// nothing draws: MummyBar draws the kit itself. uiTheme's default-layout slots keep the keys, now on this
	// game's kit parts and not preloaded, so nothing downloads them.
	mgUiBuyBonus: {
		type: 'sprite',
		src: new URL('../../assets/sprites/fishnetUi/bar_kit/buy_tag.webp', import.meta.url).href,
	},
	mgUiBuyBonusLit: {
		type: 'sprite',
		src: new URL('../../assets/sprites/fishnetUi/bar_kit/buy_tag_lit.webp', import.meta.url).href,
	},
	mgUiBarStrip: {
		type: 'sprite',
		src: new URL('../../assets/sprites/fishnetUi/bar_kit/console.webp', import.meta.url).href,
	},
	mgUiButton: {
		type: 'sprite',
		src: new URL('../../assets/sprites/fishnetUi/bar_kit/round.webp', import.meta.url).href,
	},
	mgUiButtonOn: {
		type: 'sprite',
		src: new URL('../../assets/sprites/fishnetUi/bar_kit/round_on.webp', import.meta.url).href,
	},
	mgTotalPlate1: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonArt/total_1.webp', import.meta.url).href,
		preload: true,
	},
	mgTotalPlate2: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonArt/total_2.webp', import.meta.url).href,
		preload: true,
	},
	mgTotalPlate3: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonArt/total_3.webp', import.meta.url).href,
		preload: true,
	},
	mgTotalPlate4: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonArt/total_4.webp', import.meta.url).href,
		preload: true,
	},
	// board frames, nine-sliced round the 6x5 board (boardFrameScene)
	mgFrameMg: { type: 'sprite', src: new URL('../../assets/sprites/dragonArt/frame_mg.webp', import.meta.url).href, preload: true },
	mgFrameFg: { type: 'sprite', src: new URL('../../assets/sprites/dragonArt/frame_fg.webp', import.meta.url).href, preload: true },
	// the whirlpool gates the transitions open (TransitionAnimation)
	mgPortalIn: { type: 'sprite', src: new URL('../../assets/sprites/dragonArt/portal_in.webp', import.meta.url).href, preload: true },
	mgPortalOut: { type: 'sprite', src: new URL('../../assets/sprites/dragonArt/portal_out.webp', import.meta.url).href },
	mgFsSign: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonArt/fs_intro.webp', import.meta.url).href,
	},
	mgFsSignOut: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonArt/fs_outro.webp', import.meta.url).href,
	},
	// the delivered gold win frame (gen-order-1109 win-frame.png, hairline thickened for cell size)
	winFrameArt: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonArt/win_frame.webp', import.meta.url).href,
		preload: true,
	},
	mgFsPanel: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonArt/fs_counter.webp', import.meta.url).href,
	},

	// dragon pearls: internal keys kept from the template's orb FX
	mgOrbGreen: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonArt/pearl_t1.webp', import.meta.url).href,
		preload: true,
	},
	mgOrbPurple: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonArt/pearl_blank.webp', import.meta.url).href,
		preload: true,
	},
	mgOrbGold: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonArt/pearl_t5.webp', import.meta.url).href,
		preload: true,
	},

	// Delft Tulips: a landing bulb blooms (batch 2 B, design/delft/build_delft_art.py bloom): shoot, then bud per tier
	bloomT1F2: { type: 'sprite', src: new URL('../../assets/sprites/dragonArt/bloom/t1_f2.webp', import.meta.url).href, preload: true },
	bloomT1F3: { type: 'sprite', src: new URL('../../assets/sprites/dragonArt/bloom/t1_f3.webp', import.meta.url).href, preload: true },
	bloomT2F2: { type: 'sprite', src: new URL('../../assets/sprites/dragonArt/bloom/t2_f2.webp', import.meta.url).href, preload: true },
	bloomT2F3: { type: 'sprite', src: new URL('../../assets/sprites/dragonArt/bloom/t2_f3.webp', import.meta.url).href, preload: true },
	bloomT3F2: { type: 'sprite', src: new URL('../../assets/sprites/dragonArt/bloom/t3_f2.webp', import.meta.url).href, preload: true },
	bloomT3F3: { type: 'sprite', src: new URL('../../assets/sprites/dragonArt/bloom/t3_f3.webp', import.meta.url).href, preload: true },
	bloomT4F2: { type: 'sprite', src: new URL('../../assets/sprites/dragonArt/bloom/t4_f2.webp', import.meta.url).href, preload: true },
	bloomT4F3: { type: 'sprite', src: new URL('../../assets/sprites/dragonArt/bloom/t4_f3.webp', import.meta.url).href, preload: true },
	bloomT5F2: { type: 'sprite', src: new URL('../../assets/sprites/dragonArt/bloom/t5_f2.webp', import.meta.url).href, preload: true },
	bloomT5F3: { type: 'sprite', src: new URL('../../assets/sprites/dragonArt/bloom/t5_f3.webp', import.meta.url).href, preload: true },

	// Five pearl tiers, one colour per multiplier band: jade, blue, violet, crimson, prism.
	watchT1: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonArt/pearl_t1.webp', import.meta.url).href,
		preload: true,
	},
	watchT2: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonArt/pearl_t2.webp', import.meta.url).href,
		preload: true,
	},
	watchT3: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonArt/pearl_t3.webp', import.meta.url).href,
		preload: true,
	},
	watchT4: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonArt/pearl_t4.webp', import.meta.url).href,
		preload: true,
	},
	watchT5: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonArt/pearl_t5.webp', import.meta.url).href,
		preload: true,
	},

	// win-tier plaques
	mgWinBannerBig: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonArt/banner_big.webp', import.meta.url).href,
	},
	mgWinBannerSuperwin: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonArt/banner_superwin.webp', import.meta.url).href,
	},
	mgWinBannerMega: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonArt/banner_mega.webp', import.meta.url).href,
	},
	mgWinBannerEpic: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonArt/banner_epic.webp', import.meta.url).href,
	},
	mgWinBannerMax: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonArt/banner_max.webp', import.meta.url).href,
	},

	// symbols — no W: a wild in a pay-anywhere game joins every symbol's count at
	// once, so the maths ships none
	mgS: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/s.png', import.meta.url).href,
		preload: true,
	},
	mgSOpen: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/s_open.png', import.meta.url).href,
		preload: true,
	},
	// 12-15 (house-rules C7): the painted cards under the symbols (symbolCards.ts), plain and lit (a winner);
	// art/2026-12-15-board-c7/tools/build_cards.py.
	fnCardH1: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/cards/card_h1.png', import.meta.url).href,
		preload: true,
	},
	fnCardH1Lit: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/cards/card_h1_lit.png', import.meta.url).href,
		preload: true,
	},
	fnCardH2: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/cards/card_h2.png', import.meta.url).href,
		preload: true,
	},
	fnCardH2Lit: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/cards/card_h2_lit.png', import.meta.url).href,
		preload: true,
	},
	fnCardH3: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/cards/card_h3.png', import.meta.url).href,
		preload: true,
	},
	fnCardH3Lit: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/cards/card_h3_lit.png', import.meta.url).href,
		preload: true,
	},
	fnCardH4: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/cards/card_h4.png', import.meta.url).href,
		preload: true,
	},
	fnCardH4Lit: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/cards/card_h4_lit.png', import.meta.url).href,
		preload: true,
	},
	fnCardLow: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/cards/card_low.png', import.meta.url).href,
		preload: true,
	},
	fnCardLowLit: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/cards/card_low_lit.png', import.meta.url).href,
		preload: true,
	},
	mgH1: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/h1.png', import.meta.url).href,
		preload: true,
	},
	mgH2: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/h2.png', import.meta.url).href,
		preload: true,
	},
	mgH3: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/h3.png', import.meta.url).href,
		preload: true,
	},
	mgH4: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/h4.png', import.meta.url).href,
		preload: true,
	},
	// Frame acts (house rule C1b, 2026-11-19): drawings 2..7 of the eight-drawing act of each premium and the
	// neon-star Scatter; drawings 1 and 8 are the files above. Whole tiles with the shipped files' exact geometry,
	// lossless (lossy WebP shifted the carved frame's colours at the swap). Built by
	// new-games/fishnet-fatale/art/2026-12-13-batch1/tools/build_acts.py --game; played by game/symbolFrameAct.ts.
	mgH1f2: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/frames/h1_f2.webp', import.meta.url).href,
		preload: true,
	},
	mgH1f3: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/frames/h1_f3.webp', import.meta.url).href,
		preload: true,
	},
	mgH1f4: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/frames/h1_f4.webp', import.meta.url).href,
		preload: true,
	},
	mgH1f5: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/frames/h1_f5.webp', import.meta.url).href,
		preload: true,
	},
	mgH1f6: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/frames/h1_f6.webp', import.meta.url).href,
		preload: true,
	},
	mgH1f7: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/frames/h1_f7.webp', import.meta.url).href,
		preload: true,
	},
	mgH2f2: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/frames/h2_f2.webp', import.meta.url).href,
		preload: true,
	},
	mgH2f3: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/frames/h2_f3.webp', import.meta.url).href,
		preload: true,
	},
	mgH2f4: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/frames/h2_f4.webp', import.meta.url).href,
		preload: true,
	},
	mgH2f5: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/frames/h2_f5.webp', import.meta.url).href,
		preload: true,
	},
	mgH2f6: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/frames/h2_f6.webp', import.meta.url).href,
		preload: true,
	},
	mgH2f7: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/frames/h2_f7.webp', import.meta.url).href,
		preload: true,
	},
	mgH3f2: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/frames/h3_f2.webp', import.meta.url).href,
		preload: true,
	},
	mgH3f3: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/frames/h3_f3.webp', import.meta.url).href,
		preload: true,
	},
	mgH3f4: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/frames/h3_f4.webp', import.meta.url).href,
		preload: true,
	},
	mgH3f5: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/frames/h3_f5.webp', import.meta.url).href,
		preload: true,
	},
	mgH3f6: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/frames/h3_f6.webp', import.meta.url).href,
		preload: true,
	},
	mgH3f7: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/frames/h3_f7.webp', import.meta.url).href,
		preload: true,
	},
	mgH4f2: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/frames/h4_f2.webp', import.meta.url).href,
		preload: true,
	},
	mgH4f3: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/frames/h4_f3.webp', import.meta.url).href,
		preload: true,
	},
	mgH4f4: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/frames/h4_f4.webp', import.meta.url).href,
		preload: true,
	},
	mgH4f5: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/frames/h4_f5.webp', import.meta.url).href,
		preload: true,
	},
	mgH4f6: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/frames/h4_f6.webp', import.meta.url).href,
		preload: true,
	},
	mgH4f7: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/frames/h4_f7.webp', import.meta.url).href,
		preload: true,
	},
	mgSf2: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/frames/s_f2.webp', import.meta.url).href,
		preload: true,
	},
	mgSf3: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/frames/s_f3.webp', import.meta.url).href,
		preload: true,
	},
	mgSf4: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/frames/s_f4.webp', import.meta.url).href,
		preload: true,
	},
	mgSf5: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/frames/s_f5.webp', import.meta.url).href,
		preload: true,
	},
	mgSf6: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/frames/s_f6.webp', import.meta.url).href,
		preload: true,
	},
	mgSf7: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/frames/s_f7.webp', import.meta.url).href,
		preload: true,
	},
	mgL1: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/l1.png', import.meta.url).href,
		preload: true,
	},
	mgL2: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/l2.png', import.meta.url).href,
		preload: true,
	},
	mgL3: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/l3.png', import.meta.url).href,
		preload: true,
	},
	mgL4: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/l4.png', import.meta.url).href,
		preload: true,
	},
	mgL5: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonSymbols/l5.png', import.meta.url).href,
		preload: true,
	},

	// bet-bar button icons in place of the template's text/emoji glyphs
	mgIconMenu: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonArt/icons/menu.webp', import.meta.url).href,
		preload: true,
	},
	mgIconMenuExit: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonArt/icons/menuExit.webp', import.meta.url).href,
		preload: true,
	},
	mgIconSettings: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonArt/icons/settings.webp', import.meta.url).href,
		preload: true,
	},
	mgIconInfo: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonArt/icons/info.webp', import.meta.url).href,
		preload: true,
	},
	mgIconPayTable: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonArt/icons/payTable.webp', import.meta.url).href,
		preload: true,
	},
	mgIconSoundOn: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonArt/icons/soundOn.webp', import.meta.url).href,
		preload: true,
	},
	mgIconSoundOff: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonArt/icons/soundOff.webp', import.meta.url).href,
		preload: true,
	},
	mgIconIncrease: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonArt/icons/increase.webp', import.meta.url).href,
		preload: true,
	},
	mgIconDecrease: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonArt/icons/decrease.webp', import.meta.url).href,
		preload: true,
	},
	mgIconAutoSpin: {
		type: 'sprite',
		src: new URL('../../assets/sprites/dragonArt/icons/autoSpin.webp', import.meta.url).href,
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
	// castDrawn:start (export_game.py)
	ffd_headliner_cast_c18_1: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-cast_c18_1.webp', import.meta.url).href, preload: true },
	ffd_headliner_cast_f2: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-cast_f2.webp', import.meta.url).href, preload: true },
	ffd_headliner_cast_f5: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-cast_f5.webp', import.meta.url).href, preload: true },
	ffd_headliner_cast_f7: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-cast_f7.webp', import.meta.url).href, preload: true },
	ffd_headliner_cast_k18_3: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-cast_k18_3.webp', import.meta.url).href, preload: true },
	ffd_headliner_cast_k18_4: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-cast_k18_4.webp', import.meta.url).href, preload: true },
	ffd_headliner_cast_m_f1_f2: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-cast_m_f1_f2.webp', import.meta.url).href, preload: true },
	ffd_headliner_cast_m_f2_f3: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-cast_m_f2_f3.webp', import.meta.url).href, preload: true },
	ffd_headliner_cast_m_f4_f5: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-cast_m_f4_f5.webp', import.meta.url).href, preload: true },
	ffd_headliner_cast_m_f7_f8: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-cast_m_f7_f8.webp', import.meta.url).href, preload: true },
	ffd_headliner_cast_n18_1: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-cast_n18_1.webp', import.meta.url).href, preload: true },
	ffd_headliner_cast_n18_2: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-cast_n18_2.webp', import.meta.url).href, preload: true },
	ffd_headliner_cast_n18_3: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-cast_n18_3.webp', import.meta.url).href, preload: true },
	ffd_headliner_fs_f10: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-fs_f10.webp', import.meta.url).href, preload: true },
	ffd_headliner_fs_f11: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-fs_f11.webp', import.meta.url).href, preload: true },
	ffd_headliner_fs_f2: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-fs_f2.webp', import.meta.url).href, preload: true },
	ffd_headliner_fs_f3: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-fs_f3.webp', import.meta.url).href, preload: true },
	ffd_headliner_fs_f4: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-fs_f4.webp', import.meta.url).href, preload: true },
	ffd_headliner_fs_f5: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-fs_f5.webp', import.meta.url).href, preload: true },
	ffd_headliner_fs_f6: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-fs_f6.webp', import.meta.url).href, preload: true },
	ffd_headliner_fs_f7: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-fs_f7.webp', import.meta.url).href, preload: true },
	ffd_headliner_fs_f8: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-fs_f8.webp', import.meta.url).href, preload: true },
	ffd_headliner_fs_f9: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-fs_f9.webp', import.meta.url).href, preload: true },
	ffd_headliner_fs_m_f10_f11: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-fs_m_f10_f11.webp', import.meta.url).href, preload: true },
	ffd_headliner_fs_m_f11_f12: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-fs_m_f11_f12.webp', import.meta.url).href, preload: true },
	ffd_headliner_fs_m_f1_f2: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-fs_m_f1_f2.webp', import.meta.url).href, preload: true },
	ffd_headliner_fs_m_f2_f3: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-fs_m_f2_f3.webp', import.meta.url).href, preload: true },
	ffd_headliner_fs_m_f3_f4: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-fs_m_f3_f4.webp', import.meta.url).href, preload: true },
	ffd_headliner_fs_m_f4_f5: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-fs_m_f4_f5.webp', import.meta.url).href, preload: true },
	ffd_headliner_fs_m_f5_f6: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-fs_m_f5_f6.webp', import.meta.url).href, preload: true },
	ffd_headliner_fs_m_f6_f7: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-fs_m_f6_f7.webp', import.meta.url).href, preload: true },
	ffd_headliner_fs_m_f7_f8: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-fs_m_f7_f8.webp', import.meta.url).href, preload: true },
	ffd_headliner_fs_m_f8_f9: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-fs_m_f8_f9.webp', import.meta.url).href, preload: true },
	ffd_headliner_fs_m_f9_f10: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-fs_m_f9_f10.webp', import.meta.url).href, preload: true },
	ffd_headliner_fs_q_f10__m_f10_f11: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-fs_q_f10__m_f10_f11.webp', import.meta.url).href, preload: true },
	ffd_headliner_fs_q_f11__m_f11_f12: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-fs_q_f11__m_f11_f12.webp', import.meta.url).href, preload: true },
	ffd_headliner_fs_q_f4__m_f4_f5: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-fs_q_f4__m_f4_f5.webp', import.meta.url).href, preload: true },
	ffd_headliner_fs_q_f5__m_f5_f6: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-fs_q_f5__m_f5_f6.webp', import.meta.url).href, preload: true },
	ffd_headliner_fs_q_f6__m_f6_f7: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-fs_q_f6__m_f6_f7.webp', import.meta.url).href, preload: true },
	ffd_headliner_fs_q_f7__m_f7_f8: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-fs_q_f7__m_f7_f8.webp', import.meta.url).href, preload: true },
	ffd_headliner_fs_q_f8__m_f8_f9: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-fs_q_f8__m_f8_f9.webp', import.meta.url).href, preload: true },
	ffd_headliner_fs_q_f9__m_f9_f10: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-fs_q_f9__m_f9_f10.webp', import.meta.url).href, preload: true },
	ffd_headliner_fs_q_m_f10_f11__f11: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-fs_q_m_f10_f11__f11.webp', import.meta.url).href, preload: true },
	ffd_headliner_fs_q_m_f11_f12__rest: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-fs_q_m_f11_f12__rest.webp', import.meta.url).href, preload: true },
	ffd_headliner_fs_q_m_f4_f5__f5: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-fs_q_m_f4_f5__f5.webp', import.meta.url).href, preload: true },
	ffd_headliner_fs_q_m_f5_f6__f6: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-fs_q_m_f5_f6__f6.webp', import.meta.url).href, preload: true },
	ffd_headliner_fs_q_m_f6_f7__f7: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-fs_q_m_f6_f7__f7.webp', import.meta.url).href, preload: true },
	ffd_headliner_fs_q_m_f7_f8__f8: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-fs_q_m_f7_f8__f8.webp', import.meta.url).href, preload: true },
	ffd_headliner_fs_q_m_f8_f9__f9: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-fs_q_m_f8_f9__f9.webp', import.meta.url).href, preload: true },
	ffd_headliner_fs_q_m_f9_f10__f10: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-fs_q_m_f9_f10__f10.webp', import.meta.url).href, preload: true },
	ffd_headliner_fs_v18_1: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-fs_v18_1.webp', import.meta.url).href, preload: true },
	ffd_headliner_fs_v18_2: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-fs_v18_2.webp', import.meta.url).href, preload: true },
	ffd_headliner_fs_v18_3: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-fs_v18_3.webp', import.meta.url).href, preload: true },
	ffd_headliner_fs_v18_4: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-fs_v18_4.webp', import.meta.url).href, preload: true },
	ffd_headliner_fs_v18_5: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-fs_v18_5.webp', import.meta.url).href, preload: true },
	ffd_headliner_fs_y18_2: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-fs_y18_2.webp', import.meta.url).href, preload: true },
	ffd_headliner_fs_y18_3: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-fs_y18_3.webp', import.meta.url).href, preload: true },
	ffd_headliner_fs_y18_4: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-fs_y18_4.webp', import.meta.url).href, preload: true },
	ffd_headliner_fs_y18_5: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-fs_y18_5.webp', import.meta.url).href, preload: true },
	ffd_headliner_rest: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner_rest.webp', import.meta.url).href, preload: true },
	ffd_headliner_spin_f2: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-spin_f2.webp', import.meta.url).href, preload: true },
	ffd_headliner_spin_f3: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-spin_f3.webp', import.meta.url).href, preload: true },
	ffd_headliner_spin_f4: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-spin_f4.webp', import.meta.url).href, preload: true },
	ffd_headliner_spin_f5: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-spin_f5.webp', import.meta.url).href, preload: true },
	ffd_headliner_spin_f6: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-spin_f6.webp', import.meta.url).href, preload: true },
	ffd_headliner_spin_f7: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-spin_f7.webp', import.meta.url).href, preload: true },
	ffd_headliner_spin_m_f1_f2: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-spin_m_f1_f2.webp', import.meta.url).href, preload: true },
	ffd_headliner_spin_m_f2_f3: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-spin_m_f2_f3.webp', import.meta.url).href, preload: true },
	ffd_headliner_spin_m_f3_f4: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-spin_m_f3_f4.webp', import.meta.url).href, preload: true },
	ffd_headliner_spin_m_f4_f5: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-spin_m_f4_f5.webp', import.meta.url).href, preload: true },
	ffd_headliner_spin_m_f5_f6: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-spin_m_f5_f6.webp', import.meta.url).href, preload: true },
	ffd_headliner_spin_m_f6_f7: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-spin_m_f6_f7.webp', import.meta.url).href, preload: true },
	ffd_headliner_spin_m_f7_f8: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-spin_m_f7_f8.webp', import.meta.url).href, preload: true },
	ffd_headliner_win_e18_1: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-win_e18_1.webp', import.meta.url).href, preload: true },
	ffd_headliner_win_e18_2: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-win_e18_2.webp', import.meta.url).href, preload: true },
	ffd_headliner_win_e18_3: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-win_e18_3.webp', import.meta.url).href, preload: true },
	ffd_headliner_win_e18_a: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-win_e18_a.webp', import.meta.url).href, preload: true },
	ffd_headliner_win_e18_b: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-win_e18_b.webp', import.meta.url).href, preload: true },
	ffd_headliner_win_e18_c: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-win_e18_c.webp', import.meta.url).href, preload: true },
	ffd_headliner_win_e18_d: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-win_e18_d.webp', import.meta.url).href, preload: true },
	ffd_headliner_win_f2: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-win_f2.webp', import.meta.url).href, preload: true },
	ffd_headliner_win_f3: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-win_f3.webp', import.meta.url).href, preload: true },
	ffd_headliner_win_f4: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-win_f4.webp', import.meta.url).href, preload: true },
	ffd_headliner_win_f5: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-win_f5.webp', import.meta.url).href, preload: true },
	ffd_headliner_win_f6: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-win_f6.webp', import.meta.url).href, preload: true },
	ffd_headliner_win_f7: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-win_f7.webp', import.meta.url).href, preload: true },
	ffd_headliner_win_h18_1: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-win_h18_1.webp', import.meta.url).href, preload: true },
	ffd_headliner_win_h18_2: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-win_h18_2.webp', import.meta.url).href, preload: true },
	ffd_headliner_win_h18_a: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-win_h18_a.webp', import.meta.url).href, preload: true },
	ffd_headliner_win_h18_b: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-win_h18_b.webp', import.meta.url).href, preload: true },
	ffd_headliner_win_m_f2_f3: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-win_m_f2_f3.webp', import.meta.url).href, preload: true },
	ffd_headliner_win_m_f3_f4: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-win_m_f3_f4.webp', import.meta.url).href, preload: true },
	ffd_headliner_win_m_f4_f5: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-win_m_f4_f5.webp', import.meta.url).href, preload: true },
	ffd_headliner_win_m_f5_f6: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-win_m_f5_f6.webp', import.meta.url).href, preload: true },
	ffd_headliner_win_m_f6_f7: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-win_m_f6_f7.webp', import.meta.url).href, preload: true },
	ffd_headliner_win_m_f7_f8: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-win_m_f7_f8.webp', import.meta.url).href, preload: true },
	ffd_headliner_win_q_f2__m_f2_f3: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-win_q_f2__m_f2_f3.webp', import.meta.url).href, preload: true },
	ffd_headliner_win_q_f3__m_f3_f4: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-win_q_f3__m_f3_f4.webp', import.meta.url).href, preload: true },
	ffd_headliner_win_q_f4__m_f4_f5: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-win_q_f4__m_f4_f5.webp', import.meta.url).href, preload: true },
	ffd_headliner_win_q_f5__m_f5_f6: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-win_q_f5__m_f5_f6.webp', import.meta.url).href, preload: true },
	ffd_headliner_win_q_f6__m_f6_f7: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-win_q_f6__m_f6_f7.webp', import.meta.url).href, preload: true },
	ffd_headliner_win_q_f7__m_f7_f8: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-win_q_f7__m_f7_f8.webp', import.meta.url).href, preload: true },
	ffd_headliner_win_q_m_f2_f3__f3: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-win_q_m_f2_f3__f3.webp', import.meta.url).href, preload: true },
	ffd_headliner_win_q_m_f3_f4__f4: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-win_q_m_f3_f4__f4.webp', import.meta.url).href, preload: true },
	ffd_headliner_win_q_m_f4_f5__f5: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-win_q_m_f4_f5__f5.webp', import.meta.url).href, preload: true },
	ffd_headliner_win_q_m_f5_f6__f6: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-win_q_m_f5_f6__f6.webp', import.meta.url).href, preload: true },
	ffd_headliner_win_q_m_f6_f7__f7: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-win_q_m_f6_f7__f7.webp', import.meta.url).href, preload: true },
	ffd_headliner_win_q_m_f7_f8__rest: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-win_q_m_f7_f8__rest.webp', import.meta.url).href, preload: true },
	ffd_headliner_win_w18_1: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-win_w18_1.webp', import.meta.url).href, preload: true },
	ffd_headliner_win_w18_2: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-win_w18_2.webp', import.meta.url).href, preload: true },
	ffd_headliner_win_w18_3: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-win_w18_3.webp', import.meta.url).href, preload: true },
	ffd_headliner_win_w18_5: { type: 'sprite', src: new URL('../../assets/castDrawn/headliner/headliner-win_w18_5.webp', import.meta.url).href, preload: true },
	ffd_singer_cast_c18_5: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-cast_c18_5.webp', import.meta.url).href, preload: true },
	ffd_singer_cast_c18_6: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-cast_c18_6.webp', import.meta.url).href, preload: true },
	ffd_singer_cast_c18_7: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-cast_c18_7.webp', import.meta.url).href, preload: true },
	ffd_singer_cast_c18_a: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-cast_c18_a.webp', import.meta.url).href, preload: true },
	ffd_singer_cast_f2: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-cast_f2.webp', import.meta.url).href, preload: true },
	ffd_singer_cast_f3: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-cast_f3.webp', import.meta.url).href, preload: true },
	ffd_singer_cast_f4: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-cast_f4.webp', import.meta.url).href, preload: true },
	ffd_singer_cast_f5: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-cast_f5.webp', import.meta.url).href, preload: true },
	ffd_singer_cast_f6: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-cast_f6.webp', import.meta.url).href, preload: true },
	ffd_singer_cast_f7: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-cast_f7.webp', import.meta.url).href, preload: true },
	ffd_singer_cast_m_f1_f2: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-cast_m_f1_f2.webp', import.meta.url).href, preload: true },
	ffd_singer_cast_m_f2_f3: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-cast_m_f2_f3.webp', import.meta.url).href, preload: true },
	ffd_singer_cast_m_f3_f4: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-cast_m_f3_f4.webp', import.meta.url).href, preload: true },
	ffd_singer_cast_m_f4_f5: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-cast_m_f4_f5.webp', import.meta.url).href, preload: true },
	ffd_singer_cast_m_f6_f7: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-cast_m_f6_f7.webp', import.meta.url).href, preload: true },
	ffd_singer_cast_m_f7_f8: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-cast_m_f7_f8.webp', import.meta.url).href, preload: true },
	ffd_singer_fs_f10: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-fs_f10.webp', import.meta.url).href, preload: true },
	ffd_singer_fs_f11: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-fs_f11.webp', import.meta.url).href, preload: true },
	ffd_singer_fs_f2: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-fs_f2.webp', import.meta.url).href, preload: true },
	ffd_singer_fs_f4: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-fs_f4.webp', import.meta.url).href, preload: true },
	ffd_singer_fs_f6: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-fs_f6.webp', import.meta.url).href, preload: true },
	ffd_singer_fs_f7: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-fs_f7.webp', import.meta.url).href, preload: true },
	ffd_singer_fs_f8: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-fs_f8.webp', import.meta.url).href, preload: true },
	ffd_singer_fs_f9: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-fs_f9.webp', import.meta.url).href, preload: true },
	ffd_singer_fs_m_f10_f11: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-fs_m_f10_f11.webp', import.meta.url).href, preload: true },
	ffd_singer_fs_m_f11_f12: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-fs_m_f11_f12.webp', import.meta.url).href, preload: true },
	ffd_singer_fs_m_f4_f5: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-fs_m_f4_f5.webp', import.meta.url).href, preload: true },
	ffd_singer_fs_m_f5_f6: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-fs_m_f5_f6.webp', import.meta.url).href, preload: true },
	ffd_singer_fs_m_f6_f7: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-fs_m_f6_f7.webp', import.meta.url).href, preload: true },
	ffd_singer_fs_m_f7_f8: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-fs_m_f7_f8.webp', import.meta.url).href, preload: true },
	ffd_singer_fs_m_f8_f9: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-fs_m_f8_f9.webp', import.meta.url).href, preload: true },
	ffd_singer_fs_m_f9_f10: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-fs_m_f9_f10.webp', import.meta.url).href, preload: true },
	ffd_singer_fs_q_f10__m_f10_f11: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-fs_q_f10__m_f10_f11.webp', import.meta.url).href, preload: true },
	ffd_singer_fs_q_f11__m_f11_f12: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-fs_q_f11__m_f11_f12.webp', import.meta.url).href, preload: true },
	ffd_singer_fs_q_f4__m_f4_f5: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-fs_q_f4__m_f4_f5.webp', import.meta.url).href, preload: true },
	ffd_singer_fs_q_f5__m_f5_f6: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-fs_q_f5__m_f5_f6.webp', import.meta.url).href, preload: true },
	ffd_singer_fs_q_f6__m_f6_f7: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-fs_q_f6__m_f6_f7.webp', import.meta.url).href, preload: true },
	ffd_singer_fs_q_f7__m_f7_f8: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-fs_q_f7__m_f7_f8.webp', import.meta.url).href, preload: true },
	ffd_singer_fs_q_f8__m_f8_f9: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-fs_q_f8__m_f8_f9.webp', import.meta.url).href, preload: true },
	ffd_singer_fs_q_f9__m_f9_f10: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-fs_q_f9__m_f9_f10.webp', import.meta.url).href, preload: true },
	ffd_singer_fs_q_m_f10_f11__f11: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-fs_q_m_f10_f11__f11.webp', import.meta.url).href, preload: true },
	ffd_singer_fs_q_m_f11_f12__rest: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-fs_q_m_f11_f12__rest.webp', import.meta.url).href, preload: true },
	ffd_singer_fs_q_m_f4_f5__f5: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-fs_q_m_f4_f5__f5.webp', import.meta.url).href, preload: true },
	ffd_singer_fs_q_m_f5_f6__f6: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-fs_q_m_f5_f6__f6.webp', import.meta.url).href, preload: true },
	ffd_singer_fs_q_m_f6_f7__f7: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-fs_q_m_f6_f7__f7.webp', import.meta.url).href, preload: true },
	ffd_singer_fs_q_m_f7_f8__f8: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-fs_q_m_f7_f8__f8.webp', import.meta.url).href, preload: true },
	ffd_singer_fs_q_m_f8_f9__f9: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-fs_q_m_f8_f9__f9.webp', import.meta.url).href, preload: true },
	ffd_singer_fs_q_m_f9_f10__f10: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-fs_q_m_f9_f10__f10.webp', import.meta.url).href, preload: true },
	ffd_singer_fs_r18_1: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-fs_r18_1.webp', import.meta.url).href, preload: true },
	ffd_singer_fs_r18_3: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-fs_r18_3.webp', import.meta.url).href, preload: true },
	ffd_singer_fs_r18_c: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-fs_r18_c.webp', import.meta.url).href, preload: true },
	ffd_singer_fs_t18_1: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-fs_t18_1.webp', import.meta.url).href, preload: true },
	ffd_singer_fs_v18_1: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-fs_v18_1.webp', import.meta.url).href, preload: true },
	ffd_singer_fs_v18_4: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-fs_v18_4.webp', import.meta.url).href, preload: true },
	ffd_singer_fs_v18_5: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-fs_v18_5.webp', import.meta.url).href, preload: true },
	ffd_singer_fs_v18_6: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-fs_v18_6.webp', import.meta.url).href, preload: true },
	ffd_singer_fs_v18_7: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-fs_v18_7.webp', import.meta.url).href, preload: true },
	ffd_singer_fs_v18_9: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-fs_v18_9.webp', import.meta.url).href, preload: true },
	ffd_singer_fs_v18_a: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-fs_v18_a.webp', import.meta.url).href, preload: true },
	ffd_singer_rest: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer_rest.webp', import.meta.url).href, preload: true },
	ffd_singer_spin_f2: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-spin_f2.webp', import.meta.url).href, preload: true },
	ffd_singer_spin_f3: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-spin_f3.webp', import.meta.url).href, preload: true },
	ffd_singer_spin_f4: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-spin_f4.webp', import.meta.url).href, preload: true },
	ffd_singer_spin_f5: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-spin_f5.webp', import.meta.url).href, preload: true },
	ffd_singer_spin_f6: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-spin_f6.webp', import.meta.url).href, preload: true },
	ffd_singer_spin_f7: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-spin_f7.webp', import.meta.url).href, preload: true },
	ffd_singer_spin_m_f1_f2: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-spin_m_f1_f2.webp', import.meta.url).href, preload: true },
	ffd_singer_spin_m_f2_f3: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-spin_m_f2_f3.webp', import.meta.url).href, preload: true },
	ffd_singer_spin_m_f3_f4: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-spin_m_f3_f4.webp', import.meta.url).href, preload: true },
	ffd_singer_spin_m_f4_f5: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-spin_m_f4_f5.webp', import.meta.url).href, preload: true },
	ffd_singer_spin_m_f5_f6: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-spin_m_f5_f6.webp', import.meta.url).href, preload: true },
	ffd_singer_spin_m_f6_f7: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-spin_m_f6_f7.webp', import.meta.url).href, preload: true },
	ffd_singer_spin_m_f7_f8: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-spin_m_f7_f8.webp', import.meta.url).href, preload: true },
	ffd_singer_win_f2: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-win_f2.webp', import.meta.url).href, preload: true },
	ffd_singer_win_f3: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-win_f3.webp', import.meta.url).href, preload: true },
	ffd_singer_win_f5: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-win_f5.webp', import.meta.url).href, preload: true },
	ffd_singer_win_f6: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-win_f6.webp', import.meta.url).href, preload: true },
	ffd_singer_win_f7: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-win_f7.webp', import.meta.url).href, preload: true },
	ffd_singer_win_m_f2_f3: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-win_m_f2_f3.webp', import.meta.url).href, preload: true },
	ffd_singer_win_m_f4_f5: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-win_m_f4_f5.webp', import.meta.url).href, preload: true },
	ffd_singer_win_m_f5_f6: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-win_m_f5_f6.webp', import.meta.url).href, preload: true },
	ffd_singer_win_m_f6_f7: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-win_m_f6_f7.webp', import.meta.url).href, preload: true },
	ffd_singer_win_m_f7_f8: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-win_m_f7_f8.webp', import.meta.url).href, preload: true },
	ffd_singer_win_q_f2__m_f2_f3: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-win_q_f2__m_f2_f3.webp', import.meta.url).href, preload: true },
	ffd_singer_win_q_f3__m_f3_f4: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-win_q_f3__m_f3_f4.webp', import.meta.url).href, preload: true },
	ffd_singer_win_q_f4__m_f4_f5: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-win_q_f4__m_f4_f5.webp', import.meta.url).href, preload: true },
	ffd_singer_win_q_f5__m_f5_f6: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-win_q_f5__m_f5_f6.webp', import.meta.url).href, preload: true },
	ffd_singer_win_q_f6__m_f6_f7: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-win_q_f6__m_f6_f7.webp', import.meta.url).href, preload: true },
	ffd_singer_win_q_f7__m_f7_f8: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-win_q_f7__m_f7_f8.webp', import.meta.url).href, preload: true },
	ffd_singer_win_q_m_f2_f3__f3: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-win_q_m_f2_f3__f3.webp', import.meta.url).href, preload: true },
	ffd_singer_win_q_m_f4_f5__f5: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-win_q_m_f4_f5__f5.webp', import.meta.url).href, preload: true },
	ffd_singer_win_q_m_f5_f6__f6: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-win_q_m_f5_f6__f6.webp', import.meta.url).href, preload: true },
	ffd_singer_win_q_m_f6_f7__f7: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-win_q_m_f6_f7__f7.webp', import.meta.url).href, preload: true },
	ffd_singer_win_q_m_f7_f8__rest: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-win_q_m_f7_f8__rest.webp', import.meta.url).href, preload: true },
	ffd_singer_win_s18_1: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-win_s18_1.webp', import.meta.url).href, preload: true },
	ffd_singer_win_s18_3: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-win_s18_3.webp', import.meta.url).href, preload: true },
	ffd_singer_win_s18_a: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-win_s18_a.webp', import.meta.url).href, preload: true },
	ffd_singer_win_w18_1: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-win_w18_1.webp', import.meta.url).href, preload: true },
	ffd_singer_win_w18_2: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-win_w18_2.webp', import.meta.url).href, preload: true },
	ffd_singer_win_w18_3: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-win_w18_3.webp', import.meta.url).href, preload: true },
	ffd_singer_win_w18_6: { type: 'sprite', src: new URL('../../assets/castDrawn/singer/singer-win_w18_6.webp', import.meta.url).href, preload: true },
	// castDrawn:end
} as const;
