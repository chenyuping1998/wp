import { liteForHandhelds } from './liteTextures';

// liteForHandhelds: phones/tablets load half-size copies (see liteTextures.ts)
export default liteForHandhelds({
	// SCARLET DRAW art (2027-01-01): design/scarlet/build_*.py cut every picture from proposals/ScarletDraw西部女槍手/cels

	// the town square at dusk, its two free-spin views and the parts that move in front of them (components/WestScene.svelte)
	sdBgMain: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/scene/bg_main.webp', import.meta.url).href, preload: true },
	sdBgFgScarlett: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/scene/bg_fg_scarlett.webp', import.meta.url).href, preload: false },
	sdBgFgDelilah: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/scene/bg_fg_delilah.webp', import.meta.url).href, preload: false },
	sdLantern: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/scene/lantern.webp', import.meta.url).href, preload: true },
	sdWindmill: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/scene/windmill.webp', import.meta.url).href, preload: true },
	sdWindmillTail: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/scene/windmill_tail.webp', import.meta.url).href, preload: true },
	sdDoorL: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/scene/door_l.webp', import.meta.url).href, preload: true },
	sdDoorR: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/scene/door_r.webp', import.meta.url).href, preload: true },
	sdDoorRoom: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/scene/door_room.webp', import.meta.url).href, preload: true },
	// the opening: the saloon from across the street (components/SaloonEntry.svelte)
	sdSaloonSky: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/scene/saloon_sky.webp', import.meta.url).href, preload: true },
	sdSaloonWall: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/scene/saloon_wall.webp', import.meta.url).href, preload: true },
	sdSaloonPorch: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/scene/saloon_porch.webp', import.meta.url).href, preload: true },
	sdSaloonInside: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/scene/saloon_inside.webp', import.meta.url).href, preload: true },
	sdSaloonLeaf: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/scene/saloon_leaf.webp', import.meta.url).href, preload: true },
	sdBanner: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/scene/banner.webp', import.meta.url).href, preload: true },
	sdHitch: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/scene/hitch.webp', import.meta.url).href, preload: true },
	sdTumbleweed: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/scene/tumbleweed.webp', import.meta.url).href, preload: true },
	sdDust: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/scene/dust.webp', import.meta.url).href, preload: true },
	sdSunbeam: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/scene/sunbeam.webp', import.meta.url).href, preload: true },
	sdSign: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/scene/sign.webp', import.meta.url).href, preload: true },
	sdFlame: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/scene/flame.webp', import.meta.url).href, preload: true },

	// frame and reel symbols; posters by face value (game/utils.ts posterArt)
	gbFrameBg: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/frame/frame_bg.webp', import.meta.url).href, preload: true },
	gbFrameEdge: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/frame/frame_edge.webp', import.meta.url).href, preload: true },
	gbH1: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/symbols/h1.webp', import.meta.url).href, preload: true },
	gbH2: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/symbols/h2.webp', import.meta.url).href, preload: true },
	gbH3: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/symbols/h3.webp', import.meta.url).href, preload: true },
	gbH4: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/symbols/h4.webp', import.meta.url).href, preload: true },
	gbL1: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/symbols/l1.webp', import.meta.url).href, preload: true },
	gbL2: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/symbols/l2.webp', import.meta.url).href, preload: true },
	gbL3: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/symbols/l3.webp', import.meta.url).href, preload: true },
	gbL4: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/symbols/l4.webp', import.meta.url).href, preload: true },
	gbL5: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/symbols/l5.webp', import.meta.url).href, preload: true },
	gbS: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/symbols/s.webp', import.meta.url).href, preload: true },
	gbW: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/symbols/w.webp', import.meta.url).href, preload: true },
	gbWDelilah: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/symbols/w_delilah.webp', import.meta.url).href, preload: true },
	gbB1: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/symbols/b1.webp', import.meta.url).href, preload: true },
	gbB2: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/symbols/b2.webp', import.meta.url).href, preload: true },
	gbB3: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/symbols/b3.webp', import.meta.url).href, preload: true },

	// symbol rigs: win / land / idle / tease (design/scarlet/build_symbols.py)
	fangWinH1: {
		type: 'spine',
		src: {
			atlas: new URL('../../assets/spines/scarletSymbols/h1/h1.atlas', import.meta.url).href,
			skeleton: new URL('../../assets/spines/scarletSymbols/h1/h1.json', import.meta.url).href,
		},
		preload: true,
	},
	fangWinH2: {
		type: 'spine',
		src: {
			atlas: new URL('../../assets/spines/scarletSymbols/h2/h2.atlas', import.meta.url).href,
			skeleton: new URL('../../assets/spines/scarletSymbols/h2/h2.json', import.meta.url).href,
		},
		preload: true,
	},
	fangWinH3: {
		type: 'spine',
		src: {
			atlas: new URL('../../assets/spines/scarletSymbols/h3/h3.atlas', import.meta.url).href,
			skeleton: new URL('../../assets/spines/scarletSymbols/h3/h3.json', import.meta.url).href,
		},
		preload: true,
	},
	fangWinH4: {
		type: 'spine',
		src: {
			atlas: new URL('../../assets/spines/scarletSymbols/h4/h4.atlas', import.meta.url).href,
			skeleton: new URL('../../assets/spines/scarletSymbols/h4/h4.json', import.meta.url).href,
		},
		preload: true,
	},
	fangWinW: {
		type: 'spine',
		src: {
			atlas: new URL('../../assets/spines/scarletSymbols/w/w.atlas', import.meta.url).href,
			skeleton: new URL('../../assets/spines/scarletSymbols/w/w.json', import.meta.url).href,
		},
		preload: true,
	},
	fangWinS: {
		type: 'spine',
		src: {
			atlas: new URL('../../assets/spines/scarletSymbols/s/s.atlas', import.meta.url).href,
			skeleton: new URL('../../assets/spines/scarletSymbols/s/s.json', import.meta.url).href,
		},
		preload: true,
	},
	fangWinL1: {
		type: 'spine',
		src: {
			atlas: new URL('../../assets/spines/scarletSymbols/l1/l1.atlas', import.meta.url).href,
			skeleton: new URL('../../assets/spines/scarletSymbols/l1/l1.json', import.meta.url).href,
		},
		preload: true,
	},
	fangWinL2: {
		type: 'spine',
		src: {
			atlas: new URL('../../assets/spines/scarletSymbols/l2/l2.atlas', import.meta.url).href,
			skeleton: new URL('../../assets/spines/scarletSymbols/l2/l2.json', import.meta.url).href,
		},
		preload: true,
	},
	fangWinL3: {
		type: 'spine',
		src: {
			atlas: new URL('../../assets/spines/scarletSymbols/l3/l3.atlas', import.meta.url).href,
			skeleton: new URL('../../assets/spines/scarletSymbols/l3/l3.json', import.meta.url).href,
		},
		preload: true,
	},
	fangWinL4: {
		type: 'spine',
		src: {
			atlas: new URL('../../assets/spines/scarletSymbols/l4/l4.atlas', import.meta.url).href,
			skeleton: new URL('../../assets/spines/scarletSymbols/l4/l4.json', import.meta.url).href,
		},
		preload: true,
	},
	fangWinL5: {
		type: 'spine',
		src: {
			atlas: new URL('../../assets/spines/scarletSymbols/l5/l5.atlas', import.meta.url).href,
			skeleton: new URL('../../assets/spines/scarletSymbols/l5/l5.json', import.meta.url).href,
		},
		preload: true,
	},
	fangWinWDelilah: {
		type: 'spine',
		src: {
			atlas: new URL('../../assets/spines/scarletSymbols/w_delilah/w_delilah.atlas', import.meta.url).href,
			skeleton: new URL('../../assets/spines/scarletSymbols/w_delilah/w_delilah.json', import.meta.url).href,
		},
		preload: true,
	},

	// pieces of the bounty features (components/ShowdownLayer.svelte, Cylinder.svelte)
	sdTally: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/play/tally.webp', import.meta.url).href, preload: true },
	sdHoldRing: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/play/hold_ring.webp', import.meta.url).href, preload: true },
	sdHole: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/play/hole.webp', import.meta.url).href, preload: true },
	sdTorn: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/play/torn.webp', import.meta.url).href, preload: true },
	sdCylinder: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/play/cylinder.webp', import.meta.url).href, preload: true },
	sdBullet: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/play/bullet.webp', import.meta.url).href, preload: true },
	sdCasing: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/play/casing.webp', import.meta.url).href, preload: true },
	sdLasso: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/play/lasso.webp', import.meta.url).href, preload: true },
	sdNoonLane: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/play/noon_lane.webp', import.meta.url).href, preload: true },

	// effect cels, 4 x 4 = 16 frames each (components/Cel.svelte), and the soft glow every light uses
	sdSmoke: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/fx/smoke.webp', import.meta.url).href, preload: true },
	sdMuzzle: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/fx/muzzle.webp', import.meta.url).href, preload: true },
	sdLevel: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/fx/level.webp', import.meta.url).href, preload: true },
	sdDustLand: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/fx/dust_land.webp', import.meta.url).href, preload: true },
	sdBurst: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/fx/burst.webp', import.meta.url).href, preload: true },
	sdCrumple: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/fx/crumple.webp', import.meta.url).href, preload: true },
	sdHitPaper: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/fx/hit_paper.webp', import.meta.url).href, preload: true },
	sdDustWall: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/fx/dust_wall.webp', import.meta.url).href, preload: true },
	sdChips: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/fx/chips.webp', import.meta.url).href, preload: true },
	sdSplit: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/fx/split.webp', import.meta.url).href, preload: true },
	sdTracer: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/fx/tracer.webp', import.meta.url).href, preload: true },
	bloomGlow: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/fx/glow.webp', import.meta.url).href, preload: true },
	fxGlow: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/fx/glow.webp', import.meta.url).href, preload: true },
	winBananas: { type: 'spriteSheet', src: new URL('../../assets/sprites/scarlet/fx/coins.json', import.meta.url).href },

	// big-win plaques, free-spin sign and counter
	gbWinBannerBig: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/ui/banner_big.webp', import.meta.url).href, preload: false },
	gbWinBannerSuperwin: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/ui/banner_super.webp', import.meta.url).href, preload: false },
	gbWinBannerMega: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/ui/banner_mega.webp', import.meta.url).href, preload: false },
	gbWinBannerEpic: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/ui/banner_epic.webp', import.meta.url).href, preload: false },
	gbWinBannerMax: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/ui/banner_max.webp', import.meta.url).href, preload: false },
	gbFsSign: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/ui/fs_sign.webp', import.meta.url).href, preload: false },
	gbFsPanel: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/ui/fs_counter.webp', import.meta.url).href, preload: false },

	// loading screen: poster, logo, the cartridge belt that loads round by round, the three cards
	loadingPosterBg: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/ui/loading_wide.webp', import.meta.url).href, preload: true },
	sdLoadingTall: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/ui/loading_tall.webp', import.meta.url).href, preload: true },
	loadingPosterHero: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/ui/poster_hero.webp', import.meta.url).href, preload: true },
	bloomLogo: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/ui/logo.webp', import.meta.url).href, preload: true },
	sdBelt: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/ui/belt.webp', import.meta.url).href, preload: true },
	sdBulletUp: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/ui/bullet_up.webp', import.meta.url).href, preload: true },
	sdIntro1: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/ui/intro_1.webp', import.meta.url).href, preload: true },
	sdIntro2: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/ui/intro_2.webp', import.meta.url).href, preload: true },
	sdIntro3: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/ui/intro_3.webp', import.meta.url).href, preload: true },

	// the gunslinger cards (DOM, components/ui/HostessPick.svelte reads .src)
	sdCardScarlett: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/ui/card_scarlett.webp', import.meta.url).href, preload: false },
	sdCardDelilah: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/ui/card_delilah.webp', import.meta.url).href, preload: false },
	bloomPortraitScarlett: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/ui/portrait_scarlett.webp', import.meta.url).href, preload: false },
	bloomPortraitDelilah: { type: 'sprite', src: new URL('../../assets/sprites/scarlet/ui/portrait_delilah.webp', import.meta.url).href, preload: false },

	// the two gunslingers (design/scarlet/build_cast.py), Spine 4.2; components/Hostess.svelte plays them
	scarlettHostess: {
		type: 'spine',
		src: {
			atlas: new URL('../../assets/spines/hostess/scarlettHostess/scarlettHostess.atlas', import.meta.url).href,
			skeleton: new URL('../../assets/spines/hostess/scarlettHostess/scarlettHostess.json', import.meta.url).href,
			scale: 1,
		},
	},
	delilahHostess: {
		type: 'spine',
		src: {
			atlas: new URL('../../assets/spines/hostess/delilahHostess/delilahHostess.atlas', import.meta.url).href,
			skeleton: new URL('../../assets/spines/hostess/delilahHostess/delilahHostess.json', import.meta.url).href,
			scale: 1,
		},
	},

	// win light sequences rendered in Blender (wp/tools/winline-fx)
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
	fxVignette: {
		type: 'sprite',
		src: new URL('../../assets/sprites/mummyFx/fx_vignette.webp', import.meta.url).href,
		preload: true,
	},

	// bet bar

} as const);
