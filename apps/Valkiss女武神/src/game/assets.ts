import { liteForHandhelds } from './liteTextures';
// liteForHandhelds: phones/tablets load half-size copies (see liteTextures.ts)
export default liteForHandhelds({
	// the terrace scenes, side props, board props and effect cels (design/build_valkiss_background.py, build_valkiss_fx.py, build_valkiss_ui.py)
	bloomBgMain: { type: 'sprite', src: new URL('../../assets/sprites/bloomBackground/day_main.webp', import.meta.url).href, preload: true },
	bloomBgFgSigrun: { type: 'sprite', src: new URL('../../assets/sprites/bloomBackground/day_fg_sigrun.webp', import.meta.url).href, preload: false },
	bloomBgFgFreya: { type: 'sprite', src: new URL('../../assets/sprites/bloomBackground/day_fg_freya.webp', import.meta.url).href, preload: false },
	vkBanner: { type: 'sprite', src: new URL('../../assets/sprites/bloomBackground/vk_banner.webp', import.meta.url).href, preload: true },
	vkBell: { type: 'sprite', src: new URL('../../assets/sprites/bloomBackground/vk_bell.webp', import.meta.url).href, preload: true },
	vkCloudFar: { type: 'sprite', src: new URL('../../assets/sprites/bloomBackground/vk_cloud_far.webp', import.meta.url).href, preload: true },
	vkCloudNear: { type: 'sprite', src: new URL('../../assets/sprites/bloomBackground/vk_cloud_near.webp', import.meta.url).href, preload: true },
	vkFeather0: { type: 'sprite', src: new URL('../../assets/sprites/bloomBackground/vk_feather_0.webp', import.meta.url).href, preload: true },
	vkFeather1: { type: 'sprite', src: new URL('../../assets/sprites/bloomBackground/vk_feather_1.webp', import.meta.url).href, preload: true },
	vkFeather2: { type: 'sprite', src: new URL('../../assets/sprites/bloomBackground/vk_feather_2.webp', import.meta.url).href, preload: true },
	vkFeather3: { type: 'sprite', src: new URL('../../assets/sprites/bloomBackground/vk_feather_3.webp', import.meta.url).href, preload: true },
	vkFeather4: { type: 'sprite', src: new URL('../../assets/sprites/bloomBackground/vk_feather_4.webp', import.meta.url).href, preload: true },
	vkFeather5: { type: 'sprite', src: new URL('../../assets/sprites/bloomBackground/vk_feather_5.webp', import.meta.url).href, preload: true },
	vkSpear: { type: 'sprite', src: new URL('../../assets/sprites/bloomFx/vk_spear.webp', import.meta.url).href, preload: true },
	vkLane: { type: 'sprite', src: new URL('../../assets/sprites/bloomFx/vk_lane.webp', import.meta.url).href, preload: true },
	vkLink: { type: 'sprite', src: new URL('../../assets/sprites/bloomFx/vk_link.webp', import.meta.url).href, preload: true },
	vkTrail: { type: 'sprite', src: new URL('../../assets/sprites/bloomFx/vk_c_trail.webp', import.meta.url).href, preload: true },
	vkImpact: { type: 'sprite', src: new URL('../../assets/sprites/bloomFx/vk_c_impact.webp', import.meta.url).href, preload: true },
	vkSlam: { type: 'sprite', src: new URL('../../assets/sprites/bloomFx/vk_c_slam.webp', import.meta.url).href, preload: true },
	vkLock: { type: 'sprite', src: new URL('../../assets/sprites/bloomFx/vk_c_lock.webp', import.meta.url).href, preload: true },
	vkFlame: { type: 'sprite', src: new URL('../../assets/sprites/bloomFx/vk_c_flame.webp', import.meta.url).href, preload: true },
	vkBurst: { type: 'sprite', src: new URL('../../assets/sprites/bloomFx/vk_c_burst.webp', import.meta.url).href, preload: true },
	vkWings: { type: 'sprite', src: new URL('../../assets/sprites/bloomFx/vk_c_wings.webp', import.meta.url).href, preload: true },
	vkDoor: { type: 'sprite', src: new URL('../../assets/sprites/valkissFx/door.webp', import.meta.url).href, preload: true },
	vkFan: { type: 'sprite', src: new URL('../../assets/sprites/valkissFx/fan.webp', import.meta.url).href, preload: true },
	vkCloud: { type: 'sprite', src: new URL('../../assets/sprites/valkissFx/cloud.webp', import.meta.url).href, preload: true },
	vkIntro1: { type: 'sprite', src: new URL('../../assets/sprites/bloomUi/intro_1.webp', import.meta.url).href, preload: true },
	vkIntro2: { type: 'sprite', src: new URL('../../assets/sprites/bloomUi/intro_2.webp', import.meta.url).href, preload: true },
	vkIntro3: { type: 'sprite', src: new URL('../../assets/sprites/bloomUi/intro_3.webp', import.meta.url).href, preload: true },
	vkInfoHead: { type: 'sprite', src: new URL('../../assets/sprites/bloomUi/info_head.webp', import.meta.url).href, preload: true },
	bloomPotion2: { type: 'sprite', src: new URL('../../assets/sprites/bloomFx/potion_2.webp', import.meta.url).href, preload: true },
	bloomPotion3: { type: 'sprite', src: new URL('../../assets/sprites/bloomFx/potion_3.webp', import.meta.url).href, preload: true },
	bloomPotion5: { type: 'sprite', src: new URL('../../assets/sprites/bloomFx/potion_5.webp', import.meta.url).href, preload: true },
	// the valkyrie pick cards (DOM, components/ui/HostessPick.svelte reads .src)
	bloomPortraitSigrun: { type: 'sprite', src: new URL('../../assets/sprites/bloomFx/portrait_sigrun.webp', import.meta.url).href, preload: false },
	bloomPortraitFreya: { type: 'sprite', src: new URL('../../assets/sprites/bloomFx/portrait_freya.webp', import.meta.url).href, preload: false },
	bloomGlow: { type: 'sprite', src: new URL('../../assets/sprites/bloomBackground/glow.webp', import.meta.url).href, preload: true },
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
	fangWinWFreya: {
		type: 'spine',
		src: {
			atlas: new URL('../../assets/spines/bloomWins/w_freya/w_freya.atlas', import.meta.url).href,
			skeleton: new URL('../../assets/spines/bloomWins/w_freya/w_freya.json', import.meta.url).href,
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
	gbWFreya: {
		type: 'sprite',
		src: new URL('../../assets/sprites/bloomSymbols/w_freya.png', import.meta.url).href,
		preload: true,
	},
	gbS: {
		type: 'sprite',
		src: new URL('../../assets/sprites/bloomSymbols/s.png', import.meta.url).href,
		preload: true,
	},
	// the two valkyries (design/valkiss_cast_layers.py, build_valkiss_cast.py): weighted meshes with baked hair and prop springs
	sigrunHostess: {
		type: 'spine',
		src: {
			atlas: new URL('../../assets/spines/hostess/sigrunHostess/sigrunHostess.atlas', import.meta.url).href,
			skeleton: new URL('../../assets/spines/hostess/sigrunHostess/sigrunHostess.json', import.meta.url).href,
			scale: 1,
		},
	},
	freyaHostess: {
		type: 'spine',
		src: {
			atlas: new URL('../../assets/spines/hostess/freyaHostess/freyaHostess.atlas', import.meta.url).href,
			skeleton: new URL('../../assets/spines/hostess/freyaHostess/freyaHostess.json', import.meta.url).href,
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
