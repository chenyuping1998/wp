export default {
	// 2026-11-05 UI art delivery (design/source-ui-1104, request design/ART_REQUEST_2026-11-04.md)
	ssBoardFrame: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftUi1104/board_frame.webp', import.meta.url).href },
	ssBoardFrameFg: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftUi1104/board_frame_fg.webp', import.meta.url).href },
	ssLogo: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftUi1104/logo.png', import.meta.url).href, preload: true },
	ssLogoSmall: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftUi1104/logo_small.png', import.meta.url).href },
	// bar v3 (ui/MummyBar.svelte): the two line icons the shared bar drew itself
	ssIconSpin: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftIcons/spin.png', import.meta.url).href, preload: true },
	ssIconTurbo: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftIcons/turbo.png', import.meta.url).href, preload: true },
	ssBarPlate: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftUi1104/bar_plate.png', import.meta.url).href },
	ssIntroCard: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftUi1104/intro_card.png', import.meta.url).href },
	// jungle-military riveted reel frame (SVG-generated ??see design/generate_theme_jungle.mjs)
	// soft-falloff FX textures (design/generate_fx_textures.mjs) — every particle
	// in the game is one of these, tinted and drawn additively
	fxGlow: {
		type: 'sprite',
		src: new URL('../../assets/sprites/staticShiftFx/fx_glow.png', import.meta.url).href,
		preload: true,
	},
	fxStar: {
		type: 'sprite',
		src: new URL('../../assets/sprites/staticShiftFx/fx_star.png', import.meta.url).href,
		preload: true,
	},
	fxStreak: {
		type: 'sprite',
		src: new URL('../../assets/sprites/staticShiftFx/fx_streak.png', import.meta.url).href,
		preload: true,
	},
	fxVignette: {
		type: 'sprite',
		src: new URL('../../assets/sprites/staticShiftFx/fx_vignette.png', import.meta.url).href,
		preload: true,
	},
	// bet-bar plates (design/generate_ui_plates.mjs) — brass-framed olive canvas
	// matching the reel housing
	gbUiTicker: {
		type: 'sprite',
		src: new URL('../../assets/sprites/staticShiftUi/ticker_plate.png', import.meta.url).href,
		preload: true,
	},
	// the printed bet bar (design/build_print_bar.py) — the 'print' skin
	gbUiBarStrip: {
		type: 'sprite',
		src: new URL('../../assets/sprites/staticShiftUi/bar_strip.png', import.meta.url).href,
		preload: true,
	},
	gbUiButtonPrint: {
		type: 'sprite',
		src: new URL('../../assets/sprites/staticShiftUi/button_print.png', import.meta.url).href,
		preload: true,
	},
	gbUiButtonPrintOn: {
		type: 'sprite',
		src: new URL('../../assets/sprites/staticShiftUi/button_print_on.png', import.meta.url).href,
		preload: true,
	},
	gbUiBuyBonus: {
		type: 'sprite',
		src: new URL('../../assets/sprites/staticShiftUi/buybonus_plate.png', import.meta.url).href,
		preload: true,
	},
	// The platform skin's Buy Bonus: a slab of the royals' stone, and the same
	// slab splitting for the hover layer. See design/generate_ui_plates.mjs.
	gbUiBuyBonusStone: {
		type: 'sprite',
		src: new URL('../../assets/sprites/staticShiftUi/buybonus_plate.png', import.meta.url).href,
		preload: true,
	},
	// hover: same slab, green ink re-inked red (design/build_buybonus_lit.py)
	gbUiBuyBonusStoneLit: {
		type: 'sprite',
		src: new URL('../../assets/sprites/staticShiftUi/buybonus_plate_lit.png', import.meta.url).href,
		preload: true,
	},
	// brass win-tier plaques (design/generate_win_banners.mjs)
	gbWinBannerBig: {
		type: 'sprite',
		src: new URL('../../assets/sprites/staticShiftWinBanners/big.png', import.meta.url).href,
	},
	gbWinBannerSuperwin: {
		type: 'sprite',
		src: new URL('../../assets/sprites/staticShiftWinBanners/superwin.png', import.meta.url).href,
	},
	gbWinBannerMega: {
		type: 'sprite',
		src: new URL('../../assets/sprites/staticShiftWinBanners/mega.png', import.meta.url).href,
	},
	gbWinBannerEpic: {
		type: 'sprite',
		src: new URL('../../assets/sprites/staticShiftWinBanners/epic.png', import.meta.url).href,
	},
	gbWinBannerMax: {
		type: 'sprite',
		src: new URL('../../assets/sprites/staticShiftWinBanners/max.png', import.meta.url).href,
	},
	// jungle-military plank sign for the free-spin intro/outro boards and the
	// counter plaque (text is drawn by the frontend — language-neutral art)
	gbFsSign: {
		type: 'sprite',
		src: new URL('../../assets/sprites/staticShiftScene/fs_plate.png', import.meta.url).href,
	},
	// the transition's roller shutter (TransitionAnimation.svelte)
	gbH1: {
		type: 'sprite',
		src: new URL('../../assets/sprites/staticShiftSymbols1113/h1.png', import.meta.url).href + '?v=1113',
		preload: true,
	},
	gbH2: {
		type: 'sprite',
		src: new URL('../../assets/sprites/staticShiftSymbols1113/h2.png', import.meta.url).href + '?v=1113',
		preload: true,
	},
	// The dynamite PROP — a transparent cut-out, deliberately not gbH2.
	//
	gbH3: {
		type: 'sprite',
		src: new URL('../../assets/sprites/staticShiftSymbols1113/h3.png', import.meta.url).href + '?v=1113',
		preload: true,
	},
	gbH4: {
		type: 'sprite',
		src: new URL('../../assets/sprites/staticShiftSymbols1113/h4.png', import.meta.url).href + '?v=1113',
		preload: true,
	},
	gbL1: {
		type: 'sprite',
		src: new URL('../../assets/sprites/staticShiftSymbols1113/l1.png', import.meta.url).href + '?v=1113',
		preload: true,
	},
	gbL2: {
		type: 'sprite',
		src: new URL('../../assets/sprites/staticShiftSymbols1113/l2.png', import.meta.url).href + '?v=1113',
		preload: true,
	},
	gbL3: {
		type: 'sprite',
		src: new URL('../../assets/sprites/staticShiftSymbols1113/l3.png', import.meta.url).href + '?v=1113',
		preload: true,
	},
	gbL4: {
		type: 'sprite',
		src: new URL('../../assets/sprites/staticShiftSymbols1113/l4.png', import.meta.url).href + '?v=1113',
		preload: true,
	},
	gbL5: {
		type: 'sprite',
		src: new URL('../../assets/sprites/staticShiftSymbols1113/l5.png', import.meta.url).href + '?v=1113',
		preload: true,
	},
	gbW: {
		type: 'sprite',
		src: new URL('../../assets/sprites/staticShiftSymbols1113/w.png', import.meta.url).href + '?v=1113',
		preload: true,
	},

	// bet-bar button icons (design/generate_ui_icons.mjs) — brass drawn icons
	// replacing the template's text/emoji glyphs
	gbIconMenu: {
		type: 'sprite',
		src: new URL('../../assets/sprites/staticShiftIcons/menu.png', import.meta.url).href,
		preload: true,
	},
	gbIconMenuExit: {
		type: 'sprite',
		src: new URL('../../assets/sprites/staticShiftIcons/menuExit.png', import.meta.url).href,
		preload: true,
	},
	gbIconSettings: {
		type: 'sprite',
		src: new URL('../../assets/sprites/staticShiftIcons/settings.png', import.meta.url).href,
		preload: true,
	},
	gbIconInfo: {
		type: 'sprite',
		src: new URL('../../assets/sprites/staticShiftIcons/info.png', import.meta.url).href,
		preload: true,
	},
	gbIconPayTable: {
		type: 'sprite',
		src: new URL('../../assets/sprites/staticShiftIcons/payTable.png', import.meta.url).href,
		preload: true,
	},
	gbIconSoundOn: {
		type: 'sprite',
		src: new URL('../../assets/sprites/staticShiftIcons/soundOn.png', import.meta.url).href,
		preload: true,
	},
	gbIconSoundOff: {
		type: 'sprite',
		src: new URL('../../assets/sprites/staticShiftIcons/soundOff.png', import.meta.url).href,
		preload: true,
	},
	gbIconAutoSpin: {
		type: 'sprite',
		src: new URL('../../assets/sprites/staticShiftIcons/autoSpin.png', import.meta.url).href,
		preload: true,
	},
	// only ever drawn in replay mode, but the bet bar's icons are all preloaded
	// together and one 256px sprite is not worth a separate loading path
	gbIconReplay: {
		type: 'sprite',
		src: new URL('../../assets/sprites/staticShiftIcons/replay.png', import.meta.url).href,
		preload: true,
	},

	// PNGs of flat white line art, ~4KB each.
	//
	// Generated from the SAME shapes as the brass set — see design/generate_ui_icons.mjs,
	// which renders both palettes in one pass so the two can never drift apart.
	gbIconMonoMenu: {
		type: 'sprite',
		src: new URL('../../assets/sprites/staticShiftIcons/menu.png', import.meta.url).href,
		preload: true,
	},
	gbIconMonoMenuExit: {
		type: 'sprite',
		src: new URL('../../assets/sprites/staticShiftIcons/menuExit.png', import.meta.url).href,
		preload: true,
	},
	gbIconMonoSettings: {
		type: 'sprite',
		src: new URL('../../assets/sprites/staticShiftIcons/settings.png', import.meta.url).href,
		preload: true,
	},
	gbIconMonoInfo: {
		type: 'sprite',
		src: new URL('../../assets/sprites/staticShiftIcons/info.png', import.meta.url).href,
		preload: true,
	},
	gbIconMonoPayTable: {
		type: 'sprite',
		src: new URL('../../assets/sprites/staticShiftIcons/payTable.png', import.meta.url).href,
		preload: true,
	},
	gbIconMonoSoundOn: {
		type: 'sprite',
		src: new URL('../../assets/sprites/staticShiftIcons/soundOn.png', import.meta.url).href,
		preload: true,
	},
	gbIconMonoSoundOff: {
		type: 'sprite',
		src: new URL('../../assets/sprites/staticShiftIcons/soundOff.png', import.meta.url).href,
		preload: true,
	},
	gbIconMonoAutoSpin: {
		type: 'sprite',
		src: new URL('../../assets/sprites/staticShiftIcons/autoSpin.png', import.meta.url).href,
		preload: true,
	},
	gbIconMonoReplay: {
		type: 'sprite',
		src: new URL('../../assets/sprites/staticShiftIcons/replay.png', import.meta.url).href,
		preload: true,
	},

	// Review 2026-11-13 symbol set (design/審核修正_20261113/收圖_B/build_game_B.py): the
	// full cards above are what the reels show; for the settled-board idle the
	// card is drawn in layers so the frame never moves (game/symbolLayers.ts):
	// field colour, the subject keyed off it (gb*Sub), and the frame overlay.
	gbH1Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/h1_sub.png', import.meta.url).href + '?v=1113', preload: true },
	gbH2Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/h2_sub.png', import.meta.url).href + '?v=1113', preload: true },
	gbH3Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/h3_sub.png', import.meta.url).href + '?v=1113', preload: true },
	gbH4Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/h4_sub.png', import.meta.url).href + '?v=1113', preload: true },
	gbL1Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/l1_sub.png', import.meta.url).href + '?v=1113', preload: true },
	gbL2Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/l2_sub.png', import.meta.url).href + '?v=1113', preload: true },
	gbL3Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/l3_sub.png', import.meta.url).href + '?v=1113', preload: true },
	gbL4Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/l4_sub.png', import.meta.url).href + '?v=1113', preload: true },
	gbL5Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/l5_sub.png', import.meta.url).href + '?v=1113', preload: true },
	gbWSub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/w_sub.png', import.meta.url).href + '?v=1113', preload: true },
	gbSSub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/s_sub.png', import.meta.url).href + '?v=1113', preload: true },
	gbPSub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/p_sub.png', import.meta.url).href + '?v=1113', preload: true },
	// Hand-drawn frame acts (game/symbolFrameAct.ts): drawings 2..7 of each premium/feature subject, same 512 px
	// geometry as its _sub layer (design/圖騰逐格_20261119/export_game_frames.py). Preloaded: an act can play on the first settled board.
	gbH1f2Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/h1_f2_sub.webp', import.meta.url).href + '?v=1119', preload: true },
	gbH1f3Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/h1_f3_sub.webp', import.meta.url).href + '?v=1119', preload: true },
	gbH1f4Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/h1_f4_sub.webp', import.meta.url).href + '?v=1119', preload: true },
	gbH1f5Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/h1_f5_sub.webp', import.meta.url).href + '?v=1119', preload: true },
	gbH1f6Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/h1_f6_sub.webp', import.meta.url).href + '?v=1119', preload: true },
	gbH1f7Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/h1_f7_sub.webp', import.meta.url).href + '?v=1119', preload: true },
	gbH2f2Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/h2_f2_sub.webp', import.meta.url).href + '?v=1119', preload: true },
	gbH2f3Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/h2_f3_sub.webp', import.meta.url).href + '?v=1119', preload: true },
	gbH2f4Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/h2_f4_sub.webp', import.meta.url).href + '?v=1119', preload: true },
	gbH2f5Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/h2_f5_sub.webp', import.meta.url).href + '?v=1119', preload: true },
	gbH2f6Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/h2_f6_sub.webp', import.meta.url).href + '?v=1119', preload: true },
	gbH2f7Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/h2_f7_sub.webp', import.meta.url).href + '?v=1119', preload: true },
	gbH3f2Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/h3_f2_sub.webp', import.meta.url).href + '?v=1119', preload: true },
	gbH3f3Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/h3_f3_sub.webp', import.meta.url).href + '?v=1119', preload: true },
	gbH3f4Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/h3_f4_sub.webp', import.meta.url).href + '?v=1119', preload: true },
	gbH3f5Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/h3_f5_sub.webp', import.meta.url).href + '?v=1119', preload: true },
	gbH3f6Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/h3_f6_sub.webp', import.meta.url).href + '?v=1119', preload: true },
	gbH3f7Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/h3_f7_sub.webp', import.meta.url).href + '?v=1119', preload: true },
	gbH4f2Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/h4_f2_sub.webp', import.meta.url).href + '?v=1119', preload: true },
	gbH4f3Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/h4_f3_sub.webp', import.meta.url).href + '?v=1119', preload: true },
	gbH4f4Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/h4_f4_sub.webp', import.meta.url).href + '?v=1119', preload: true },
	gbH4f5Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/h4_f5_sub.webp', import.meta.url).href + '?v=1119', preload: true },
	gbH4f6Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/h4_f6_sub.webp', import.meta.url).href + '?v=1119', preload: true },
	gbH4f7Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/h4_f7_sub.webp', import.meta.url).href + '?v=1119', preload: true },
	gbWf2Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/w_f2_sub.webp', import.meta.url).href + '?v=1119', preload: true },
	gbWf3Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/w_f3_sub.webp', import.meta.url).href + '?v=1119', preload: true },
	gbWf4Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/w_f4_sub.webp', import.meta.url).href + '?v=1119', preload: true },
	gbWf5Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/w_f5_sub.webp', import.meta.url).href + '?v=1119', preload: true },
	gbWf6Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/w_f6_sub.webp', import.meta.url).href + '?v=1119', preload: true },
	gbWf7Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/w_f7_sub.webp', import.meta.url).href + '?v=1119', preload: true },
	gbPf2Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/p_f2_sub.webp', import.meta.url).href + '?v=1119', preload: true },
	gbPf3Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/p_f3_sub.webp', import.meta.url).href + '?v=1119', preload: true },
	gbPf4Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/p_f4_sub.webp', import.meta.url).href + '?v=1119', preload: true },
	gbPf5Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/p_f5_sub.webp', import.meta.url).href + '?v=1119', preload: true },
	gbPf6Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/p_f6_sub.webp', import.meta.url).href + '?v=1119', preload: true },
	gbPf7Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/p_f7_sub.webp', import.meta.url).href + '?v=1119', preload: true },
	gbSf2Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/s_f2_sub.webp', import.meta.url).href + '?v=1119', preload: true },
	gbSf3Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/s_f3_sub.webp', import.meta.url).href + '?v=1119', preload: true },
	gbSf4Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/s_f4_sub.webp', import.meta.url).href + '?v=1119', preload: true },
	gbSf5Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/s_f5_sub.webp', import.meta.url).href + '?v=1119', preload: true },
	gbSf6Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/s_f6_sub.webp', import.meta.url).href + '?v=1119', preload: true },
	gbSf7Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/s_f7_sub.webp', import.meta.url).href + '?v=1119', preload: true },
	// 2026-12-06 low-card win acts (design/圖騰逐格_20261206_小圖/process_lows.py)
	gbL1f2Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/l1_f2_sub.webp', import.meta.url).href + '?v=1206', preload: true },
	gbL1f3Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/l1_f3_sub.webp', import.meta.url).href + '?v=1206', preload: true },
	gbL1f4Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/l1_f4_sub.webp', import.meta.url).href + '?v=1206', preload: true },
	gbL1f5Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/l1_f5_sub.webp', import.meta.url).href + '?v=1206', preload: true },
	gbL1f6Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/l1_f6_sub.webp', import.meta.url).href + '?v=1206', preload: true },
	gbL1f7Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/l1_f7_sub.webp', import.meta.url).href + '?v=1206', preload: true },
	gbL2f2Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/l2_f2_sub.webp', import.meta.url).href + '?v=1206', preload: true },
	gbL2f3Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/l2_f3_sub.webp', import.meta.url).href + '?v=1206', preload: true },
	gbL2f4Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/l2_f4_sub.webp', import.meta.url).href + '?v=1206', preload: true },
	gbL2f5Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/l2_f5_sub.webp', import.meta.url).href + '?v=1206', preload: true },
	gbL2f6Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/l2_f6_sub.webp', import.meta.url).href + '?v=1206', preload: true },
	gbL2f7Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/l2_f7_sub.webp', import.meta.url).href + '?v=1206', preload: true },
	gbL3f2Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/l3_f2_sub.webp', import.meta.url).href + '?v=1206', preload: true },
	gbL3f3Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/l3_f3_sub.webp', import.meta.url).href + '?v=1206', preload: true },
	gbL3f4Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/l3_f4_sub.webp', import.meta.url).href + '?v=1206', preload: true },
	gbL3f5Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/l3_f5_sub.webp', import.meta.url).href + '?v=1206', preload: true },
	gbL3f6Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/l3_f6_sub.webp', import.meta.url).href + '?v=1206', preload: true },
	gbL3f7Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/l3_f7_sub.webp', import.meta.url).href + '?v=1206', preload: true },
	gbL4f2Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/l4_f2_sub.webp', import.meta.url).href + '?v=1206', preload: true },
	gbL4f3Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/l4_f3_sub.webp', import.meta.url).href + '?v=1206', preload: true },
	gbL4f4Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/l4_f4_sub.webp', import.meta.url).href + '?v=1206', preload: true },
	gbL4f5Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/l4_f5_sub.webp', import.meta.url).href + '?v=1206', preload: true },
	gbL4f6Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/l4_f6_sub.webp', import.meta.url).href + '?v=1206', preload: true },
	gbL4f7Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/l4_f7_sub.webp', import.meta.url).href + '?v=1206', preload: true },
	gbL5f2Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/l5_f2_sub.webp', import.meta.url).href + '?v=1206', preload: true },
	gbL5f3Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/l5_f3_sub.webp', import.meta.url).href + '?v=1206', preload: true },
	gbL5f4Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/l5_f4_sub.webp', import.meta.url).href + '?v=1206', preload: true },
	gbL5f5Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/l5_f5_sub.webp', import.meta.url).href + '?v=1206', preload: true },
	gbL5f6Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/l5_f6_sub.webp', import.meta.url).href + '?v=1206', preload: true },
	gbL5f7Sub: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frames/l5_f7_sub.webp', import.meta.url).href + '?v=1206', preload: true },
	ssSymFrameHi: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frame_hi.png', import.meta.url).href + '?v=1113', preload: true },
	ssSymFrameLo: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/frame_lo.png', import.meta.url).href + '?v=1113', preload: true },
	// 2026-12-06 painted parts (design/painted_parts_1206/build_parts.py): the three frames the code used to draw
	// (win lock, reel tease, free-spin ticket) are now the game's own painted card frames and Bonus console, relit
	ssWinFrameHi: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftUi1206/win_frame_hi.png', import.meta.url).href + '?v=1206', preload: true },
	ssWinFrameLo: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftUi1206/win_frame_lo.png', import.meta.url).href + '?v=1206', preload: true },
	ssTeaseFrame: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftUi1206/tease_frame.png', import.meta.url).href + '?v=1206', preload: true },
	ssTeaseWash: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftUi1206/tease_wash.png', import.meta.url).href + '?v=1206', preload: true },
	ssFsTicket: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftUi1206/fs_ticket.png', import.meta.url).href + '?v=1206' },
	ssFsTicketTop: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftUi1206/fs_ticket_top.png', import.meta.url).href + '?v=1206' },
	ssVuOn: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftUi1206/vu_on.png', import.meta.url).href + '?v=1206' },
	// 2026-12-06 hand-drawn bet-bar plates (design/下注列底板_20261206, keyed + nine-sliced at 64 px)
	ssConsolePlate: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftUi1206/bar_plate.png', import.meta.url).href + '?v=1206', preload: true },
	ssBetBox: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftUi1206/bet_box.png', import.meta.url).href + '?v=1206', preload: true },
	ssWinBurst: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftUi1206/win_burst.png', import.meta.url).href + '?v=1206', preload: true },
	ssWinGlint: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftUi1206/win_glint.png', import.meta.url).href + '?v=1206', preload: true },
	ssVuOff: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftUi1206/vu_off.png', import.meta.url).href + '?v=1206' },
	ssSymWOver: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/w_over.png', import.meta.url).href + '?v=1113', preload: true },
	ssSymSPlate: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/s_plate.png', import.meta.url).href + '?v=1113', preload: true },
	// the Buy tile's icon: the Scatter badge without its SCATTER ribbon (a word on the Buy button would mislabel it)
	ssSymSIcon: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/s_icon.png', import.meta.url).href + '?v=1113', preload: true },
	ssSymSOver: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftSymbols1113/s_over.png', import.meta.url).href + '?v=1113', preload: true },
	gbS: {
		type: 'sprite',
		src: new URL('../../assets/sprites/staticShiftSymbols1113/s.png', import.meta.url).href + '?v=1113',
		preload: true,
	},
	gbP: {
		type: 'sprite',
		src: new URL('../../assets/sprites/staticShiftSymbols1113/p.png', import.meta.url).href + '?v=1113',
		preload: true,
	},
	// The two cast figures (2026-11-09): spine-motion-kit Spine 4.3 rigs of the
	// stand34 cast art (design/cast_v2/交件), drawn by components/CastFigure43.svelte
	// with the vendored 4.3 runtime. design/cast_v2/build_game_cast.py crops and
	// packs each figure's 26 drawings into one sheet; frames are ss43dj_* / ss43host_*.
	// The rigs themselves (castSpine43/<who>/cast.json) are fetched by CastFigure43.
	ssCast43DJ: { type: 'sprites', src: new URL('../../assets/castSpine43/dj/cast_atlas.json', import.meta.url).href },
	ssCast43Host: { type: 'sprites', src: new URL('../../assets/castSpine43/host/cast_atlas.json', import.meta.url).href },
	// their hand-drawn big win (game/castBigWin.ts), played instead of the rigs' win_big clips
	ssCastBigDJ: { type: 'spriteSheet', src: new URL('../../assets/castSpine43/dj/ss_dj_win_big.json', import.meta.url).href },
	ssCastBigHost: { type: 'spriteSheet', src: new URL('../../assets/castSpine43/host/ss_host_win_big.json', import.meta.url).href },
	// their hand-drawn win pump / trigger / collect (castBigWin.ts MOVE_STEPS, 2026-12-15)
	ssCastPumpDJ: { type: 'spriteSheet', src: new URL('../../assets/castSpine43/dj/ss_dj_pump.json', import.meta.url).href },
	ssCastTriggerDJ: { type: 'spriteSheet', src: new URL('../../assets/castSpine43/dj/ss_dj_trigger.json', import.meta.url).href },
	ssCastCollectDJ: { type: 'spriteSheet', src: new URL('../../assets/castSpine43/dj/ss_dj_collect.json', import.meta.url).href },
	ssCastPumpHost: { type: 'spriteSheet', src: new URL('../../assets/castSpine43/host/ss_host_pump.json', import.meta.url).href },
	ssCastTriggerHost: { type: 'spriteSheet', src: new URL('../../assets/castSpine43/host/ss_host_trigger.json', import.meta.url).href },
	ssCastCollectHost: { type: 'spriteSheet', src: new URL('../../assets/castSpine43/host/ss_host_collect.json', import.meta.url).href },
	// The pigeon in three poses (review order 2026-11-13, StudioLife walks it).
	ssPigeonStand: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftScene1113/pigeon_stand.png', import.meta.url).href, preload: true },
	ssPigeonWalk: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftScene1113/pigeon_walk.png', import.meta.url).href, preload: true },
	ssPigeonPeck: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftScene1113/pigeon_peck.png', import.meta.url).href, preload: true },
	// Backdrops (review 2026-11-13, "The background is too static"): the main game
	// is the night studio, the free game the radio-tower rooftop; each has its own
	// portrait plate, and every moving thing is its own layer (game/sceneLayout.ts,
	// components/SceneLife.svelte). Art: design/審核修正_20261113/選定 + 收圖_B.
	gbBgBase: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftScene1113/mg_land.jpg', import.meta.url).href, preload: true },
	gbBgFeature: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftScene1113/fg_land.jpg', import.meta.url).href, preload: true },
	ssBgMgPort: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftScene1113/mg_port.jpg', import.meta.url).href, preload: true },
	ssBgFgPort: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftScene1113/fg_port.jpg', import.meta.url).href, preload: true },
	ssScDeck: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftScene1113/deck.png', import.meta.url).href, preload: true },
	ssScReel: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftScene1113/reel.png', import.meta.url).href, preload: true },
	ssScLampB: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftScene1113/lamp_b.png', import.meta.url).href, preload: true },
	ssScLampC: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftScene1113/lamp_c.png', import.meta.url).href, preload: true },
	ssScPlantTall: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftScene1113/plant_tall.png', import.meta.url).href, preload: true },
	ssScPlantHang: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftScene1113/plant_hang.png', import.meta.url).href, preload: true },
	ssScSignOff: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftScene1113/sign_off.png', import.meta.url).href, preload: true },
	ssScSignOn: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftScene1113/sign_on.png', import.meta.url).href, preload: true },
	ssScBeaconOff: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftScene1113/beacon_off.png', import.meta.url).href, preload: true },
	ssScBeaconOn: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftScene1113/beacon_on.png', import.meta.url).href, preload: true },
	ssScNeonStarOff: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftScene1113/neon_star_off.png', import.meta.url).href, preload: true },
	ssScNeonStarOn: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftScene1113/neon_star_on.png', import.meta.url).href, preload: true },
	ssScNeonBoltOff: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftScene1113/neon_bolt_off.png', import.meta.url).href, preload: true },
	ssScNeonBoltOn: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftScene1113/neon_bolt_on.png', import.meta.url).href, preload: true },
	ssScDish: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftScene1113/dish.png', import.meta.url).href, preload: true },
	ssScMount: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftScene1113/mount.png', import.meta.url).href, preload: true },
	ssScCloudA: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftScene1113/cloud_a.png', import.meta.url).href, preload: true },
	ssScCloudB: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftScene1113/cloud_b.png', import.meta.url).href, preload: true },
	ssScCloudC: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftScene1113/cloud_c.png', import.meta.url).href, preload: true },
	ssScBulbOff: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftScene1113/bulb_off.png', import.meta.url).href, preload: true },
	ssScBulbOn: { type: 'sprite', src: new URL('../../assets/sprites/staticShiftScene1113/bulb_on.png', import.meta.url).href, preload: true },
	// Win-spray particles. The emitter is handed this whole sheet and gives each
	// particle one random frame out of it, so the ten frames are ten viewing
	// angles of the same banana rather than an animation — see
	// design/pack_banana_particles.mjs.
	//
	// It replaces `coins`, which was SD2_Coin: a Japanese five-yen piece with a
	// Shiba Inu on it, left over from the template this game started from and
	// about as far from a jungle-commando theme as an asset can get.
	ssConfetti: {
		type: 'spriteSheet',
		src: new URL('../../assets/sprites/staticShiftConfetti/confetti.json', import.meta.url).href,
	},
	sound: {
		type: 'audio',
		src: new URL('../../assets/audio/sounds.json', import.meta.url).href,
		preload: true,
	},
} as const;
