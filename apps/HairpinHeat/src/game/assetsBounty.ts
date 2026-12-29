// Hairpin Heat HUD / panels / cards / fx (export 1123, manifest_1123.json; keys keep the inherited bb* names).
// Merged into game/assets.ts.
// Every URL is a string literal: Vite only rewrites new URL(literal, import.meta.url).
export default {
	// ── bet bar v3 dress (hud/, 2026-11-14 delivery) ─────────────────────────
	bbUiBar: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/bar_plate.webp', import.meta.url).href, preload: true },
	bbUiSpin: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/spin_plate.webp', import.meta.url).href, preload: true },
	bbUiButton: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/button_disc.webp', import.meta.url).href, preload: true },
	bbUiBuy: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/buy_plate.webp', import.meta.url).href, preload: true },
	bbUiBuyLit: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/buy_plate_lit.webp', import.meta.url).href, preload: true },
	bbTagPlate: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/tag_plate.webp', import.meta.url).href, preload: true },
	bbBuyIconFg: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/buy_icon_fg.webp', import.meta.url).href, preload: true },
	bbBuyIconSfg: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/buy_icon_sfg.webp', import.meta.url).href, preload: true },
	bbIconMenu: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/icon_menu.webp', import.meta.url).href, preload: true },
	bbIconMenuExit: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/icon_menuExit.webp', import.meta.url).href, preload: true },
	bbIconSettings: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/icon_settings.webp', import.meta.url).href, preload: true },
	bbIconInfo: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/icon_info.webp', import.meta.url).href, preload: true },
	bbIconPayTable: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/icon_payTable.webp', import.meta.url).href, preload: true },
	bbIconSoundOn: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/icon_soundOn.webp', import.meta.url).href, preload: true },
	bbIconSoundOff: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/icon_soundOff.webp', import.meta.url).href, preload: true },
	bbIconAutoSpin: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/icon_autoSpin.webp', import.meta.url).href, preload: true },
	bbIconIncrease: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/icon_increase.webp', import.meta.url).href, preload: true },
	bbIconDecrease: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/icon_decrease.webp', import.meta.url).href, preload: true },
	bbIconTurbo: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/icon_turbo.webp', import.meta.url).href, preload: true },
	// ── 12-06 bet bar re-layout (ui/MummyBar.svelte, design/FRONTEND_BRIEF_1206_BAR.md): the bar reads its art ONLY
	// through these keys, and its margins / text fields / icon faces from hud_1206/slices.json. The main thread
	// replaces the PNGs and the JSON (placeholders copied from hud/ until the Codex UI kit is sliced).
	hhBarConsole: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud_1206/bar_console.webp', import.meta.url).href, preload: true },
	hhReadoutPlate: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud_1206/readout_plate.webp', import.meta.url).href, preload: true },
	hhRoundBtn: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud_1206/round_btn.webp', import.meta.url).href, preload: true },
	hhRoundBtnLit: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud_1206/round_btn_lit.webp', import.meta.url).href, preload: true },
	hhRoundBtnOn: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud_1206/round_btn_on.webp', import.meta.url).href, preload: true },
	hhRoundBtnOnLit: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud_1206/round_btn_on_lit.webp', import.meta.url).href, preload: true },
	hhSpinBtn: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud_1206/spin_btn.webp', import.meta.url).href, preload: true },
	hhSpinBtnLit: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud_1206/spin_btn_lit.webp', import.meta.url).href, preload: true },
	hhBuyBtn: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud_1206/buy_btn.webp', import.meta.url).href, preload: true },
	hhBuyBtnLit: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud_1206/buy_btn_lit.webp', import.meta.url).href, preload: true },
	// the bar's own pop-ups (autoplay rounds, menu): a cream field in a racing-blue frame, option tiles (selected = _sel)
	hhPopupFrame: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud_1206/popup_frame.webp', import.meta.url).href, preload: true },
	hhOptionTile: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud_1206/option_tile.webp', import.meta.url).href, preload: true },
	hhOptionTileSel: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud_1206/option_tile_sel.webp', import.meta.url).href, preload: true },
	// ── frame, logo, panels, counter, SLASH SPIN meter ──────────────────────
	bbBoardFrame: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/board_frame_1120x735.webp', import.meta.url).href, preload: true },
	bbLogo: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/logo.webp', import.meta.url).href, preload: true },
	bbPanel: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/panel.webp', import.meta.url).href, preload: true },
	bbWinTitlePlate: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/win_title_plate.webp', import.meta.url).href, preload: true },
	bbFsCounter: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/fs_counter.webp', import.meta.url).href, preload: true },
	bbScrollPanel: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/scroll_panel.webp', import.meta.url).href, preload: true },
	bbMeterHolder: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/meter_holder.webp', import.meta.url).href, preload: true },
	bbMeterPipLit: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/meter_pip_lit.webp', import.meta.url).href, preload: true },
	bbMeterPipUnlit: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/meter_pip_unlit.webp', import.meta.url).href, preload: true },
	// ── big-win backgrounds and people ───────────────────────────────────────
	bbWinBigBg: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/win_big_bg.jpg', import.meta.url).href },
	bbWinSuperBg: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/win_super_bg.jpg', import.meta.url).href },
	bbWinMegaBg: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/win_mega_bg.jpg', import.meta.url).href },
	// paper veil over the scene, strongest where the side character stands (Background.svelte)
	bbSceneVeil: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/scene/veil_right.webp', import.meta.url).href, preload: true },
	// ── symbol cards (the cell's ground; card_W = the whole road cell) and board ──
	bbCardH1: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/cards/card_H1.webp', import.meta.url).href, preload: true },
	bbCardH2: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/cards/card_H2.webp', import.meta.url).href, preload: true },
	bbCardH3: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/cards/card_H3.webp', import.meta.url).href, preload: true },
	bbCardH4: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/cards/card_H4.webp', import.meta.url).href, preload: true },
	bbCardH5: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/cards/card_H5.webp', import.meta.url).href, preload: true },
	bbCardL: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/cards/card_L.webp', import.meta.url).href, preload: true },
	bbCardSP: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/cards/card_SP.webp', import.meta.url).href, preload: true },
	bbCardVS: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/cards/card_VS.webp', import.meta.url).href, preload: true }, // 12-11 duel card (red)
	bbCardW: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/cards/card_W.webp', import.meta.url).href, preload: true },
	bbCardH1Dark: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/cards_dark/card_H1.webp', import.meta.url).href, preload: true }, // 12-02 board-look trial b
	bbCardH2Dark: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/cards_dark/card_H2.webp', import.meta.url).href, preload: true }, // 12-02 board-look trial b
	bbCardH3Dark: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/cards_dark/card_H3.webp', import.meta.url).href, preload: true }, // 12-02 board-look trial b
	bbCardH4Dark: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/cards_dark/card_H4.webp', import.meta.url).href, preload: true }, // 12-02 board-look trial b
	bbCardH5Dark: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/cards_dark/card_H5.webp', import.meta.url).href, preload: true }, // 12-02 board-look trial b
	bbCardLDark: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/cards_dark/card_L.webp', import.meta.url).href, preload: true }, // 12-02 board-look trial b
	bbBoardPanel: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/board_panel.jpg', import.meta.url).href, preload: true },
	bbTitleBig: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/title_big.webp', import.meta.url).href, preload: true },
	bbTitleSuper: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/title_super.webp', import.meta.url).href, preload: true },
	bbTitleMega: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/title_mega.webp', import.meta.url).href, preload: true },
	bbTitleMax: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/title_max.webp', import.meta.url).href, preload: true },
	// burnout plumes (bottom-anchored, normal blend): CarRun's launch smoke
	bbFlame0: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/burnout_0.webp', import.meta.url).href, preload: true },
	bbFlame1: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/burnout_1.webp', import.meta.url).href, preload: true },
	bbFlame2: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/burnout_2.webp', import.meta.url).href, preload: true },
	bbFlame3: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/burnout_3.webp', import.meta.url).href, preload: true },
	bbFlame4: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/burnout_4.webp', import.meta.url).href, preload: true },
	bbFlame5: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/burnout_5.webp', import.meta.url).href, preload: true },
	bbFlame6: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/burnout_6.webp', import.meta.url).href, preload: true },
	bbFlame7: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/burnout_7.webp', import.meta.url).href, preload: true },
	// ── scenes: base plates, landscape 1920x1080 and portrait 1080x1920 (Background / SceneLife) ──
	bbSceneMg: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/scene/mg/base.jpg', import.meta.url).href, preload: true },
	bbSceneFg: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/scene/fg/base.jpg', import.meta.url).href, preload: true },
	bbSceneSfg: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/scene/sfg/base.jpg', import.meta.url).href, preload: true },
	hhSceneMgPort: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/scene/mg/base_portrait.jpg', import.meta.url).href, preload: true },
	hhSceneFgPort: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/scene/fg/base_portrait.jpg', import.meta.url).href, preload: true },
	hhSceneSfgPort: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/scene/sfg/base_portrait.jpg', import.meta.url).href, preload: true },
	// HUD extras of this game: lit plates for hover, the amount plate, the meter's unlock panel, the light
	// (cream) icons for dark panels, the car icon for the buy tile
	hhUiButtonLit: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/button_disc_lit.webp', import.meta.url).href, preload: true },
	hhUiSpinLit: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/spin_plate_lit.webp', import.meta.url).href, preload: true },
	hhAmountPlate: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/amount_plate.webp', import.meta.url).href, preload: true },
	hhUnlockPanel: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/unlock_panel.webp', import.meta.url).href, preload: true },
	hhIconInfoLight: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/icon_info_light.webp', import.meta.url).href, preload: true },
	hhIconPayTableLight: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/icon_payTable_light.webp', import.meta.url).href, preload: true },
	hhIconSettingsLight: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/icon_settings_light.webp', import.meta.url).href, preload: true },
	hhIconSoundOnLight: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/icon_soundOn_light.webp', import.meta.url).href, preload: true },
	hhIconSoundOffLight: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/icon_soundOff_light.webp', import.meta.url).href, preload: true },
	hhIconCar: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/icon_car.webp', import.meta.url).href, preload: true },
	// ── hand-drawn symbol frame acts (symbolFrames/, game/symbolFrameAct.ts, brief 1124F): drawings 2..7 of each;
	// 1 and 8 are the symbol art itself. 512 px canvas (384 + 64 a side); H4, H5 640 px (384 + 128 a side).
	// H4, S, VS, KILL lossless, the rest webp q92 (export_report.json: still parts' p99 at board size).
	hhH1f2: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/H1_f2.webp', import.meta.url).href, preload: true },
	hhH1f3: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/H1_f3.webp', import.meta.url).href, preload: true },
	hhH1f4: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/H1_f4.webp', import.meta.url).href, preload: true },
	hhH1f5: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/H1_f5.webp', import.meta.url).href, preload: true },
	hhH1f6: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/H1_f6.webp', import.meta.url).href, preload: true },
	hhH1f7: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/H1_f7.webp', import.meta.url).href, preload: true },
	hhH2f2: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/H2_f2.webp', import.meta.url).href, preload: true },
	hhH2f3: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/H2_f3.webp', import.meta.url).href, preload: true },
	hhH2f4: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/H2_f4.webp', import.meta.url).href, preload: true },
	hhH2f5: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/H2_f5.webp', import.meta.url).href, preload: true },
	hhH2f6: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/H2_f6.webp', import.meta.url).href, preload: true },
	hhH2f7: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/H2_f7.webp', import.meta.url).href, preload: true },
	hhH3f2: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/H3_f2.webp', import.meta.url).href, preload: true },
	hhH3f3: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/H3_f3.webp', import.meta.url).href, preload: true },
	hhH3f4: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/H3_f4.webp', import.meta.url).href, preload: true },
	hhH3f5: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/H3_f5.webp', import.meta.url).href, preload: true },
	hhH3f6: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/H3_f6.webp', import.meta.url).href, preload: true },
	hhH3f7: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/H3_f7.webp', import.meta.url).href, preload: true },
	hhH4f2: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/H4_f2.webp', import.meta.url).href, preload: true },
	hhH4f3: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/H4_f3.webp', import.meta.url).href, preload: true },
	hhH4f4: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/H4_f4.webp', import.meta.url).href, preload: true },
	hhH4f5: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/H4_f5.webp', import.meta.url).href, preload: true },
	hhH4f6: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/H4_f6.webp', import.meta.url).href, preload: true },
	hhH4f7: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/H4_f7.webp', import.meta.url).href, preload: true },
	hhH5f2: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/H5_f2.webp', import.meta.url).href, preload: true },
	hhH5f3: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/H5_f3.webp', import.meta.url).href, preload: true },
	hhH5f4: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/H5_f4.webp', import.meta.url).href, preload: true },
	hhH5f5: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/H5_f5.webp', import.meta.url).href, preload: true },
	hhH5f6: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/H5_f6.webp', import.meta.url).href, preload: true },
	hhH5f7: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/H5_f7.webp', import.meta.url).href, preload: true },
	hhSf2: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/S_f2.webp', import.meta.url).href, preload: true },
	hhSf3: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/S_f3.webp', import.meta.url).href, preload: true },
	hhSf4: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/S_f4.webp', import.meta.url).href, preload: true },
	hhSf5: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/S_f5.webp', import.meta.url).href, preload: true },
	hhSf6: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/S_f6.webp', import.meta.url).href, preload: true },
	hhSf7: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/S_f7.webp', import.meta.url).href, preload: true },
	hhVSf2: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/VS_f2.webp', import.meta.url).href, preload: true },
	hhVSf3: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/VS_f3.webp', import.meta.url).href, preload: true },
	hhVSf4: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/VS_f4.webp', import.meta.url).href, preload: true },
	hhVSf5: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/VS_f5.webp', import.meta.url).href, preload: true },
	hhVSf6: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/VS_f6.webp', import.meta.url).href, preload: true },
	hhVSf7: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/VS_f7.webp', import.meta.url).href, preload: true },
	hhKILLf2: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/KILL_f2.webp', import.meta.url).href, preload: true },
	hhKILLf3: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/KILL_f3.webp', import.meta.url).href, preload: true },
	hhKILLf4: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/KILL_f4.webp', import.meta.url).href, preload: true },
	hhKILLf5: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/KILL_f5.webp', import.meta.url).href, preload: true },
	hhKILLf6: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/KILL_f6.webp', import.meta.url).href, preload: true },
	hhKILLf7: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/KILL_f7.webp', import.meta.url).href, preload: true },
	hhL1f2: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/L1_f2.webp', import.meta.url).href, preload: true }, // 12-03 win-only act (A K Q J)
	hhL1f3: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/L1_f3.webp', import.meta.url).href, preload: true }, // 12-03 win-only act (A K Q J)
	hhL1f5: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/L1_f5.webp', import.meta.url).href, preload: true }, // 12-03 win-only act (A K Q J)
	hhL1f6: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/L1_f6.webp', import.meta.url).href, preload: true }, // 12-03 win-only act (A K Q J)
	hhL1f7: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/L1_f7.webp', import.meta.url).href, preload: true }, // 12-03 win-only act (A K Q J)
	hhL2f2: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/L2_f2.webp', import.meta.url).href, preload: true }, // 12-03 win-only act (A K Q J)
	hhL2f3: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/L2_f3.webp', import.meta.url).href, preload: true }, // 12-03 win-only act (A K Q J)
	hhL2f5: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/L2_f5.webp', import.meta.url).href, preload: true }, // 12-03 win-only act (A K Q J)
	hhL2f6: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/L2_f6.webp', import.meta.url).href, preload: true }, // 12-03 win-only act (A K Q J)
	hhL2f7: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/L2_f7.webp', import.meta.url).href, preload: true }, // 12-03 win-only act (A K Q J)
	hhL3f2: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/L3_f2.webp', import.meta.url).href, preload: true }, // 12-03 win-only act (A K Q J)
	hhL3f3: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/L3_f3.webp', import.meta.url).href, preload: true }, // 12-03 win-only act (A K Q J)
	hhL3f5: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/L3_f5.webp', import.meta.url).href, preload: true }, // 12-03 win-only act (A K Q J)
	hhL3f6: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/L3_f6.webp', import.meta.url).href, preload: true }, // 12-03 win-only act (A K Q J)
	hhL3f7: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/L3_f7.webp', import.meta.url).href, preload: true }, // 12-03 win-only act (A K Q J)
	hhL4f2: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/L4_f2.webp', import.meta.url).href, preload: true }, // 12-03 win-only act (A K Q J)
	hhL4f3: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/L4_f3.webp', import.meta.url).href, preload: true }, // 12-03 win-only act (A K Q J)
	hhL4f5: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/L4_f5.webp', import.meta.url).href, preload: true }, // 12-03 win-only act (A K Q J)
	hhL4f6: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/L4_f6.webp', import.meta.url).href, preload: true }, // 12-03 win-only act (A K Q J)
	hhL4f7: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/L4_f7.webp', import.meta.url).href, preload: true }, // 12-03 win-only act (A K Q J)
	hhRunnerCar: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/runner_car.webp', import.meta.url).href, preload: true }, // 12-03 the win lines' runner
} as const;
