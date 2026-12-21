// Hairpin Heat HUD / panels / cards / fx (export 1123, manifest_1123.json; keys keep the inherited bb* names).
// Merged into game/assets.ts.
// Every URL is a string literal: Vite only rewrites new URL(literal, import.meta.url).
export default {
	// ── bet bar v3 dress (hud/, 2026-11-14 delivery) ─────────────────────────
	bbUiBar: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/hud/bar_plate.png', import.meta.url).href, preload: false },
	bbUiSpin: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/hud/spin_plate.png', import.meta.url).href, preload: false },
	bbUiButton: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/hud/button_disc.png', import.meta.url).href, preload: false },
	bbUiBuy: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/hud/buy_plate.png', import.meta.url).href, preload: false },
	// 12-19 the loading card's frame animations (design/cels/build_ko_intro_strips.py; components/ui/IntroCel.svelte)
	koIntroMasterSuperCol: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/intro/master_super_col.webp', import.meta.url).href, preload: false },
	koIntroMasterWinSmall: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/intro/master_win_small.webp', import.meta.url).href, preload: false },
	koIntroWrestlerSuperCol: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/intro/wrestler_super_col.webp', import.meta.url).href, preload: false },
	koIntroWrestlerWinSmall: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/intro/wrestler_win_small.webp', import.meta.url).href, preload: false },
	koIntroRobotSuperCol: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/intro/robot_super_col.webp', import.meta.url).href, preload: false },
	koIntroRobotWinSmall: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/intro/robot_win_small.webp', import.meta.url).href, preload: false },
	koIntroSAct: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/intro/S_act.webp', import.meta.url).href, preload: false },
	bbUiBuyLit: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/hud/buy_plate_lit.png', import.meta.url).href, preload: false },
	hsBuyPlate: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/ui/buy_plate.png', import.meta.url).href, preload: false },
	hsBuyPlateLit: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/ui/buy_plate_lit.png', import.meta.url).href, preload: false },
	bbTagPlate: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/hud/tag_plate.png', import.meta.url).href, preload: false },
	bbBuyIconFg: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/ui/buy_fist.png', import.meta.url).href, preload: false },
	koBuyBell: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/ui/buy_bell.png', import.meta.url).href, preload: false },
	bbBuyIconSfg: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/ui/buy_fist_bolt.png', import.meta.url).href, preload: false },
	bbIconMenu: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/ui/icons/menu.png', import.meta.url).href, preload: false },
	bbIconMenuExit: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/ui/icons/menuExit.png', import.meta.url).href, preload: false },
	bbIconSettings: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/ui/icons/settings.png', import.meta.url).href, preload: false },
	bbIconInfo: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/ui/icons/info.png', import.meta.url).href, preload: false },
	bbIconPayTable: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/ui/icons/payTable.png', import.meta.url).href, preload: false },
	bbIconSoundOn: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/ui/icons/soundOn.png', import.meta.url).href, preload: false },
	bbIconSoundOff: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/ui/icons/soundOff.png', import.meta.url).href, preload: false },
	bbIconAutoSpin: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/ui/icons/autoSpin.png', import.meta.url).href, preload: false },
	bbIconIncrease: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/ui/icons/increase.png', import.meta.url).href, preload: false },
	bbIconDecrease: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/ui/icons/decrease.png', import.meta.url).href, preload: false },
	bbIconTurbo: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/ui/icons/turbo.png', import.meta.url).href, preload: false },
	// ── frame, logo, panels, counter, SLASH SPIN meter ──────────────────────
	// ── DOM menus' pixel frames (border-image, 24 px drawn at 4x; design/build_loot_knight_art.py ui_plates) ──
	lkFramePanel: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/ui/frame_panel.png', import.meta.url).href },
	// 12-11 batch 4 UI kit (design/cels/build_hero_bar.py): the bar, plates and icons above are Hero Squad's own now;
	// the pick card frame (HeroPickCards' border-image) and its three gems
	hsPickCard: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/ui/frame_card.png', import.meta.url).href, preload: false },
	hsPickCardLit: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/ui/frame_card_lit.png', import.meta.url).href, preload: false },
	lkFrameCard: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/ui/card_dark.png', import.meta.url).href },
	lkFrameCardTop: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/ui/card_dark_top.png', import.meta.url).href },
	lkFrameCardLit: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/ui/card_dark_lit.png', import.meta.url).href },
	lkBtnGold: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/ui/btn_gold.png', import.meta.url).href },
	lkBtnGoldLit: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/ui/btn_gold_lit.png', import.meta.url).href },
	lkBtnStone: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/ui/btn_stone.png', import.meta.url).href },
	lkBtnStoneLit: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/ui/btn_stone_lit.png', import.meta.url).href },
	bbBoardFrame: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/hud/board_frame.png', import.meta.url).href, preload: false },
	// 12-11 batch 4: the HERO SQUAD word mark (design/cels/build_hero_ui.py; logo_temp.png was the stand-in); buy icons: the portal stone (DEEP DUNGEON)
	// and the team crest (BOSS LAIR) until ui-panels-a.png
	bbLogo: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/hud/logo.png', import.meta.url).href, preload: true },
	// 12-19 the logo's glove cut on its own (logo px 134,16 – 200,68): it punches on the loading card (IntroFeatures)
	koLogoGlove: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/hud/logo_glove.png', import.meta.url).href, preload: false },
	bbPanel: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/hud/panel.png', import.meta.url).href, preload: true },
	// Hero Squad 12-11: the loading poster's three heroes (pick portraits, 4x nearest; build_hero_cels.py pick_card)
	bbWinTitlePlate: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/hud/win_title_plate.png', import.meta.url).href, preload: false },
	bbFsCounter: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/hud/fs_counter.png', import.meta.url).href, preload: false },
	// ── big-win backgrounds and people ───────────────────────────────────────
	// paper veil over the scene, strongest where the side character stands (Background.svelte)
	// ── symbol cards (the cell's ground; card_W = the whole road cell) and board ──
	bbCardH1: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/cards/card_H1.png', import.meta.url).href, preload: false },
	bbCardH2: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/cards/card_H2.png', import.meta.url).href, preload: false },
	bbCardH3: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/cards/card_H3.png', import.meta.url).href, preload: false },
	bbCardH4: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/cards/card_H4.png', import.meta.url).href, preload: false },
	bbCardH5: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/cards/card_H5.png', import.meta.url).href, preload: false },
	bbCardL: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/cards/card_L.png', import.meta.url).href, preload: false },
	bbCardSP: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/cards/card_SP.png', import.meta.url).href, preload: false },
	bbCardS: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/cards/card_S.png', import.meta.url).href, preload: false }, // 12-20 the bell's magenta-gold card (design/cels/build_ko_card_s.py)
	bbCardW: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/cards/card_SP.png', import.meta.url).href, preload: false },
	bbCardH1Dark: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/cards/card_H1.png', import.meta.url).href, preload: false }, // 12-02 board-look trial b
	bbCardH2Dark: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/cards/card_H2.png', import.meta.url).href, preload: false }, // 12-02 board-look trial b
	bbCardH3Dark: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/cards/card_H3.png', import.meta.url).href, preload: false }, // 12-02 board-look trial b
	bbCardH4Dark: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/cards/card_H4.png', import.meta.url).href, preload: false }, // 12-02 board-look trial b
	bbCardH5Dark: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/cards/card_H5.png', import.meta.url).href, preload: false }, // 12-02 board-look trial b
	bbCardLDark: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/cards/card_L.png', import.meta.url).href, preload: false }, // 12-02 board-look trial b
	bbBoardPanel: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/hud/board_panel.png', import.meta.url).href, preload: false },
	bbTitleBig: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/hud/words/big_win.png', import.meta.url).href, preload: false },
	bbTitleSuper: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/hud/words/super_win.png', import.meta.url).href, preload: false },
	bbTitleMega: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/hud/words/mega_win.png', import.meta.url).href, preload: false },
	bbTitleMax: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/hud/words/max_win.png', import.meta.url).href, preload: false },
	// burnout plumes (bottom-anchored, normal blend): CarRun's launch smoke
	// ── scenes: base plates, landscape 1920x1080 and portrait 1080x1920 (Background / SceneLife) ──
	bbSceneMg: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/scene/mg_far.png', import.meta.url).href, preload: true },
	bbSceneFg: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/scene/fg_far.png', import.meta.url).href, preload: true },
	bbSceneSfg: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/scene/sfg_far.png', import.meta.url).href, preload: true },
	hhSceneMgPort: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/scene/mg_port.png', import.meta.url).href, preload: true },
	hhSceneFgPort: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/scene/fg_port.png', import.meta.url).href, preload: true },
	hhSceneSfgPort: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/scene/sfg_port.png', import.meta.url).href, preload: true },
	// HUD extras of this game: lit plates for hover, the amount plate, the meter's unlock panel, the light
	// (cream) icons for dark panels, the car icon for the buy tile
	hhUiButtonLit: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/hud/button_disc_lit.png', import.meta.url).href, preload: false },
	hhUiSpinLit: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/hud/spin_plate_lit.png', import.meta.url).href, preload: false },
	hhAmountPlate: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/hud/amount_plate.png', import.meta.url).href, preload: false },
	hhIconInfoLight: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/ui/icons/info_light.png', import.meta.url).href, preload: false },
	hhIconPayTableLight: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/ui/icons/payTable_light.png', import.meta.url).href, preload: false },
	hhIconSettingsLight: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/ui/icons/settings_light.png', import.meta.url).href, preload: false },
	hhIconSoundOnLight: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/ui/icons/soundOn_light.png', import.meta.url).href, preload: false },
	hhIconSoundOffLight: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/ui/icons/soundOff_light.png', import.meta.url).href, preload: false },
	// ── hand-drawn symbol frame acts (symbolFrames/, game/symbolFrameAct.ts, brief 1124F): drawings 2..7 of each;
	// 1 and 8 are the symbol art itself. 512 px canvas (384 + 64 a side); H4, H5 640 px (384 + 128 a side).
	// H4, S, VS, KILL lossless, the rest webp q92 (export_report.json: still parts' p99 at board size).
} as const;
