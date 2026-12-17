// Wild Alchemy HUD / bet-bar / big-win art (design/build_hud_assets.py from
// new-games/wild-alchemy/art/game-ready-1110/keyed, a/b picks per its manifest).
// Merged into game/assets.ts. Background, board frame, logo and transitions
// live in assetsScene.ts, not here.

// Every URL is a string literal: Vite only rewrites `new URL(literal,
// import.meta.url)`; a template with a variable becomes a glob over src/ and
// resolves to undefined for files under assets/ (found 11-10: every key here
// logged "not found in the loadedAssets").

export default {
	// ── free-game HUD (LadderHud.svelte) ──────────────────────────────────────
	// the free-game scoreboard (replaces the flask): twelve painted lamps light bottom-up as the points come in, a
	// lit lens made from the painted one, and the ribbon/pennant burst over its top when a step is taken
	tlScoreboard: { type: 'sprite', src: new URL('../../assets/sprites/tanLinesHud/scoreboard.png', import.meta.url).href, preload: true },
	tlLampLit: { type: 'sprite', src: new URL('../../assets/sprites/tanLinesHud/lamp_lit.png', import.meta.url).href, preload: true },
	tlScoreBurst: { type: 'sprite', src: new URL('../../assets/sprites/tanLinesHud/scoreboard_burst.png', import.meta.url).href, preload: true },
	waLadderUnlit: { type: 'sprite', src: new URL('../../assets/sprites/tanLinesHud/ladder_unlit.png', import.meta.url).href, preload: true },
	waLadderLit: { type: 'sprite', src: new URL('../../assets/sprites/tanLinesHud/ladder_lit.png', import.meta.url).href, preload: true },
	waLadderCurrent: { type: 'sprite', src: new URL('../../assets/sprites/tanLinesHud/ladder_current.png', import.meta.url).href, preload: true },
	waOrb: { type: 'sprite', src: new URL('../../assets/sprites/tanLinesHud/orb.png', import.meta.url).href, preload: true },
	waFireball: { type: 'sprite', src: new URL('../../assets/sprites/tanLinesHud/fireball.png', import.meta.url).href, preload: true },
	waFsCounter: { type: 'sprite', src: new URL('../../assets/sprites/tanLinesHud/fs_counter.png', import.meta.url).href, preload: true },
	// FG intro / outro card (FreeSpinAnimation.svelte)
	waPanel: { type: 'sprite', src: new URL('../../assets/sprites/tanLinesHud/panel.png', import.meta.url).href },

	// ── bet bar (uiTheme.ts sprites / icons) ──────────────────────────────────
	waUiBar: { type: 'sprite', src: new URL('../../assets/sprites/tanLinesHud/bar_plate.png', import.meta.url).href, preload: true },
	waUiBuy: { type: 'sprite', src: new URL('../../assets/sprites/tanLinesHud/buy_plate.png', import.meta.url).href, preload: true },
	waUiBuyLit: { type: 'sprite', src: new URL('../../assets/sprites/tanLinesHud/buy_plate_lit.png', import.meta.url).href, preload: true },
	waUiSpin: { type: 'sprite', src: new URL('../../assets/sprites/tanLinesHud/spin_plate.png', import.meta.url).href, preload: true },
	waUiButton: { type: 'sprite', src: new URL('../../assets/sprites/tanLinesHud/button_disc.png', import.meta.url).href, preload: true },
	waIconMenu: { type: 'sprite', src: new URL('../../assets/sprites/wildAlchemyHud/icon_menu.png', import.meta.url).href, preload: true },
	waIconMenuExit: { type: 'sprite', src: new URL('../../assets/sprites/wildAlchemyHud/icon_menuExit.png', import.meta.url).href, preload: true },
	waIconSettings: { type: 'sprite', src: new URL('../../assets/sprites/wildAlchemyHud/icon_settings.png', import.meta.url).href, preload: true },
	waIconInfo: { type: 'sprite', src: new URL('../../assets/sprites/wildAlchemyHud/icon_info.png', import.meta.url).href, preload: true },
	waIconPayTable: { type: 'sprite', src: new URL('../../assets/sprites/wildAlchemyHud/icon_payTable.png', import.meta.url).href, preload: true },
	waIconSoundOn: { type: 'sprite', src: new URL('../../assets/sprites/wildAlchemyHud/icon_soundOn.png', import.meta.url).href, preload: true },
	waIconSoundOff: { type: 'sprite', src: new URL('../../assets/sprites/wildAlchemyHud/icon_soundOff.png', import.meta.url).href, preload: true },
	waIconAutoSpin: { type: 'sprite', src: new URL('../../assets/sprites/wildAlchemyHud/icon_autoSpin.png', import.meta.url).href, preload: true },
	waIconIncrease: { type: 'sprite', src: new URL('../../assets/sprites/wildAlchemyHud/icon_increase.png', import.meta.url).href, preload: true },
	waIconDecrease: { type: 'sprite', src: new URL('../../assets/sprites/wildAlchemyHud/icon_decrease.png', import.meta.url).href, preload: true },

	// ── big-win scenes (Win.svelte): BG plate, FG left/right, shared title ────
	waWinBigBg: { type: 'sprite', src: new URL('../../assets/sprites/wildAlchemyHud/win_big_bg.jpg', import.meta.url).href },
	waWinBigFgL: { type: 'sprite', src: new URL('../../assets/sprites/wildAlchemyHud/win_big_fg_l.png', import.meta.url).href },
	waWinBigFgR: { type: 'sprite', src: new URL('../../assets/sprites/wildAlchemyHud/win_big_fg_r.png', import.meta.url).href },
	waWinSuperBg: { type: 'sprite', src: new URL('../../assets/sprites/wildAlchemyHud/win_super_bg.jpg', import.meta.url).href },
	waWinSuperFgL: { type: 'sprite', src: new URL('../../assets/sprites/wildAlchemyHud/win_super_fg_l.png', import.meta.url).href },
	waWinSuperFgR: { type: 'sprite', src: new URL('../../assets/sprites/wildAlchemyHud/win_super_fg_r.png', import.meta.url).href },
	waWinMegaBg: { type: 'sprite', src: new URL('../../assets/sprites/wildAlchemyHud/win_mega_bg.jpg', import.meta.url).href },
	waWinMegaFgL: { type: 'sprite', src: new URL('../../assets/sprites/wildAlchemyHud/win_mega_fg_l.png', import.meta.url).href },
	waWinMegaFgR: { type: 'sprite', src: new URL('../../assets/sprites/wildAlchemyHud/win_mega_fg_r.png', import.meta.url).href },
	waWinEpicBg: { type: 'sprite', src: new URL('../../assets/sprites/wildAlchemyHud/win_epic_bg.jpg', import.meta.url).href },
	waWinEpicFgL: { type: 'sprite', src: new URL('../../assets/sprites/wildAlchemyHud/win_epic_fg_l.png', import.meta.url).href },
	waWinEpicFgR: { type: 'sprite', src: new URL('../../assets/sprites/wildAlchemyHud/win_epic_fg_r.png', import.meta.url).href },
	waWinTitlePlate: { type: 'sprite', src: new URL('../../assets/sprites/tanLinesHud/win_title_plate.png', import.meta.url).href, preload: true },
} as const;

