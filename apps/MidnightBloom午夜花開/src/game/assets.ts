import { liteForHandhelds } from './liteTextures';

// liteForHandhelds: phones/tablets load half-size copies (see liteTextures.ts)
export default liteForHandhelds({

	// 12-20 the night greenhouse (design/build_bloom_background.py, components/BloomScene.svelte)
	bloomBgMain: { type: 'sprite', src: new URL('../../assets/sprites/bloomBackground/day_main.webp', import.meta.url).href, preload: true },
	bloomBgFgVesper: { type: 'sprite', src: new URL('../../assets/sprites/bloomBackground/day_fg_vesper.webp', import.meta.url).href, preload: false },
	bloomBgFgIsolde: { type: 'sprite', src: new URL('../../assets/sprites/bloomBackground/day_fg_isolde.webp', import.meta.url).href, preload: false },
	// 12-20 gameplay props (design/build_bloom_fx.py): vines, potions, sticky wreath, moonlight column
	bloomVineRoot: { type: 'sprite', src: new URL('../../assets/sprites/bloomFx/vine_root.webp', import.meta.url).href, preload: true },
	bloomVineSeg: { type: 'sprite', src: new URL('../../assets/sprites/bloomFx/vine_seg.webp', import.meta.url).href, preload: true },
	bloomVineTop: { type: 'sprite', src: new URL('../../assets/sprites/bloomFx/vine_top.webp', import.meta.url).href, preload: true },
	bloomPotion2: { type: 'sprite', src: new URL('../../assets/sprites/bloomFx/potion_2.webp', import.meta.url).href, preload: true },
	bloomPotion3: { type: 'sprite', src: new URL('../../assets/sprites/bloomFx/potion_3.webp', import.meta.url).href, preload: true },
	bloomPotion5: { type: 'sprite', src: new URL('../../assets/sprites/bloomFx/potion_5.webp', import.meta.url).href, preload: true },
	bloomSplash: { type: 'sprite', src: new URL('../../assets/sprites/bloomFx/splash.webp', import.meta.url).href, preload: true },
	bloomMagicVortex: { type: 'sprite', src: new URL('../../assets/sprites/bloomFx/magic_vortex.webp', import.meta.url).href, preload: true },
	bloomMagicSmoke: { type: 'sprite', src: new URL('../../assets/sprites/bloomFx/magic_smoke.webp', import.meta.url).href, preload: true },
	bloomStickyRing: { type: 'sprite', src: new URL('../../assets/sprites/bloomFx/sticky_ring.webp', import.meta.url).href, preload: true },
	bloomMoonlock: { type: 'sprite', src: new URL('../../assets/sprites/bloomFx/moonlock.webp', import.meta.url).href, preload: true },
	// the hostess pick cards (DOM, components/ui/HostessPick.svelte reads .src)
	bloomCardFrame: { type: 'sprite', src: new URL('../../assets/sprites/bloomFx/card_frame.webp', import.meta.url).href, preload: false },
	bloomPortraitVesper: { type: 'sprite', src: new URL('../../assets/sprites/bloomFx/portrait_vesper.webp', import.meta.url).href, preload: false },
	bloomPortraitIsolde: { type: 'sprite', src: new URL('../../assets/sprites/bloomFx/portrait_isolde.webp', import.meta.url).href, preload: false },
	bloomMist: { type: 'sprite', src: new URL('../../assets/sprites/bloomBackground/mist.webp', import.meta.url).href, preload: true },
	bloomGardenLantern: { type: 'sprite', src: new URL('../../assets/sprites/bloomBackground/day_lantern.webp', import.meta.url).href, preload: true },
	bloomGardenBranch: { type: 'sprite', src: new URL('../../assets/sprites/bloomBackground/day_branch.webp', import.meta.url).href, preload: true },
	bloomGardenFlower: { type: 'sprite', src: new URL('../../assets/sprites/bloomBackground/day_flower.webp', import.meta.url).href, preload: true },
	bloomGardenFlask: { type: 'sprite', src: new URL('../../assets/sprites/bloomBackground/day_flask.webp', import.meta.url).href, preload: true },
	bloomGlow: { type: 'sprite', src: new URL('../../assets/sprites/bloomBackground/glow.webp', import.meta.url).href, preload: true },
	bloomBubble0: { type: 'sprite', src: new URL('../../assets/sprites/bloomBackground/bubble_0.webp', import.meta.url).href, preload: true },
	bloomBubble1: { type: 'sprite', src: new URL('../../assets/sprites/bloomBackground/bubble_1.webp', import.meta.url).href, preload: true },
	bloomBubble2: { type: 'sprite', src: new URL('../../assets/sprites/bloomBackground/bubble_2.webp', import.meta.url).href, preload: true },
	bloomLogo: { type: 'sprite', src: new URL('../../assets/sprites/bloomUi/logo.webp', import.meta.url).href, preload: true },
	bloomBubble3: { type: 'sprite', src: new URL('../../assets/sprites/bloomBackground/bubble_3.webp', import.meta.url).href, preload: true },
	fangWinH1: {
		type: 'spine',
		src: {
			atlas: new URL('../../assets/spines/bloomWins/h1/h1.atlas', import.meta.url).href,
			skeleton: new URL('../../assets/spines/bloomWins/h1/h1.json', import.meta.url).href,
		},
		preload: true,
	},
	fangWinH2: {
		type: 'spine',
		src: {
			atlas: new URL('../../assets/spines/bloomWins/h2/h2.atlas', import.meta.url).href,
			skeleton: new URL('../../assets/spines/bloomWins/h2/h2.json', import.meta.url).href,
		},
		preload: true,
	},
	fangWinH3: {
		type: 'spine',
		src: {
			atlas: new URL('../../assets/spines/bloomWins/h3/h3.atlas', import.meta.url).href,
			skeleton: new URL('../../assets/spines/bloomWins/h3/h3.json', import.meta.url).href,
		},
		preload: true,
	},
	fangWinH4: {
		type: 'spine',
		src: {
			atlas: new URL('../../assets/spines/bloomWins/h4/h4.atlas', import.meta.url).href,
			skeleton: new URL('../../assets/spines/bloomWins/h4/h4.json', import.meta.url).href,
		},
		preload: true,
	},
	fangWinW: {
		type: 'spine',
		src: {
			atlas: new URL('../../assets/spines/bloomWins/w/w.atlas', import.meta.url).href,
			skeleton: new URL('../../assets/spines/bloomWins/w/w.json', import.meta.url).href,
		},
		preload: true,
	},
	// 12-20 Isolde's Wild (the Wild follows the chosen hostess: game/utils.ts hostessSymbolKey)
	fangWinWIsolde: {
		type: 'spine',
		src: {
			atlas: new URL('../../assets/spines/bloomWins/w_isolde/w_isolde.atlas', import.meta.url).href,
			skeleton: new URL('../../assets/spines/bloomWins/w_isolde/w_isolde.json', import.meta.url).href,
		},
		preload: true,
	},
	fangWinS: {
		type: 'spine',
		src: {
			atlas: new URL('../../assets/spines/bloomWins/s/s.atlas', import.meta.url).href,
			skeleton: new URL('../../assets/spines/bloomWins/s/s.json', import.meta.url).href,
		},
		preload: true,
	},
	fangWinL1: {
		type: 'spine',
		src: {
			atlas: new URL('../../assets/spines/bloomWins/l1/l1.atlas', import.meta.url).href,
			skeleton: new URL('../../assets/spines/bloomWins/l1/l1.json', import.meta.url).href,
		},
		preload: true,
	},
	fangWinL2: {
		type: 'spine',
		src: {
			atlas: new URL('../../assets/spines/bloomWins/l2/l2.atlas', import.meta.url).href,
			skeleton: new URL('../../assets/spines/bloomWins/l2/l2.json', import.meta.url).href,
		},
		preload: true,
	},
	fangWinL3: {
		type: 'spine',
		src: {
			atlas: new URL('../../assets/spines/bloomWins/l3/l3.atlas', import.meta.url).href,
			skeleton: new URL('../../assets/spines/bloomWins/l3/l3.json', import.meta.url).href,
		},
		preload: true,
	},
	fangWinL4: {
		type: 'spine',
		src: {
			atlas: new URL('../../assets/spines/bloomWins/l4/l4.atlas', import.meta.url).href,
			skeleton: new URL('../../assets/spines/bloomWins/l4/l4.json', import.meta.url).href,
		},
		preload: true,
	},
	fangWinL5: {
		type: 'spine',
		src: {
			atlas: new URL('../../assets/spines/bloomWins/l5/l5.atlas', import.meta.url).href,
			skeleton: new URL('../../assets/spines/bloomWins/l5/l5.json', import.meta.url).href,
		},
		preload: true,
	},
 // 12-20 the night moth replaces the Fang bat (design/build_bloom_moth.py, same registration as the bat rig)
 fangBatBody:{type:'sprite',src:new URL('../../assets/sprites/bloomMoth/body.png',import.meta.url).href,preload:true},
 fangBatBlink:{type:'sprite',src:new URL('../../assets/sprites/bloomMoth/body.png',import.meta.url).href,preload:true},
 fangBatWingL:{type:'sprite',src:new URL('../../assets/sprites/bloomMoth/wing_l.png',import.meta.url).href,preload:true},
 fangBatWingR:{type:'sprite',src:new URL('../../assets/sprites/bloomMoth/wing_r.png',import.meta.url).href,preload:true},
 fangGobletBody:{type:'sprite',src:new URL('../../assets/sprites/fangPolished/goblet_body.png',import.meta.url).href,preload:true},
 fangGobletUmbrella:{type:'sprite',src:new URL('../../assets/sprites/fangPolished/goblet_umbrella.png',import.meta.url).href,preload:true},
 fangGobletStraw:{type:'sprite',src:new URL('../../assets/sprites/fangPolished/goblet_straw.png',import.meta.url).href,preload:true},
 fangGobletLiquid:{type:'sprite',src:new URL('../../assets/sprites/fangPolished/goblet_liquid.png',import.meta.url).href,preload:true},
 fangGarlicBody:{type:'sprite',src:new URL('../../assets/sprites/fangPolished/garlic_body.png',import.meta.url).href,preload:true},
 fangGarlicBlink:{type:'sprite',src:new URL('../../assets/sprites/fangPolished/garlic_blink.png',import.meta.url).href,preload:true},
 fangGarlicGrin:{type:'sprite',src:new URL('../../assets/sprites/fangPolished/garlic_grin.png',import.meta.url).href,preload:true},
 fangGarlicSprout:{type:'sprite',src:new URL('../../assets/sprites/fangPolished/garlic_sprout.png',import.meta.url).href,preload:true},
 fangGarlicCloveL:{type:'sprite',src:new URL('../../assets/sprites/fangPolished/garlic_clove_l.png',import.meta.url).href,preload:true},
 fangGarlicCloveR:{type:'sprite',src:new URL('../../assets/sprites/fangPolished/garlic_clove_r.png',import.meta.url).href,preload:true},
 fangWildBody:{type:'sprite',src:new URL('../../assets/sprites/fangPolished/wild_body.png',import.meta.url).href,preload:true},
 fangWildHead:{type:'sprite',src:new URL('../../assets/sprites/fangPolished/wild_head.png',import.meta.url).href,preload:true},
 fangWildHeadBlink:{type:'sprite',src:new URL('../../assets/sprites/fangPolished/wild_head_blink.png',import.meta.url).href,preload:true},
 fangWildHeadLaugh:{type:'sprite',src:new URL('../../assets/sprites/fangPolished/wild_head_laugh.png',import.meta.url).href,preload:true},
 fangWildHeadScared:{type:'sprite',src:new URL('../../assets/sprites/fangPolished/wild_head_scared.png',import.meta.url).href,preload:true},


 fangCapeClothTexture:{type:'sprite',src:new URL('../../assets/sprites/fangActingV2/cape_cloth.png',import.meta.url).href,preload:true},
 fangCoffinBody: {type:'sprite',src:new URL('../../assets/sprites/fangPolished/coffin_body.png',import.meta.url).href,preload:true},
 fangCoffinLid: {type:'sprite',src:new URL('../../assets/sprites/fangPolished/coffin_lid.png',import.meta.url).href,preload:true},
 fangWildBlink: {type:'sprite',src:new URL('../../assets/sprites/fangSymbols/w_blink.png',import.meta.url).href,preload:true},
 fangWildLaugh: {type:'sprite',src:new URL('../../assets/sprites/fangSymbols/w_laugh.png',import.meta.url).href,preload:true},
 fangWildScared: {type:'sprite',src:new URL('../../assets/sprites/fangSymbols/w_scared.png',import.meta.url).href,preload:true},
 fangL1Letter: {type:'sprite',src:new URL('../../assets/sprites/fangPolished/l1_letter.png',import.meta.url).href,preload:true},
 fangL1Recess: {type:'sprite',src:new URL('../../assets/sprites/fangPolished/l1_plate.png',import.meta.url).href,preload:true},
 fangL2Letter: {type:'sprite',src:new URL('../../assets/sprites/fangPolished/l2_letter.png',import.meta.url).href,preload:true},
 fangL2Recess: {type:'sprite',src:new URL('../../assets/sprites/fangPolished/l2_plate.png',import.meta.url).href,preload:true},
 fangL3Letter: {type:'sprite',src:new URL('../../assets/sprites/fangPolished/l3_letter.png',import.meta.url).href,preload:true},
 fangL3Recess: {type:'sprite',src:new URL('../../assets/sprites/fangPolished/l3_plate.png',import.meta.url).href,preload:true},
 fangL4Letter: {type:'sprite',src:new URL('../../assets/sprites/fangPolished/l4_letter.png',import.meta.url).href,preload:true},
 fangL4Recess: {type:'sprite',src:new URL('../../assets/sprites/fangPolished/l4_plate.png',import.meta.url).href,preload:true},
 fangL5Letter: {type:'sprite',src:new URL('../../assets/sprites/fangPolished/l5_letter.png',import.meta.url).href,preload:true},
 fangL5Recess: {type:'sprite',src:new URL('../../assets/sprites/fangPolished/l5_plate.png',import.meta.url).href,preload:true},

 fangIntroMoon: { type: 'sprite', src: new URL('../../assets/sprites/fangIntro/moon_body_v1.png', import.meta.url).href, preload: true },
 fangIntroWing: { type: 'sprite', src: new URL('../../assets/sprites/fangIntro/wing_left_v1.png', import.meta.url).href, preload: true },
 fangIntroBackdrop: { type: 'sprite', src: new URL('../../assets/sprites/fangIntro/castle_loading_far_v2.webp', import.meta.url).href, preload: true },
 fangIntroCurtain: { type: 'sprite', src: new URL('../../assets/sprites/fangIntro/curtain_left_v1.png', import.meta.url).href, preload: true },
 // moonlight shafts and candlelight on the castle hall, rendered in Blender (wp/tools/blender-fx/render_bglight.py)
 fangMoonShafts: { type: 'sprite', src: new URL('../../assets/sprites/blenderFx/moon_shafts.webp', import.meta.url).href, preload: true },
 fangCandlesL: { type: 'sprite', src: new URL('../../assets/sprites/blenderFx/candles_l.webp', import.meta.url).href, preload: true },
 fangCandlesR: { type: 'sprite', src: new URL('../../assets/sprites/blenderFx/candles_r.webp', import.meta.url).href, preload: true },
 fangFeatureMoon: { type: 'sprite', src: new URL('../../assets/sprites/blenderFx/feature_moon.webp', import.meta.url).href, preload: true },
 fangFeatureLanternL: { type: 'sprite', src: new URL('../../assets/sprites/blenderFx/feature_lantern_l.webp', import.meta.url).href, preload: true },
 fangFeatureLanternR: { type: 'sprite', src: new URL('../../assets/sprites/blenderFx/feature_lantern_r.webp', import.meta.url).href, preload: true },
 fangHoldSconceL: { type: 'sprite', src: new URL('../../assets/sprites/blenderFx/hold_sconce_l.webp', import.meta.url).href, preload: true },
 fangHoldSconceM: { type: 'sprite', src: new URL('../../assets/sprites/blenderFx/hold_sconce_m.webp', import.meta.url).href, preload: true },
 fangHoldSconceR: { type: 'sprite', src: new URL('../../assets/sprites/blenderFx/hold_sconce_r.webp', import.meta.url).href, preload: true },
 fangHoldOrb: { type: 'sprite', src: new URL('../../assets/sprites/blenderFx/hold_orb.webp', import.meta.url).href, preload: true },
 fangBat: { type: 'sprite', src: new URL('../../assets/sprites/bloomSymbols/h4.png', import.meta.url).href, preload: true },
 // background motion parts (design/build_mummy_bg_motion.py, src/game/bgMotionParts.ts)
 mummyLivingLinen:{type:'sprite',src:new URL('../../assets/sprites/mummyBackground/living_linen.webp',import.meta.url).href,preload: false},
 mummyWheelCat:{type:'sprite',src:new URL('../../assets/spines/fangCount/head_blink.png',import.meta.url).href,preload:true},
 mummyBaseLinen0:{type:'sprite',src:new URL('../../assets/sprites/mummyBackground/linen_0.webp',import.meta.url).href,preload: false},
 mummyBaseLinen1:{type:'sprite',src:new URL('../../assets/sprites/mummyBackground/linen_1.webp',import.meta.url).href,preload: false},
 mummyBaseLinen2:{type:'sprite',src:new URL('../../assets/sprites/mummyBackground/linen_2.webp',import.meta.url).href,preload: false},
 mummyBaseLinen3:{type:'sprite',src:new URL('../../assets/sprites/mummyBackground/linen_3.webp',import.meta.url).href,preload: false},
 mummyBaseLinen4:{type:'sprite',src:new URL('../../assets/sprites/mummyBackground/linen_4.webp',import.meta.url).href,preload: false},
 mummyBaseLinen5:{type:'sprite',src:new URL('../../assets/sprites/mummyBackground/linen_5.webp',import.meta.url).href,preload: false},
 mummyFlameBase0:{type:'sprite',src:new URL('../../assets/sprites/mummyBackground/flame_base_0.webp',import.meta.url).href,preload: false},
 mummyFlameBase1:{type:'sprite',src:new URL('../../assets/sprites/mummyBackground/flame_base_1.webp',import.meta.url).href,preload: false},
 mummyFlameFeature0:{type:'sprite',src:new URL('../../assets/sprites/mummyBackground/flame_feature_0.webp',import.meta.url).href,preload: false},
 mummyFlameFeature1:{type:'sprite',src:new URL('../../assets/sprites/mummyBackground/flame_feature_1.webp',import.meta.url).href,preload: false},
 mummyFlameHold0:{type:'sprite',src:new URL('../../assets/sprites/mummyBackground/flame_hold_0.webp',import.meta.url).href,preload: false},
 mummyFlameHold1:{type:'sprite',src:new URL('../../assets/sprites/mummyBackground/flame_hold_1.webp',import.meta.url).href,preload: false},
 mummyBuyIcon: {type:'sprite',src:new URL('../../assets/sprites/fangUi/buy_icon.png',import.meta.url).href,preload:true},
 gbH3Glow: {type:'sprite',src:new URL('../../assets/sprites/mummySymbols/h3_glow.webp',import.meta.url).href,preload: false},
 mummyRays: {type:'sprite',src:new URL('../../assets/sprites/fangUi/moon_light.png',import.meta.url).href,preload:true},
 mummyLevelUp: {type:'sprite',src:new URL('../../assets/sprites/fangUi/moon_level_up_v2.webp',import.meta.url).href,preload:true},
 mummySunTitle: {type:'sprite',src:new URL('../../assets/sprites/fangUi/moon_title_v2.webp',import.meta.url).href,preload:true},
 // wheel passes rendered in Blender (wp/tools/blender-fx/render_wheel.py; sand streams for the mummy, blood mist for the count)
 wheelRelight:{type:'sprite',src:new URL('../../assets/sprites/blenderFx/wheel_relight.webp',import.meta.url).href,preload:true},
 wheelArcs:{type:'sprite',src:new URL('../../assets/sprites/blenderFx/wheel_arcs.webp',import.meta.url).href,preload:true},
 wheelStrike:{type:'sprite',src:new URL('../../assets/sprites/blenderFx/wheel_strike.webp',import.meta.url).href,preload:true},
 wheelNeedleBlur:{type:'sprite',src:new URL('../../assets/sprites/blenderFx/wheel_needle_blur.webp',import.meta.url).href,preload:true},
 wheelFlip1:{type:'sprite',src:new URL('../../assets/sprites/blenderFx/wheel_flip1.webp',import.meta.url).href,preload:true},
 wheelFlip2:{type:'sprite',src:new URL('../../assets/sprites/blenderFx/wheel_flip2.webp',import.meta.url).href,preload:true},
 wheelFlip3:{type:'sprite',src:new URL('../../assets/sprites/blenderFx/wheel_flip3.webp',import.meta.url).href,preload:true},
 archRelight:{type:'sprite',src:new URL('../../assets/sprites/blenderFx/arch_relight.webp',import.meta.url).href,preload:true},
 archArcs:{type:'sprite',src:new URL('../../assets/sprites/blenderFx/arch_arcs.webp',import.meta.url).href,preload:true},
 archTile:{type:'sprite',src:new URL('../../assets/sprites/blenderFx/arch_tile.webp',import.meta.url).href,preload:true},
 archPlate:{type:'sprite',src:new URL('../../assets/sprites/blenderFx/arch_plate.webp',import.meta.url).href,preload:true},
 archTubes:{type:'sprite',src:new URL('../../assets/sprites/blenderFx/arch_tubes.webp',import.meta.url).href,preload:true},
 // anticipation column and big-win backdrop in this game's theme, rendered in Blender (render_feature_fx.py)
 fxTease:{type:'sprite',src:new URL('../../assets/sprites/blenderFx/fx_tease.webp',import.meta.url).href,preload:true},
 fxBigWin:{type:'sprite',src:new URL('../../assets/sprites/blenderFx/fx_bigwin.webp',import.meta.url).href,preload:true},
	mummySunDisc4: { type: 'sprite', src: new URL('../../assets/sprites/fangUi/moon_disc_4_v2.webp', import.meta.url).href, preload: true },
	mummySunDisc3: { type: 'sprite', src: new URL('../../assets/sprites/fangUi/moon_disc_3_v2.webp', import.meta.url).href, preload: true },
	mummySunDisc2: { type: 'sprite', src: new URL('../../assets/sprites/fangUi/moon_disc_2_v2.webp', import.meta.url).href, preload: true },
	mummySunDisc1: { type: 'sprite', src: new URL('../../assets/sprites/fangUi/moon_disc_1_v2.webp', import.meta.url).href, preload: true },
	mummyBandageEnd: { type: 'sprite', src: new URL('../../assets/sprites/fangUi/cape_tip.png', import.meta.url).href, preload: true },
	mummyBandage: { type: 'sprite', src: new URL('../../assets/sprites/fangUi/cape_strip.png', import.meta.url).href, preload: true },
	mummySunHub: { type: 'sprite', src: new URL('../../assets/sprites/fangUi/moon_hub_v2.webp', import.meta.url).href, preload: true },
	mummySunNeedle: { type: 'sprite', src: new URL('../../assets/sprites/fangUi/moon_needle_v2.webp', import.meta.url).href, preload: true },
	mummySunRing: { type: 'sprite', src: new URL('../../assets/sprites/fangUi/moon_ring_v2.webp', import.meta.url).href, preload: true },
	mummyTileTop: { type: 'sprite', src: new URL('../../assets/sprites/fangUi/tile_top.png', import.meta.url).href, preload: true },
	mummyTileHot: { type: 'sprite', src: new URL('../../assets/sprites/fangUi/tile_hot.png', import.meta.url).href, preload: true },
	mummyTile: { type: 'sprite', src: new URL('../../assets/sprites/fangUi/tile_normal.png', import.meta.url).href, preload: true },
	mummyPointer: { type: 'sprite', src: new URL('../../assets/sprites/fangUi/bat_fang_pointer_v2.webp', import.meta.url).href, preload: true },
	mummyButtonLit: { type: 'sprite', src: new URL('../../assets/sprites/fangUi/bat_button_lit_v2.webp', import.meta.url).href, preload: true },
	mummyButton: { type: 'sprite', src: new URL('../../assets/sprites/fangUi/bat_button_v2.webp', import.meta.url).href, preload: true },
	mummyPlate: { type: 'sprite', src: new URL('../../assets/sprites/fangUi/bat_crest_v2.webp', import.meta.url).href, preload: true },
	mummyArch: { type: 'sprite', src: new URL('../../assets/sprites/fangUi/bat_arch_v2.webp', import.meta.url).href, preload: true },
	explosion: {
		type: 'spine',
		src: {
			atlas: new URL('../../assets/spines/symbols3/symbols3.atlas', import.meta.url).href,
			skeleton: new URL('../../assets/spines/symbols3/explosion.json', import.meta.url).href,
			scale: 2,
		},
	},
	// jungle-military riveted reel frame (SVG-generated ??see design/generate_theme_jungle.mjs)
	gbFrameBg: {
		type: 'sprite',
		src: new URL('../../assets/sprites/bloomFrame/frame_bg.webp', import.meta.url).href,
		preload: true,
	},
	gbFrameEdge: {
		type: 'sprite',
		src: new URL('../../assets/sprites/bloomFrame/frame_edge.webp', import.meta.url).href,
		preload: true,
	},
	// soft-falloff FX textures (design/generate_fx_textures.mjs) — every particle
	// creatures, sheen and dust rendered in Blender (wp/tools/blender-fx)
	fxSheen: {
		type: 'sprite',
		src: new URL('../../assets/sprites/blenderFx/sheen.webp', import.meta.url).href,
		preload: true,
	},
	fxDust: {
		type: 'sprite',
		src: new URL('../../assets/sprites/blenderFx/dust.webp', import.meta.url).href,
		preload: true,
	},
	// symbol win acts, made in Blender from the symbol layers (wp/tools/blender-fx/acts_fang.py)
	// symbol IDLE acts (24 frames, 1 s): one settled tile at a time does one small thing (tools/blender-fx/acts_idle_vf.py)
	// the win line, rendered in Blender (wp/tools/winline-fx): white core over a tintable glow
	winFxBloom: {
		type: 'sprite',
		src: new URL('../../assets/sprites/winFx/bloom_glow.webp', import.meta.url).href,
		preload: true,
	},
	winFxAmountFlare: {
		type: 'sprite',
		src: new URL('../../assets/sprites/winFx/flare_glow.webp', import.meta.url).href,
		preload: true,
	},
	// in the game is one of these, tinted and drawn additively
	fxGlow: {
		type: 'sprite',
		src: new URL('../../assets/sprites/mummyFx/fx_glow.webp', import.meta.url).href,
		preload: true,
	},
	fxStar: {
		type: 'sprite',
		src: new URL('../../assets/sprites/mummyFx/fx_star.webp', import.meta.url).href,
		preload: true,
	},
	fxStreak: {
		type: 'sprite',
		src: new URL('../../assets/sprites/mummyFx/fx_streak.webp', import.meta.url).href,
		preload: true,
	},
	fxLeaf: {
		type: 'sprite',
		src: new URL('../../assets/sprites/mummyFx/fx_leaf.webp', import.meta.url).href,
		preload: true,
	},
	fxVignette: {
		type: 'sprite',
		src: new URL('../../assets/sprites/mummyFx/fx_vignette.webp', import.meta.url).href,
		preload: true,
	},
	// bet-bar plates (design/generate_ui_plates.mjs) — brass-framed olive canvas
	// matching the reel housing
	gbUiTicker: {
		type: 'sprite',
		src: new URL('../../assets/sprites/fangUi/ticker_v2.webp', import.meta.url).href,
		preload: true,
	},
	gbUiBuyBonus: {
		type: 'sprite',
		src: new URL('../../assets/sprites/fangUi/buy_panel_v2.webp', import.meta.url).href,
		preload: true,
	},
	// The platform skin's Buy Bonus: a slab of the royals' stone, and the same
	// slab splitting for the hover layer. See design/generate_ui_plates.mjs.
	gbUiBuyBonusStone: {
		type: 'sprite',
		src: new URL('../../assets/sprites/fangUi/buy_stone_v2.webp', import.meta.url).href,
		preload: true,
	},
	gbUiBuyBonusStoneLit: {
		type: 'sprite',
		src: new URL('../../assets/sprites/fangUi/buy_stone_lit_v2.webp', import.meta.url).href,
		preload: true,
	},
	// brass win-tier plaques (design/generate_win_banners.mjs)
	gbWinBannerBig: {
		type: 'sprite',
		src: new URL('../../assets/sprites/fangUi/banner_big_v2.webp', import.meta.url).href,
	},
	gbWinBannerSuperwin: {
		type: 'sprite',
		src: new URL('../../assets/sprites/fangUi/banner_super_v2.webp', import.meta.url).href,
	},
	gbWinBannerMega: {
		type: 'sprite',
		src: new URL('../../assets/sprites/fangUi/banner_mega_v2.webp', import.meta.url).href,
	},
	gbWinBannerEpic: {
		type: 'sprite',
		src: new URL('../../assets/sprites/fangUi/banner_epic_v2.webp', import.meta.url).href,
	},
	gbWinBannerMax: {
		type: 'sprite',
		src: new URL('../../assets/sprites/fangUi/banner_max_v2.webp', import.meta.url).href,
	},
	// jungle-military plank sign for the free-spin intro/outro boards and the
	// counter plaque (text is drawn by the frontend — language-neutral art)
	gbFsSign: {
		type: 'sprite',
		src: new URL('../../assets/sprites/fangUi/free_spins_sign_v2.webp', import.meta.url).href,
	},
	gbFsPanel: {
		type: 'sprite',
		src: new URL('../../assets/sprites/fangUi/free_spins_panel_v2.webp', import.meta.url).href,
	},
	// Go Bananas symbol art (SVG-generated PNGs ??see design/generate_art.mjs)
	// Mesh-win layers (design/make_symbol_layers.mjs, drawn by SymbolMeshWin).
	// CUT symbols carry plate / subject / shadow / sheen; PANEL symbols glow /
	// sheen over their own sprite.
	gbH3Plate: {
		type: 'sprite',
		src: new URL('../../assets/sprites/mummySymbols/h3_plate.webp', import.meta.url).href,
		preload: false,
	},
	gbH3Subject: {
		type: 'sprite',
		src: new URL('../../assets/sprites/mummySymbols/h3_subject.webp', import.meta.url).href,
		preload: false,
	},
	gbH3Shadow: {
		type: 'sprite',
		src: new URL('../../assets/sprites/mummySymbols/h3_shadow.webp', import.meta.url).href,
		preload: false,
	},
	// the letters as cut wins: the carved letter leaps out of its slot; the tile
	// (knot, slot and all) is the plate (design/cut_mummy_symbols.py)
	gbL1Plate: { type: 'sprite', src: new URL('../../assets/sprites/mummySymbols/l1.webp', import.meta.url).href, preload: false },
	gbL1Subject: { type: 'sprite', src: new URL('../../assets/sprites/mummySymbols/l1_letter.webp', import.meta.url).href, preload: false },
	gbL1Shadow: { type: 'sprite', src: new URL('../../assets/sprites/mummySymbols/l1_shadow.webp', import.meta.url).href, preload: false },
	gbL2Plate: { type: 'sprite', src: new URL('../../assets/sprites/mummySymbols/l2.webp', import.meta.url).href, preload: false },
	gbL2Subject: { type: 'sprite', src: new URL('../../assets/sprites/mummySymbols/l2_letter.webp', import.meta.url).href, preload: false },
	gbL2Shadow: { type: 'sprite', src: new URL('../../assets/sprites/mummySymbols/l2_shadow.webp', import.meta.url).href, preload: false },
	gbL3Plate: { type: 'sprite', src: new URL('../../assets/sprites/mummySymbols/l3.webp', import.meta.url).href, preload: false },
	gbL3Subject: { type: 'sprite', src: new URL('../../assets/sprites/mummySymbols/l3_letter.webp', import.meta.url).href, preload: false },
	gbL3Shadow: { type: 'sprite', src: new URL('../../assets/sprites/mummySymbols/l3_shadow.webp', import.meta.url).href, preload: false },
	gbL4Plate: { type: 'sprite', src: new URL('../../assets/sprites/mummySymbols/l4.webp', import.meta.url).href, preload: false },
	gbL4Subject: { type: 'sprite', src: new URL('../../assets/sprites/mummySymbols/l4_letter.webp', import.meta.url).href, preload: false },
	gbL4Shadow: { type: 'sprite', src: new URL('../../assets/sprites/mummySymbols/l4_shadow.webp', import.meta.url).href, preload: false },
	gbL5Plate: { type: 'sprite', src: new URL('../../assets/sprites/mummySymbols/l5.webp', import.meta.url).href, preload: false },
	gbL5Subject: { type: 'sprite', src: new URL('../../assets/sprites/mummySymbols/l5_letter.webp', import.meta.url).href, preload: false },
	gbL5Shadow: { type: 'sprite', src: new URL('../../assets/sprites/mummySymbols/l5_shadow.webp', import.meta.url).href, preload: false },
	// the high pays cut off their plates (design/cut_mummy_symbols.py)
	gbH1Plate: {
		type: 'sprite',
		src: new URL('../../assets/sprites/mummySymbols/h1_plate.webp', import.meta.url).href,
		preload: false,
	},
	gbH1Subject: {
		type: 'sprite',
		src: new URL('../../assets/sprites/mummySymbols/h1_subject.webp', import.meta.url).href,
		preload: false,
	},
	gbH1Shadow: {
		type: 'sprite',
		src: new URL('../../assets/sprites/mummySymbols/h1_shadow.webp', import.meta.url).href,
		preload: false,
	},
	gbH2Plate: {
		type: 'sprite',
		src: new URL('../../assets/sprites/mummySymbols/h2_plate.webp', import.meta.url).href,
		preload: false,
	},
	gbH2Subject: {
		type: 'sprite',
		src: new URL('../../assets/sprites/mummySymbols/h2_subject.webp', import.meta.url).href,
		preload: false,
	},
	gbH2Shadow: {
		type: 'sprite',
		src: new URL('../../assets/sprites/mummySymbols/h2_shadow.webp', import.meta.url).href,
		preload: false,
	},
	gbH4Plate: {
		type: 'sprite',
		src: new URL('../../assets/sprites/mummySymbols/h4_plate.webp', import.meta.url).href,
		preload: false,
	},
	gbH4Subject: {
		type: 'sprite',
		src: new URL('../../assets/sprites/mummySymbols/h4_subject.webp', import.meta.url).href,
		preload: false,
	},
	gbH4Shadow: {
		type: 'sprite',
		src: new URL('../../assets/sprites/mummySymbols/h4_shadow.webp', import.meta.url).href,
		preload: false,
	},
	gbH3Sheen: {
		type: 'sprite',
		src: new URL('../../assets/sprites/mummySymbols/h3_sheen.webp', import.meta.url).href,
		preload: false,
	},
	gbL1Glow: {
		type: 'sprite',
		src: new URL('../../assets/sprites/mummySymbols/l1_glow.webp', import.meta.url).href,
		preload: false,
	},
	gbL1Sheen: {
		type: 'sprite',
		src: new URL('../../assets/sprites/mummySymbols/l1_sheen.webp', import.meta.url).href,
		preload: false,
	},
	gbL2Glow: {
		type: 'sprite',
		src: new URL('../../assets/sprites/mummySymbols/l2_glow.webp', import.meta.url).href,
		preload: false,
	},
	gbL2Sheen: {
		type: 'sprite',
		src: new URL('../../assets/sprites/mummySymbols/l2_sheen.webp', import.meta.url).href,
		preload: false,
	},
	gbL3Glow: {
		type: 'sprite',
		src: new URL('../../assets/sprites/mummySymbols/l3_glow.webp', import.meta.url).href,
		preload: false,
	},
	gbL3Sheen: {
		type: 'sprite',
		src: new URL('../../assets/sprites/mummySymbols/l3_sheen.webp', import.meta.url).href,
		preload: false,
	},
	gbL4Glow: {
		type: 'sprite',
		src: new URL('../../assets/sprites/mummySymbols/l4_glow.webp', import.meta.url).href,
		preload: false,
	},
	gbL4Sheen: {
		type: 'sprite',
		src: new URL('../../assets/sprites/mummySymbols/l4_sheen.webp', import.meta.url).href,
		preload: false,
	},
	gbL5Glow: {
		type: 'sprite',
		src: new URL('../../assets/sprites/mummySymbols/l5_glow.webp', import.meta.url).href,
		preload: false,
	},
	gbL5Sheen: {
		type: 'sprite',
		src: new URL('../../assets/sprites/mummySymbols/l5_sheen.webp', import.meta.url).href,
		preload: false,
	},
	gbH1Glow: {
		type: 'sprite',
		src: new URL('../../assets/sprites/mummySymbols/h1_glow.webp', import.meta.url).href,
		preload: false,
	},
	gbH1Sheen: {
		type: 'sprite',
		src: new URL('../../assets/sprites/mummySymbols/h1_sheen.webp', import.meta.url).href,
		preload: false,
	},
	gbH2Glow: {
		type: 'sprite',
		src: new URL('../../assets/sprites/mummySymbols/h2_glow.webp', import.meta.url).href,
		preload: false,
	},
	gbH2Sheen: {
		type: 'sprite',
		src: new URL('../../assets/sprites/mummySymbols/h2_sheen.webp', import.meta.url).href,
		preload: false,
	},
	gbH4Glow: {
		type: 'sprite',
		src: new URL('../../assets/sprites/mummySymbols/h4_glow.webp', import.meta.url).href,
		preload: false,
	},
	gbH4Sheen: {
		type: 'sprite',
		src: new URL('../../assets/sprites/mummySymbols/h4_sheen.webp', import.meta.url).href,
		preload: false,
	},
	gbWGlow: {
		type: 'sprite',
		src: new URL('../../assets/sprites/mummySymbols/w_glow.webp', import.meta.url).href,
		preload: false,
	},
	gbWSheen: {
		type: 'sprite',
		src: new URL('../../assets/sprites/mummySymbols/w_sheen.webp', import.meta.url).href,
		preload: false,
	},
	gbSGlow: {
		type: 'sprite',
		src: new URL('../../assets/sprites/mummySymbols/s_glow.webp', import.meta.url).href,
		preload: false,
	},
	gbSSheen: {
		type: 'sprite',
		src: new URL('../../assets/sprites/mummySymbols/s_sheen.webp', import.meta.url).href,
		preload: false,
	},
	gbH1: {
		type: 'sprite',
		src: new URL('../../assets/sprites/bloomSymbols/h1.png', import.meta.url).href,
		preload: true,
	},
	gbH2: {
		type: 'sprite',
		src: new URL('../../assets/sprites/bloomSymbols/h2.png', import.meta.url).href,
		preload: true,
	},
	gbH3: {
		type: 'sprite',
		src: new URL('../../assets/sprites/bloomSymbols/h3.png', import.meta.url).href,
		preload: true,
	},
	gbH4: {
		type: 'sprite',
		src: new URL('../../assets/sprites/bloomSymbols/h4.png', import.meta.url).href,
		preload: true,
	},
	gbL1: {
		type: 'sprite',
		src: new URL('../../assets/sprites/bloomSymbols/l1.png', import.meta.url).href,
		preload: true,
	},
	gbL2: {
		type: 'sprite',
		src: new URL('../../assets/sprites/bloomSymbols/l2.png', import.meta.url).href,
		preload: true,
	},
	gbL3: {
		type: 'sprite',
		src: new URL('../../assets/sprites/bloomSymbols/l3.png', import.meta.url).href,
		preload: true,
	},
	gbL4: {
		type: 'sprite',
		src: new URL('../../assets/sprites/bloomSymbols/l4.png', import.meta.url).href,
		preload: true,
	},
	gbL5: {
		type: 'sprite',
		src: new URL('../../assets/sprites/bloomSymbols/l5.png', import.meta.url).href,
		preload: true,
	},
	gbW: {
		type: 'sprite',
		src: new URL('../../assets/sprites/bloomSymbols/w.png', import.meta.url).href,
		preload: true,
	},

	// bet-bar button icons (design/generate_ui_icons.mjs) — brass drawn icons
	// replacing the template's text/emoji glyphs
	gbIconMenu: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananasUiIcons/menu.png', import.meta.url).href,
		preload: true,
	},
	gbIconMenuExit: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananasUiIcons/menuExit.png', import.meta.url).href,
		preload: true,
	},
	gbIconSettings: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananasUiIcons/settings.png', import.meta.url).href,
		preload: true,
	},
	gbIconInfo: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananasUiIcons/info.png', import.meta.url).href,
		preload: true,
	},
	gbIconPayTable: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananasUiIcons/payTable.png', import.meta.url).href,
		preload: true,
	},
	gbIconSoundOn: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananasUiIcons/soundOn.png', import.meta.url).href,
		preload: true,
	},
	gbIconSoundOff: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananasUiIcons/soundOff.png', import.meta.url).href,
		preload: true,
	},
	gbIconAutoSpin: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananasUiIcons/autoSpin.png', import.meta.url).href,
		preload: true,
	},
	// only ever drawn in replay mode, but the bet bar's icons are all preloaded
	// together and one 256px sprite is not worth a separate loading path
	gbIconReplay: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananasUiIcons/replay.png', import.meta.url).href,
		preload: true,
	},

	// PNGs of flat white line art, ~4KB each.
	//
	// Generated from the SAME shapes as the brass set — see design/generate_ui_icons.mjs,
	// which renders both palettes in one pass so the two can never drift apart.
	gbIconMonoMenu: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananasUiIconsMono/menu.png', import.meta.url).href,
		preload: true,
	},
	gbIconMonoMenuExit: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananasUiIconsMono/menuExit.png', import.meta.url).href,
		preload: true,
	},
	gbIconMonoSettings: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananasUiIconsMono/settings.png', import.meta.url).href,
		preload: true,
	},
	gbIconMonoInfo: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananasUiIconsMono/info.png', import.meta.url).href,
		preload: true,
	},
	gbIconMonoPayTable: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananasUiIconsMono/payTable.png', import.meta.url).href,
		preload: true,
	},
	gbIconMonoSoundOn: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananasUiIconsMono/soundOn.png', import.meta.url).href,
		preload: true,
	},
	gbIconMonoSoundOff: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananasUiIconsMono/soundOff.png', import.meta.url).href,
		preload: true,
	},
	gbIconMonoAutoSpin: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananasUiIconsMono/autoSpin.png', import.meta.url).href,
		preload: true,
	},
	gbIconMonoReplay: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananasUiIconsMono/replay.png', import.meta.url).href,
		preload: true,
	},

	gbWIsolde: {
		type: 'sprite',
		src: new URL('../../assets/sprites/bloomSymbols/w_isolde.png', import.meta.url).href,
		preload: true,
	},
	gbS: {
		type: 'sprite',
		src: new URL('../../assets/sprites/bloomSymbols/s.png', import.meta.url).href,
		preload: true,
	},
	gbX: {
		type: 'sprite',
		src: new URL('../../assets/sprites/fangSymbols/x.png', import.meta.url).href,
		preload: true,
	},
	gbP: {
		type: 'sprite',
		src: new URL('../../assets/sprites/fangSymbols/p.png', import.meta.url).href,
		preload: true,
	},
	// The sergeant standing beside the board. Built from the supplied character
	// PSD — see design/extract_monkey_psd.py and design/generate_monkey_spine.mjs.
	// 2026-12-20 the two hostesses (design/build_hostess_rig.py → design/install_hostess_rig.mjs), Spine 4.2,
	// weighted meshes with baked hair / bust / hip springs; components/Hostess.svelte plays them
	vesperHostess: {
		type: 'spine',
		src: {
			atlas: new URL('../../assets/spines/hostess/vesperHostess/vesperHostess.atlas', import.meta.url).href,
			skeleton: new URL('../../assets/spines/hostess/vesperHostess/vesperHostess.json', import.meta.url).href,
			scale: 1,
		},
	},
	isoldeHostess: {
		type: 'spine',
		src: {
			atlas: new URL('../../assets/spines/hostess/isoldeHostess/isoldeHostess.atlas', import.meta.url).href,
			skeleton: new URL('../../assets/spines/hostess/isoldeHostess/isoldeHostess.json', import.meta.url).href,
			scale: 1,
		},
	},
	// Expanding wild: monkey eats a banana and grows to fill the reel
	// Go Bananas jungle backgrounds (SVG-generated ??see design/generate_art.mjs)
	// loading poster (2026-11-15): the cover art, vignette baked in (components/LoadingPoster.svelte)
	loadingPosterBg: { type: 'sprite', src: new URL('../../assets/sprites/fangLoading/poster_bg.webp', import.meta.url).href, preload: true },
	loadingPosterHero: { type: 'sprite', src: new URL('../../assets/sprites/fangLoading/poster_hero.webp', import.meta.url).href, preload: true },
	gbBgBase: {
		type: 'sprite',
		src: new URL('../../assets/sprites/fangIntro/castle_loading_far_v1.png', import.meta.url).href,
		preload: true,
	},
	gbBgFeature: {
		type: 'sprite',
		src: new URL('../../assets/sprites/fangBackground/bg_feature_far_v1.png', import.meta.url).href,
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
	// Win-spray particles. The emitter is handed this whole sheet and gives each
	// particle one random frame out of it, so the ten frames are ten viewing
	// angles of the same banana rather than an animation — see
	// design/pack_banana_particles.mjs.
	//
	// It replaces `coins`, which was SD2_Coin: a Japanese five-yen piece with a
	// Shiba Inu on it, left over from the template this game started from and
	// about as far from a jungle-commando theme as an asset can get.
	winBananas: {
		type: 'spriteSheet',
		src: new URL('../../assets/sprites/fangUi/coins.json', import.meta.url).href,
	},
} as const);
