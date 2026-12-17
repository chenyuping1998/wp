export default {
	// anticipation column and big-win backdrop in this game's theme, rendered in Blender (render_feature_fx.py)
	// symbol win overlays rendered in Blender (render_overlay_fx.py), drawn over the mesh acts
	symOverlayH1: { type: 'sprite', src: new URL('../../assets/sprites/blenderFx/overlay_h1.webp', import.meta.url).href, preload: true },
	symOverlayH2: { type: 'sprite', src: new URL('../../assets/sprites/blenderFx/overlay_h2.webp', import.meta.url).href, preload: true },
	symOverlayH3: { type: 'sprite', src: new URL('../../assets/sprites/blenderFx/overlay_h3.webp', import.meta.url).href, preload: true },
	symOverlayH4: { type: 'sprite', src: new URL('../../assets/sprites/blenderFx/overlay_h4.webp', import.meta.url).href, preload: true },
	symOverlayW: { type: 'sprite', src: new URL('../../assets/sprites/blenderFx/overlay_w.webp', import.meta.url).href, preload: true },
	symOverlayS: { type: 'sprite', src: new URL('../../assets/sprites/blenderFx/overlay_s.webp', import.meta.url).href, preload: true },
	// symbol win acts built in Blender from the symbol layers (render_acts.py GoBananeon / GoBanalchemy)
	symWinH1: { type: 'sprite', src: new URL('../../assets/sprites/symbolActs/h1_win.webp', import.meta.url).href, preload: true },
	symWinH2: { type: 'sprite', src: new URL('../../assets/sprites/symbolActs/h2_win.webp', import.meta.url).href, preload: true },
	symWinH3: { type: 'sprite', src: new URL('../../assets/sprites/symbolActs/h3_win.webp', import.meta.url).href, preload: true },
	symWinH4: { type: 'sprite', src: new URL('../../assets/sprites/symbolActs/h4_win.webp', import.meta.url).href, preload: true },
	symWinW: { type: 'sprite', src: new URL('../../assets/sprites/symbolActs/w_win.webp', import.meta.url).href, preload: true },
	symWinS: { type: 'sprite', src: new URL('../../assets/sprites/symbolActs/s_win.webp', import.meta.url).href, preload: true },
	symWinL1: { type: 'sprite', src: new URL('../../assets/sprites/symbolActs/l1_win.webp', import.meta.url).href, preload: true },
	symWinL2: { type: 'sprite', src: new URL('../../assets/sprites/symbolActs/l2_win.webp', import.meta.url).href, preload: true },
	symWinL3: { type: 'sprite', src: new URL('../../assets/sprites/symbolActs/l3_win.webp', import.meta.url).href, preload: true },
	symWinL4: { type: 'sprite', src: new URL('../../assets/sprites/symbolActs/l4_win.webp', import.meta.url).href, preload: true },
	symWinL5: { type: 'sprite', src: new URL('../../assets/sprites/symbolActs/l5_win.webp', import.meta.url).href, preload: true },
	fxTease: { type: 'sprite', src: new URL('../../assets/sprites/blenderFx/fx_tease.webp', import.meta.url).href, preload: true },
	neonRain: { type: 'sprite', src: new URL('../../assets/sprites/blenderFx/rain.webp', import.meta.url).href, preload: true },
	fxBigWin: { type: 'sprite', src: new URL('../../assets/sprites/blenderFx/fx_bigwin.webp', import.meta.url).href, preload: true },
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
		src: new URL('../../assets/sprites/goBananasFrame/frame_bg.png', import.meta.url).href,
		preload: true,
	},
	gbFrameEdge: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananasFrame/frame_edge.png', import.meta.url).href,
		preload: true,
	},
	// soft-falloff FX textures (design/generate_fx_textures.mjs) — every particle
	// in the game is one of these, tinted and drawn additively
	fxGlow: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananasFx/fx_glow.png', import.meta.url).href,
		preload: true,
	},
	fxStar: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananasFx/fx_star.png', import.meta.url).href,
		preload: true,
	},
	fxStreak: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananasFx/fx_streak.png', import.meta.url).href,
		preload: true,
	},
	fxLeaf: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananasFx/fx_leaf.png', import.meta.url).href,
		preload: true,
	},
	fxVignette: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananasFx/fx_vignette.png', import.meta.url).href,
		preload: true,
	},
	// bet-bar readout plate: chrome bezel + neon tube + dark glass, same material
	// as the reel housing (design/build_neon_ui_v2.py)
	gbUiTicker: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananasUi/ticker_plate.png', import.meta.url).href,
		preload: true,
	},
	gbUiBuyBonus: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananasUi/buybonus_plate.png', import.meta.url).href,
		preload: true,
	},
	// The platform skin's Buy Bonus: a slab of the royals' stone, and the same
	// slab splitting for the hover layer. See design/generate_ui_plates.mjs.
	// the plate charged up, drawn additively over it while hovered (uiTheme)
	gbUiBuyBonusLit: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananasUi/buybonus_plate_lit.png', import.meta.url).href,
	},
	gbUiBuyBonusStone: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananasUi/buybonus_stone.png', import.meta.url).href,
		preload: true,
	},
	gbUiBuyBonusStoneLit: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananasUi/buybonus_stone_lit.png', import.meta.url).href,
		preload: true,
	},
	// chrome + neon win-tier plaques (design/build_neon_ui_v2.py)
	gbWinBannerBig: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananasWinBanners/big.png', import.meta.url).href,
	},
	gbWinBannerSuperwin: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananasWinBanners/superwin.png', import.meta.url).href,
	},
	gbWinBannerMega: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananasWinBanners/mega.png', import.meta.url).href,
	},
	gbWinBannerEpic: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananasWinBanners/epic.png', import.meta.url).href,
	},
	gbWinBannerMax: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananasWinBanners/max.png', import.meta.url).href,
	},
	// jungle-military plank sign for the free-spin intro/outro boards and the
	// counter plaque (text is drawn by the frontend — language-neutral art)
	gbFsSign: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananasFrame/fs_sign.png', import.meta.url).href,
	},
	gbFsPanel: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananasFrame/fs_counter_panel.png', import.meta.url).href,
	},
	// the blast ladder's charge cells on the counter (design/build_neon_ui_v2.py)
	gbLadderLit: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananasUi/ladder_stick_lit.png', import.meta.url).href,
	},
	gbLadderOff: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananasUi/ladder_stick_off.png', import.meta.url).href,
	},
	// Go Bananas symbol art (SVG-generated PNGs ??see design/generate_art.mjs)
	// Mesh-win layers (design/make_symbol_layers.mjs, drawn by SymbolMeshWin).
	// CUT symbols carry plate / subject / shadow / sheen; PANEL symbols glow /
	// sheen over their own sprite.
	gbH3Glow: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonSymbolsV4/h3_glow.png', import.meta.url).href,
		preload: true,
	},
	gbH3Subject: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonSymbolsV4/h3_subject.png', import.meta.url).href,
		preload: true,
	},
	gbH3Shadow: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonSymbolsV4/h3_shadow.png', import.meta.url).href,
		preload: true,
	},
	gbH3Sheen: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonSymbolsV4/h3_sheen.png', import.meta.url).href,
		preload: true,
	},
	gbL1Glow: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonSymbolsV4/l1_glow.png', import.meta.url).href,
		preload: true,
	},
	gbL1Sheen: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonSymbolsV4/l1_sheen.png', import.meta.url).href,
		preload: true,
	},
	gbL2Glow: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonSymbolsV4/l2_glow.png', import.meta.url).href,
		preload: true,
	},
	gbL2Sheen: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonSymbolsV4/l2_sheen.png', import.meta.url).href,
		preload: true,
	},
	gbL3Glow: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonSymbolsV4/l3_glow.png', import.meta.url).href,
		preload: true,
	},
	gbL3Sheen: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonSymbolsV4/l3_sheen.png', import.meta.url).href,
		preload: true,
	},
	gbL4Glow: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonSymbolsV4/l4_glow.png', import.meta.url).href,
		preload: true,
	},
	gbL4Sheen: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonSymbolsV4/l4_sheen.png', import.meta.url).href,
		preload: true,
	},
	gbL5Glow: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonSymbolsV4/l5_glow.png', import.meta.url).href,
		preload: true,
	},
	gbL5Sheen: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonSymbolsV4/l5_sheen.png', import.meta.url).href,
		preload: true,
	},
	gbH1Glow: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonSymbolsV4/h1_glow.png', import.meta.url).href,
		preload: true,
	},
	gbH1Sheen: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonSymbolsV4/h1_sheen.png', import.meta.url).href,
		preload: true,
	},
	gbH2Glow: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonSymbolsV4/h2_glow.png', import.meta.url).href,
		preload: true,
	},
	gbH2Sheen: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonSymbolsV4/h2_sheen.png', import.meta.url).href,
		preload: true,
	},
	gbH4Glow: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonSymbolsV4/h4_glow.png', import.meta.url).href,
		preload: true,
	},
	gbH4Sheen: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonSymbolsV4/h4_sheen.png', import.meta.url).href,
		preload: true,
	},
	gbWGlow: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonSymbolsV4/w_glow.png', import.meta.url).href,
		preload: true,
	},
	gbWSheen: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonSymbolsV4/w_sheen.png', import.meta.url).href,
		preload: true,
	},
	gbSGlow: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonSymbolsV4/s_glow.png', import.meta.url).href,
		preload: true,
	},
	gbSSheen: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonSymbolsV4/s_sheen.png', import.meta.url).href,
		preload: true,
	},
	gbBGlow: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonSymbolsV4/b_glow.png', import.meta.url).href,
		preload: true,
	},
	gbBSheen: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonSymbolsV4/b_sheen.png', import.meta.url).href,
		preload: true,
	},
	// the hold-and-spin coin's landing mesh (meshWin/coinP.ts P_LAND)
	gbPGlow: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonSymbolsV4/p_glow.png', import.meta.url).href,
		preload: true,
	},
	gbPSheen: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonSymbolsV4/p_sheen.png', import.meta.url).href,
		preload: true,
	},
	gbH1: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonSymbolsV4/h1.png', import.meta.url).href,
		preload: true,
	},
	gbH2: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonSymbolsV4/h2.png', import.meta.url).href,
		preload: true,
	},
	// The dynamite PROP — a transparent cut-out, deliberately not gbH2.
	//
	// The transition drop and the win-line runners both draw a dynamite over the
	// live board, and both used gbH2. In gen-2 that symbol is an opaque riveted
	// plate, so what actually fell down the screen was a tile complete with bezel
	// and rivets. See design/generate_symbols_gen2.mjs for where this is cut.
	gbDynamite: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonSymbolsV4/dynamite.png', import.meta.url).href,
		preload: true,
	},
	gbH3: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonSymbolsV4/h3.png', import.meta.url).href,
		preload: true,
	},
	gbH4: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonSymbolsV4/h4.png', import.meta.url).href,
		preload: true,
	},
	gbL1: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonSymbolsV4/l1.png', import.meta.url).href,
		preload: true,
	},
	gbL2: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonSymbolsV4/l2.png', import.meta.url).href,
		preload: true,
	},
	gbL3: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonSymbolsV4/l3.png', import.meta.url).href,
		preload: true,
	},
	gbL4: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonSymbolsV4/l4.png', import.meta.url).href,
		preload: true,
	},
	gbL5: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonSymbolsV4/l5.png', import.meta.url).href,
		preload: true,
	},
	gbW: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonSymbolsV4/w.png', import.meta.url).href,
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
	// Neon bet bar (design/build_neon_ui_v2.py, 2026-10-31): chrome discs, the
	// magenta spin plate, the strip, and the mono icons relit as neon tubes.
	gbUiNeonButton: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonUi/button.png', import.meta.url).href,
		preload: true,
	},
	gbUiNeonButtonOn: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonUi/button_on.png', import.meta.url).href,
		preload: true,
	},
	gbUiNeonSpinPlate: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonUi/spin_plate.png', import.meta.url).href,
		preload: true,
	},
	gbUiNeonBarStrip: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonUi/bar_strip.png', import.meta.url).href,
		preload: true,
	},
	gbIconNeonMenu: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonUiIcons/menu.png', import.meta.url).href,
		preload: true,
	},
	gbIconNeonMenuExit: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonUiIcons/menuExit.png', import.meta.url).href,
		preload: true,
	},
	gbIconNeonSettings: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonUiIcons/settings.png', import.meta.url).href,
		preload: true,
	},
	gbIconNeonInfo: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonUiIcons/info.png', import.meta.url).href,
		preload: true,
	},
	gbIconNeonPayTable: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonUiIcons/payTable.png', import.meta.url).href,
		preload: true,
	},
	gbIconNeonSoundOn: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonUiIcons/soundOn.png', import.meta.url).href,
		preload: true,
	},
	gbIconNeonSoundOff: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonUiIcons/soundOff.png', import.meta.url).href,
		preload: true,
	},
	gbIconNeonAutoSpin: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonUiIcons/autoSpin.png', import.meta.url).href,
		preload: true,
	},
	gbIconNeonReplay: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonUiIcons/replay.png', import.meta.url).href,
		preload: true,
	},
	gbIconNeonIncrease: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonUiIcons/increase.png', import.meta.url).href,
		preload: true,
	},
	gbIconNeonDecrease: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonUiIcons/decrease.png', import.meta.url).href,
		preload: true,
	},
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

	gbS: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonSymbolsV4/s.png', import.meta.url).href,
		preload: true,
	},
	// The Dynamite: a bundle of sticks bound short with a lit fuse arcing out of
	// it. The arcing fuse is deliberate — it is the one shape in the set that has
	// a line leaving the silhouette, which is what keeps it from reading as the
	// golden-banana Scatter at 140px.
	gbB: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonSymbolsV4/b.png', import.meta.url).href,
		preload: true,
	},
	gbX: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonSymbolsV4/x.png', import.meta.url).href,
		preload: true,
	},
	gbP: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananeonSymbolsV4/p.png', import.meta.url).href,
		preload: true,
	},
	// The sergeant standing beside the board. Built from the supplied character
	// PSD — see design/extract_monkey_psd.py and design/generate_monkey_spine.mjs.
	gbMonkey: {
		type: 'spine',
		src: {
			atlas: new URL('../../assets/spines/goBananasMonkey/monkey.atlas', import.meta.url).href,
			skeleton: `${new URL('../../assets/spines/goBananasMonkey/monkey.json', import.meta.url).href}?v=club-motion-v1`,
			scale: 1,
		},
	},
	// Expanding wild: monkey eats a banana and grows to fill the reel
	// Go Bananas jungle backgrounds (SVG-generated ??see design/generate_art.mjs)
	loadingHero: { type: 'sprite', src: new URL('../../assets/sprites/neonLoading/poster_hero.webp', import.meta.url).href, preload: true },
	gbBgBase: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananasBackground/bg_base.png', import.meta.url).href,
		preload: true,
	},
	gbBgFeature: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananasBackground/bg_feature.png', import.meta.url).href,
		preload: true,
	},
	gbBgHoldAndSpin: {
		type: 'sprite',
		src: new URL('../../assets/sprites/goBananasBackground/bg_holdandspin.png', import.meta.url).href,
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
	// particle one random frame out of it, so the ten frames are ten notes
	// rather than an animation.
	//
	// Neon-tube music notes (2026-10-25, design/pack_note_particles.mjs): the
	// boombox's music in the four high symbols' colours, glow baked in. The
	// bananas (goBananasWinBananas) are still on disk: point this key back at
	// them to undo.
	winNotes: {
		type: 'spriteSheet',
		src: new URL('../../assets/sprites/goBananeonWinNotes/notes.json', import.meta.url).href,
	},
} as const;