/** Native sizes of the runtime sprites above, for aspect ratios. 12-17 Tan Lines: the batch-C parts
 * (new-games/tan-lines/art/2026-12-17-batch1/tools/export_C.py, review/export_C.json); fields measured on the new
 * art and kept a little inside it so text never touches a rim. The title plate's field sits low (a sunburst crest on top). */
export const HUD_ART = {
	// scoreboard 247x760: twelve lamps on one vertical line (cx 0.502), centres top→bottom as fractions of the
	// height, lens diameter as a fraction of the width; the lit lens sprite is 1.24 lens diameters square
	scoreboard: { w: 247, h: 760, lampCx: 0.502, lampD: 0.1377, lamps: [0.2132, 0.2724, 0.3329, 0.3928, 0.4526, 0.5112, 0.5704, 0.6303, 0.6888, 0.7467, 0.8066, 0.8651] },
	lampLit: { w: 42, h: 42 },
	burst: { w: 420, h: 407 },
	// plaques 420x97 (one canvas for all three): ball left, number field right of it
	ladder: { w: 420, h: 97, fieldCx: 0.59, fieldW: 0.74, fieldH: 0.5 },
	orb: { w: 126, h: 128 },
	fireball: { w: 300, h: 108 },
	// fs counter 724x182: navy field
	fsCounter: { w: 724, h: 182, fieldW: 0.72, fieldH: 0.62, fieldCy: 0.505 },
	// panel 1060x639: navy field inside a white-painted rim
	panel: { w: 1060, h: 639, fieldW: 0.82, fieldH: 0.7 },
	// title plate 1078x340: cream field below the sunburst crest (fieldCy 0.675)
	titlePlate: { w: 1078, h: 340, fieldW: 0.68, fieldH: 0.42, fieldCy: 0.675 },
} as const;

/** Big-win FG pieces on the 1920x1080 scene (build_hud_assets.py output). */
export const WIN_SCENES = {
	big: { bg: 'waWinBigBg', l: 'waWinBigFgL', r: 'waWinBigFgR', fl: { x: 12, y: 65, w: 489, h: 928 }, fr: { x: 1418, y: 65, w: 489, h: 927 } },
	superwin: { bg: 'waWinSuperBg', l: 'waWinSuperFgL', r: 'waWinSuperFgR', fl: { x: 80, y: 45, w: 348, h: 959 }, fr: { x: 1491, y: 45, w: 349, h: 959 } },
	mega: { bg: 'waWinMegaBg', l: 'waWinMegaFgL', r: 'waWinMegaFgR', fl: { x: 35, y: 168, w: 525, h: 732 }, fr: { x: 1359, y: 167, w: 525, h: 733 } },
	epic: { bg: 'waWinEpicBg', l: 'waWinEpicFgL', r: 'waWinEpicFgR', fl: { x: 6, y: 130, w: 434, h: 782 }, fr: { x: 1481, y: 131, w: 431, h: 781 } },
} as const;
