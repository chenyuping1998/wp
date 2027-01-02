import { liteForHandhelds } from './liteTextures';
// liteForHandhelds: phones/tablets load half-size copies (see liteTextures.ts)
export default liteForHandhelds({
	// the workshop scenes, side props, board props and effect cels (design/build_hotlap_background.py, build_hotlap_fx.py, build_hotlap_ui.py)
	bloomBgMain: { type: 'sprite', src: new URL('../../assets/sprites/bloomBackground/day_main.webp', import.meta.url).href, preload: true },
	bloomBgFgRoxy: { type: 'sprite', src: new URL('../../assets/sprites/bloomBackground/day_fg_roxy.webp', import.meta.url).href, preload: false },
	bloomBgFgJade: { type: 'sprite', src: new URL('../../assets/sprites/bloomBackground/day_fg_jade.webp', import.meta.url).href, preload: false },
	hlLamp: { type: 'sprite', src: new URL('../../assets/sprites/bloomBackground/hl_lamp.webp', import.meta.url).href, preload: true },
	hlHose: { type: 'sprite', src: new URL('../../assets/sprites/bloomBackground/hl_hose.webp', import.meta.url).href, preload: true },
	hlFlag: { type: 'sprite', src: new URL('../../assets/sprites/bloomBackground/hl_flag.webp', import.meta.url).href, preload: true },
	hlFan: { type: 'sprite', src: new URL('../../assets/sprites/bloomBackground/hl_fan.webp', import.meta.url).href, preload: true },
	hlFanBlades: { type: 'sprite', src: new URL('../../assets/sprites/bloomBackground/hl_fan_blades.webp', import.meta.url).href, preload: true },
	hlSteam: { type: 'sprite', src: new URL('../../assets/sprites/bloomBackground/hl_steam.webp', import.meta.url).href, preload: true },
	hlTrack: { type: 'sprite', src: new URL('../../assets/sprites/bloomFx/hl_track.webp', import.meta.url).href, preload: true },
	hlScorch: { type: 'sprite', src: new URL('../../assets/sprites/bloomFx/hl_scorch.webp', import.meta.url).href, preload: true },
	hlBurnPlate: { type: 'sprite', src: new URL('../../assets/sprites/bloomFx/hl_burn_plate.webp', import.meta.url).href, preload: true },
	hlLane: { type: 'sprite', src: new URL('../../assets/sprites/bloomFx/hl_lane.webp', import.meta.url).href, preload: true },
	hlFlame: { type: 'sprite', src: new URL('../../assets/sprites/bloomFx/hl_flame.webp', import.meta.url).href, preload: true },
	hlNitro: { type: 'sprite', src: new URL('../../assets/sprites/bloomFx/hl_nitro.webp', import.meta.url).href, preload: true },
	hlSparks: { type: 'sprite', src: new URL('../../assets/sprites/bloomFx/hl_sparks.webp', import.meta.url).href, preload: true },
	hlSmoke: { type: 'sprite', src: new URL('../../assets/sprites/bloomFx/hl_smoke.webp', import.meta.url).href, preload: true },
	hlBurnout: { type: 'sprite', src: new URL('../../assets/sprites/bloomFx/hl_burnout.webp', import.meta.url).href, preload: true },
	hlOverheat: { type: 'sprite', src: new URL('../../assets/sprites/bloomFx/hl_overheat.webp', import.meta.url).href, preload: true },
	hlExhaust: { type: 'sprite', src: new URL('../../assets/sprites/bloomFx/hl_exhaust.webp', import.meta.url).href, preload: true },
	bloomPotion2: { type: 'sprite', src: new URL('../../assets/sprites/bloomFx/potion_2.webp', import.meta.url).href, preload: true },
	bloomPotion3: { type: 'sprite', src: new URL('../../assets/sprites/bloomFx/potion_3.webp', import.meta.url).href, preload: true },
	bloomPotion5: { type: 'sprite', src: new URL('../../assets/sprites/bloomFx/potion_5.webp', import.meta.url).href, preload: true },
	bloomMagicSmoke: { type: 'sprite', src: new URL('../../assets/sprites/bloomFx/magic_smoke.webp', import.meta.url).href, preload: true },
	// the driver pick cards (DOM, components/ui/HostessPick.svelte reads .src)
	bloomPortraitRoxy: { type: 'sprite', src: new URL('../../assets/sprites/bloomFx/portrait_roxy.webp', import.meta.url).href, preload: false },
	bloomPortraitJade: { type: 'sprite', src: new URL('../../assets/sprites/bloomFx/portrait_jade.webp', import.meta.url).href, preload: false },
	// wp/library/wins/lines/styles, 16 frames of 512 x 128.
	hlIgnition: { type: 'sprite', src: new URL('../../assets/sprites/hotlapFx/fire_beam.webp', import.meta.url).href, preload: true },
	hlCoolant: { type: 'sprite', src: new URL('../../assets/sprites/hotlapFx/ice_beam.webp', import.meta.url).href, preload: true },
	hlLightTrail: { type: 'sprite', src: new URL('../../assets/sprites/hotlapFx/light_trail.webp', import.meta.url).href, preload: true },
	bloomGlow: { type: 'sprite', src: new URL('../../assets/sprites/bloomBackground/glow.webp', import.meta.url).href, preload: true },
	hlIntro1: { type: 'sprite', src: new URL('../../assets/sprites/bloomUi/intro_1.webp', import.meta.url).href, preload: true },
	hlIntro2: { type: 'sprite', src: new URL('../../assets/sprites/bloomUi/intro_2.webp', import.meta.url).href, preload: true },
	hlIntro3: { type: 'sprite', src: new URL('../../assets/sprites/bloomUi/intro_3.webp', import.meta.url).href, preload: true },
	hlInfoHead: { type: 'sprite', src: new URL('../../assets/sprites/bloomUi/info_head.webp', import.meta.url).href, preload: true },
	bloomLogo: { type: 'sprite', src: new URL('../../assets/sprites/bloomUi/logo.webp', import.meta.url).href, preload: true },
	// the symbol rigs (Spine 4.2): win, land, idle, tease (components/FangSymbolWin.svelte)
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
	fangWinWJade: {
		type: 'spine',
		src: {
			atlas: new URL('../../assets/spines/bloomWins/w_jade/w_jade.atlas', import.meta.url).href,
			skeleton: new URL('../../assets/spines/bloomWins/w_jade/w_jade.json', import.meta.url).href,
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
	// board frame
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
	// soft light sheets, tinted and drawn additively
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
	fxGlow: {
		type: 'sprite',
		src: new URL('../../assets/sprites/mummyFx/fx_glow.webp', import.meta.url).href,
		preload: true,
	},
	fxVignette: {
		type: 'sprite',
		src: new URL('../../assets/sprites/mummyFx/fx_vignette.webp', import.meta.url).href,
		preload: true,
	},
	// big-win plaques
	gbWinBannerBig: {
		type: 'sprite',
		src: new URL('../../assets/sprites/bloomUi/win_plate.webp', import.meta.url).href,
	},
	gbWinBannerSuperwin: {
		type: 'sprite',
		src: new URL('../../assets/sprites/bloomUi/win_plate.webp', import.meta.url).href,
	},
	gbWinBannerMega: {
		type: 'sprite',
		src: new URL('../../assets/sprites/bloomUi/win_plate.webp', import.meta.url).href,
	},
	gbWinBannerEpic: {
		type: 'sprite',
		src: new URL('../../assets/sprites/bloomUi/win_plate.webp', import.meta.url).href,
	},
	gbWinBannerMax: {
		type: 'sprite',
		src: new URL('../../assets/sprites/bloomUi/win_plate.webp', import.meta.url).href,
	},
	// free-spin sign and counter plate (no text in the art)
	gbFsSign: {
		type: 'sprite',
		src: new URL('../../assets/sprites/bloomUi/fg_sign.webp', import.meta.url).href,
	},
	gbFsPanel: {
		type: 'sprite',
		src: new URL('../../assets/sprites/bloomUi/fg_panel.webp', import.meta.url).href,
	},
	// symbol stills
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
	gbWJade: {
		type: 'sprite',
		src: new URL('../../assets/sprites/bloomSymbols/w_jade.png', import.meta.url).href,
		preload: true,
	},
	gbS: {
		type: 'sprite',
		src: new URL('../../assets/sprites/bloomSymbols/s.png', import.meta.url).href,
		preload: true,
	},
	// the two drivers (design/hotlap_cast_layers.py, build_hotlap_cast.py): weighted meshes with baked hair and prop springs
	roxyHostess: {
		type: 'spine',
		src: {
			atlas: new URL('../../assets/spines/hostess/roxyHostess/roxyHostess.atlas', import.meta.url).href,
			skeleton: new URL('../../assets/spines/hostess/roxyHostess/roxyHostess.json', import.meta.url).href,
			scale: 1,
		},
	},
	jadeHostess: {
		type: 'spine',
		src: {
			atlas: new URL('../../assets/spines/hostess/jadeHostess/jadeHostess.atlas', import.meta.url).href,
			skeleton: new URL('../../assets/spines/hostess/jadeHostess/jadeHostess.json', import.meta.url).href,
			scale: 1,
		},
	},
	// loading poster (components/LoadingPoster.svelte)
	loadingPosterBg: { type: 'sprite', src: new URL('../../assets/sprites/fangLoading/poster_bg.webp', import.meta.url).href, preload: true },
	loadingPosterBgTall: { type: 'sprite', src: new URL('../../assets/sprites/fangLoading/poster_bg_tall.webp', import.meta.url).href, preload: true },
	loadingPosterHero: { type: 'sprite', src: new URL('../../assets/sprites/fangLoading/poster_hero.webp', import.meta.url).href, preload: true },
	// win-spray wheels: one sheet, each particle takes a random frame (components/WinCoins.svelte)
	winBananas: {
		type: 'spriteSheet',
		src: new URL('../../assets/sprites/fangUi/coins.json', import.meta.url).href,
	},
} as const);
