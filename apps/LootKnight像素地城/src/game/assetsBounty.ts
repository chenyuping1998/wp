// Hairpin Heat HUD / panels / cards / fx (export 1123, manifest_1123.json; keys keep the inherited bb* names).
// Merged into game/assets.ts.
// Every URL is a string literal: Vite only rewrites new URL(literal, import.meta.url).
export default {
	// ── bet bar v3 dress (hud/, 2026-11-14 delivery) ─────────────────────────
	bbUiBar: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/hud/bar_plate.png', import.meta.url).href, preload: false },
	bbUiSpin: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/hud/spin_plate.png', import.meta.url).href, preload: false },
	bbUiButton: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/hud/button_disc.png', import.meta.url).href, preload: false },
	bbUiBuy: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/hud/buy_plate.png', import.meta.url).href, preload: false },
	bbUiBuyLit: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/hud/buy_plate_lit.png', import.meta.url).href, preload: false },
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
	// the interface's art, one atlas: ui_pl_* plates (game/plates.ts), ui_sb_* the spin shield, ui_dk_* discs, ui_bt_* the buy tile, ui_ic_* icons
	lkUiKit: { type: 'sprites', src: new URL('../../assets/sprites/lootKnight/ui/kit.json', import.meta.url).href, preload: true },
	// ── frame, logo, panels, counter, SLASH SPIN meter ──────────────────────
	// ── DOM menus' pixel frames (border-image, 24 px drawn at 4x; design/build_loot_knight_art.py ui_plates) ──
	// the frame round the reels (design/build_board.py): the dungeon's, DEEP DUNGEON's, BOSS LAIR's, the light in their
	// joints, and the gilt lit up
	bbBoardFrame: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/hud/board_frame_mg.png', import.meta.url).href, preload: false },
	lkFrameFg: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/hud/board_frame_fg.png', import.meta.url).href, preload: false },
	lkFrameSfg: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/hud/board_frame_sfg.png', import.meta.url).href, preload: false },
	lkSeamsFg: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/hud/board_seams_fg.png', import.meta.url).href, preload: false },
	lkSeamsSfg: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/hud/board_seams_sfg.png', import.meta.url).href, preload: false },
	lkFrameGilt: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/hud/board_gilt.png', import.meta.url).href, preload: false },
	lkLogoBig: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/hud/logo_big.png', import.meta.url).href, preload: false },
	bbLogo: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/hud/logo.png', import.meta.url).href, preload: true },
	bbPanel: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/hud/panel.png', import.meta.url).href, preload: true },
	bbMeterPipLit: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/hud/meter_pip_lit.png', import.meta.url).href, preload: false },
	bbMeterPipUnlit: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/hud/meter_pip_unlit.png', import.meta.url).href, preload: false },
	// ── big-win backgrounds and people ───────────────────────────────────────
	bbWinBigBg: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/hud/win_big_bg.png', import.meta.url).href },
	bbWinSuperBg: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/hud/win_super_bg.png', import.meta.url).href },
	bbWinMegaBg: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/hud/win_mega_bg.png', import.meta.url).href },
	// paper veil over the scene, strongest where the side character stands (Background.svelte)
	// ── symbol cards (the cell's ground; card_W = the whole road cell) and board ──
	lkCellHigh: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/cards/card_H.png', import.meta.url).href, preload: false },
	lkCellLow: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/cards/card_L.png', import.meta.url).href, preload: false },
	lkCellSpecial: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/cards/card_SP.png', import.meta.url).href, preload: false },
	bbCardW: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/cards/card_W.png', import.meta.url).href, preload: false },
	lkCardLight: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/cards/card_light.png', import.meta.url).href, preload: false }, // design/build_card_light.py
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
	lkPaidFx: { type: 'sprites', src: new URL('../../assets/sprites/lootKnight/fx/win-underlay/paid.json', import.meta.url).href, preload: false },
	// ── the symbols' drawn acts and idles, one atlas: hh<code>a00 (resting), a01..a13, i01..i10, the gems' p01..p04,
	// 72 x 72 art px each with the outline in it (design/cels/pack_symbol_frames.py, game/symbolFrameAct.ts)
	// the reels at speed: every symbol falling, the shaft behind them, its fire (design/build_reel_smear.py)
	lkReelRun: { type: 'sprites', src: new URL('../../assets/sprites/lootKnight/fx/reel/reel_run.json', import.meta.url).href, preload: false },
	// what they do on every stop and when they pay, 36 and 34 drawings each (design/build_symbol_stops.py)
	hhSymStops: { type: 'sprites', src: new URL('../../assets/sprites/lootKnight/symbolFrames/stop_frames.json', import.meta.url).href, preload: false },
	hhSymFrames: { type: 'sprites', src: new URL('../../assets/sprites/lootKnight/symbolFrames/sym_frames.json', import.meta.url).href, preload: false },
} as const;
