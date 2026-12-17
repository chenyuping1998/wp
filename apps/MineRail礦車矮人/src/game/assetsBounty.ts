// Hairpin Heat HUD / panels / cards / fx (export 1123, manifest_1123.json; keys keep the inherited bb* names).
// Merged into game/assets.ts.
// Every URL is a string literal: Vite only rewrites new URL(literal, import.meta.url).
export default {
	// ── bet bar v3 dress (hud/, 2026-11-14 delivery) ─────────────────────────
	bbUiBar: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/minerail_ui/console.png', import.meta.url).href, preload: false },
	bbUiSpin: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/minerail_ui/spin.png', import.meta.url).href, preload: false },
	bbUiButton: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/minerail_ui/small.png', import.meta.url).href, preload: false },
	bbUiBuy: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/minerail_ui/buy.png', import.meta.url).href, preload: false },
	lkBuyTileIntro: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/minerail_ui/buy.png', import.meta.url).href, preload: false }, // 12-05 the opening card's Buy picture (HTML)
	bbUiBuyLit: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/minerail_ui/buy_lit.png', import.meta.url).href, preload: false },
	bbTagPlate: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/minerail_ui/line_tag.png', import.meta.url).href, preload: false },
	bbBuyIconFg: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/minerail_ui/tunnel.png', import.meta.url).href, preload: false },
	bbBuyIconSfg: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/minerail_ui/ore_cart.png', import.meta.url).href, preload: false },
	bbIconMenu: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/icon_menu.png', import.meta.url).href, preload: false },
	bbIconMenuExit: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/icon_menuExit.png', import.meta.url).href, preload: false },
	bbIconSettings: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/icon_settings.png', import.meta.url).href, preload: false },
	bbIconInfo: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/icon_info.png', import.meta.url).href, preload: false },
	bbIconPayTable: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/icon_payTable.png', import.meta.url).href, preload: false },
	bbIconSoundOn: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/icon_soundOn.png', import.meta.url).href, preload: false },
	bbIconSoundOff: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/icon_soundOff.png', import.meta.url).href, preload: false },
	bbIconAutoSpin: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/icon_autoSpin.png', import.meta.url).href, preload: false },
	bbIconIncrease: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/icon_increase.png', import.meta.url).href, preload: false },
	bbIconDecrease: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/icon_decrease.png', import.meta.url).href, preload: false },
	bbIconTurbo: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/icon_turbo.png', import.meta.url).href, preload: false },
	// ── frame, logo, panels, counter, SLASH SPIN meter ──────────────────────
	// ── DOM menus' pixel frames (border-image, 24 px drawn at 4x; design/build_loot_knight_art.py ui_plates) ──
	lkFramePanel: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/minerail_ui/frame_panel.png', import.meta.url).href },
	lkFrameCard: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/minerail_ui/frame_card.png', import.meta.url).href },
	lkFrameCardTop: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/minerail_ui/frame_card_top.png', import.meta.url).href },
	lkFrameCardLit: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/minerail_ui/frame_card_lit.png', import.meta.url).href },
	lkBtnGold: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/minerail_ui/btn_gold.png', import.meta.url).href },
	lkBtnGoldLit: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/minerail_ui/btn_gold_lit.png', import.meta.url).href },
	lkBtnStone: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/minerail_ui/btn_stone.png', import.meta.url).href },
	lkBtnStoneLit: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/minerail_ui/btn_stone_lit.png', import.meta.url).href },
	bbBoardFrame: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/hud/board_frame_1120x735.png', import.meta.url).href, preload: false },
	bbLogo: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/minerail_ui/word_logo.png', import.meta.url).href, preload: true },
	bbPanel: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/minerail_ui/frame_panel.png', import.meta.url).href, preload: true },
	bbWinTitlePlate: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/minerail_ui/win_plate.png', import.meta.url).href, preload: false },
	bbFsCounter: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/minerail_ui/counter.png', import.meta.url).href, preload: false },
	bbScrollPanel: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/minerail_ui/rules_sign.png', import.meta.url).href, preload: false },
	bbMeterHolder: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/hud/meter_holder.png', import.meta.url).href, preload: false },
	bbMeterPipLit: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/hud/meter_pip_lit.png', import.meta.url).href, preload: false },
	bbMeterPipUnlit: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/hud/meter_pip_unlit.png', import.meta.url).href, preload: false },
	// ── big-win backgrounds and people ───────────────────────────────────────
	bbWinBigBg: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/scene/mg/base.png', import.meta.url).href },
	bbWinSuperBg: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/scene/fg/base.png', import.meta.url).href },
	bbWinMegaBg: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/scene/sfg/base.png', import.meta.url).href },
	// paper veil over the scene, strongest where the side character stands (Background.svelte)
	bbSceneVeil: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/scene/veil_right.png', import.meta.url).href, preload: false },
	// ── symbol cards (the cell's ground; card_W = the whole road cell) and board ──
	bbCardH1: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/cards/card_H1.png', import.meta.url).href, preload: false },
	bbCardH2: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/cards/card_H2.png', import.meta.url).href, preload: false },
	bbCardH3: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/cards/card_H3.png', import.meta.url).href, preload: false },
	bbCardH4: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/cards/card_H4.png', import.meta.url).href, preload: false },
	bbCardH5: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/cards/card_H5.png', import.meta.url).href, preload: false },
	bbCardL: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/cards/card_L.png', import.meta.url).href, preload: false },
	bbCardSP: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/cards/card_SP.png', import.meta.url).href, preload: false },
	bbCardW: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/cards/card_W.png', import.meta.url).href, preload: false },
	bbCardH1Dark: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/cards_dark/card_H1.png', import.meta.url).href, preload: false }, // 12-02 board-look trial b
	bbCardH2Dark: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/cards_dark/card_H2.png', import.meta.url).href, preload: false }, // 12-02 board-look trial b
	bbCardH3Dark: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/cards_dark/card_H3.png', import.meta.url).href, preload: false }, // 12-02 board-look trial b
	bbCardH4Dark: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/cards_dark/card_H4.png', import.meta.url).href, preload: false }, // 12-02 board-look trial b
	bbCardH5Dark: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/cards_dark/card_H5.png', import.meta.url).href, preload: false }, // 12-02 board-look trial b
	bbCardLDark: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/cards_dark/card_L.png', import.meta.url).href, preload: false }, // 12-02 board-look trial b
	bbBoardPanel: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/hud/board_panel.png', import.meta.url).href, preload: false },
	bbTitleBig: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/minerail_ui/word_big_win.png', import.meta.url).href, preload: false },
	bbTitleSuper: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/minerail_ui/word_super_win.png', import.meta.url).href, preload: false },
	bbTitleMega: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/minerail_ui/word_mega_win.png', import.meta.url).href, preload: false },
	bbTitleMax: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/minerail_ui/word_max_win.png', import.meta.url).href, preload: false },
	// burnout plumes (bottom-anchored, normal blend): CarRun's launch smoke
	bbFlame0: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/burnout_0.png', import.meta.url).href, preload: false },
	bbFlame1: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/burnout_1.png', import.meta.url).href, preload: false },
	bbFlame2: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/burnout_2.png', import.meta.url).href, preload: false },
	bbFlame3: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/burnout_3.png', import.meta.url).href, preload: false },
	bbFlame4: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/burnout_4.png', import.meta.url).href, preload: false },
	bbFlame5: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/burnout_5.png', import.meta.url).href, preload: false },
	bbFlame6: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/burnout_6.png', import.meta.url).href, preload: false },
	bbFlame7: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/burnout_7.png', import.meta.url).href, preload: false },
	// ── scenes: base plates, landscape 1920x1080 and portrait 1080x1920 (Background / SceneLife) ──
	bbSceneMg: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/scene/mg/base.png', import.meta.url).href, preload: true },
	bbSceneFg: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/scene/fg/base.png', import.meta.url).href, preload: true },
	bbSceneSfg: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/scene/sfg/base.png', import.meta.url).href, preload: true },
	hhSceneMgPort: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/scene/mg/base_portrait.png', import.meta.url).href, preload: true },
	hhSceneFgPort: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/scene/fg/base_portrait.png', import.meta.url).href, preload: true },
	hhSceneSfgPort: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/scene/sfg/base_portrait.png', import.meta.url).href, preload: true },
	// HUD extras of this game: lit plates for hover, the amount plate, the meter's unlock panel, the light
	// (cream) icons for dark panels, the car icon for the buy tile
	hhUiButtonLit: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/minerail_ui/small_lit.png', import.meta.url).href, preload: false },
	hhUiSpinLit: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/minerail_ui/spin_lit.png', import.meta.url).href, preload: false },
	hhAmountPlate: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/hud/amount_plate.png', import.meta.url).href, preload: false },
	hhUnlockPanel: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/hud/unlock_panel.png', import.meta.url).href, preload: false },
	hhIconInfoLight: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/icon_info_light.png', import.meta.url).href, preload: false },
	hhIconPayTableLight: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/icon_payTable_light.png', import.meta.url).href, preload: false },
	hhIconSettingsLight: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/icon_settings_light.png', import.meta.url).href, preload: false },
	hhIconSoundOnLight: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/icon_soundOn_light.png', import.meta.url).href, preload: false },
	hhIconSoundOffLight: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/icon_soundOff_light.png', import.meta.url).href, preload: false },
	hhIconCar: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/hud/icon_car.png', import.meta.url).href, preload: false },
	// ── hand-drawn symbol frame acts (symbolFrames/, game/symbolFrameAct.ts, brief 1124F): drawings 2..7 of each;
	// 1 and 8 are the symbol art itself. 512 px canvas (384 + 64 a side); H4, H5 640 px (384 + 128 a side).
	// H4, S, VS, KILL lossless, the rest webp q92 (export_report.json: still parts' p99 at board size).
	// 12-12 round 2 (design/cels/round2_symbols.py): each symbol's 15-drawing act (a01..a13 between the resting art)
	// and 12-drawing idle (i01..i10), 70 x 70 canvases (symbolFrameAct.ts BIG)
	// 12-12: all 288 drawings in ONE atlas (design/cels/pack_symbol_frames.py); type 'sprites' spreads its frames
	// into loadedAssets under the old keys (hh<code>a01..a13, i01..i10, and a00 = the resting art on the 70 px canvas)
	hhSymFrames: { type: 'sprites', src: new URL('../../assets/sprites/lootKnight/symbolFrames/sym_frames.json', import.meta.url).href, preload: false },
} as const;
