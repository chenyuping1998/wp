// Tan Lines HUD / bet-bar / big-win art (new-games/tan-lines/art/2026-12-17-batch1, export_C.py and export_E.py).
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

	// ── old bet bar art still read elsewhere: the buy plate (IntroFeatures' buy panel), the spin roundel and four
	// menu icons (BarIcon, the rules page's controls guide). The bar itself draws game/barKit.ts (12-17).
	waUiBuy: { type: 'sprite', src: new URL('../../assets/sprites/tanLinesHud/buy_plate.png', import.meta.url).href, preload: true },
	waUiSpin: { type: 'sprite', src: new URL('../../assets/sprites/tanLinesHud/spin_plate.png', import.meta.url).href, preload: true },
	waIconSettings: { type: 'sprite', src: new URL('../../assets/sprites/wildAlchemyHud/icon_settings.png', import.meta.url).href, preload: true },
	waIconInfo: { type: 'sprite', src: new URL('../../assets/sprites/wildAlchemyHud/icon_info.png', import.meta.url).href, preload: true },
	waIconPayTable: { type: 'sprite', src: new URL('../../assets/sprites/wildAlchemyHud/icon_payTable.png', import.meta.url).href, preload: true },
	waIconSoundOn: { type: 'sprite', src: new URL('../../assets/sprites/wildAlchemyHud/icon_soundOn.png', import.meta.url).href, preload: true },

	// ── big-win scenes (Win.svelte / BigWinFx): one beach plate per tier and that tier's player — wind-up and strike
	// frames and her own ball (art batch E 12-17, tools/export_E.py; players Stone 12-17)
	tlWinBigBg: { type: 'sprite', src: new URL('../../assets/sprites/tanLinesHud/win/win_big_bg.jpg', import.meta.url).href },
	tlWinSuperBg: { type: 'sprite', src: new URL('../../assets/sprites/tanLinesHud/win/win_super_bg.jpg', import.meta.url).href },
	tlWinMegaBg: { type: 'sprite', src: new URL('../../assets/sprites/tanLinesHud/win/win_mega_bg.jpg', import.meta.url).href },
	tlWinEpicBg: { type: 'sprite', src: new URL('../../assets/sprites/tanLinesHud/win/win_epic_bg.jpg', import.meta.url).href },
	tlWinH1Wind: { type: 'sprite', src: new URL('../../assets/sprites/tanLinesHud/win/h1_wind.png', import.meta.url).href },
	tlWinH1Strike: { type: 'sprite', src: new URL('../../assets/sprites/tanLinesHud/win/h1_strike.png', import.meta.url).href },
	tlWinH1Ball: { type: 'sprite', src: new URL('../../assets/sprites/tanLinesHud/win/h1_ball.png', import.meta.url).href },
	tlWinH3Wind: { type: 'sprite', src: new URL('../../assets/sprites/tanLinesHud/win/h3_wind.png', import.meta.url).href },
	tlWinH3Strike: { type: 'sprite', src: new URL('../../assets/sprites/tanLinesHud/win/h3_strike.png', import.meta.url).href },
	tlWinH3Ball: { type: 'sprite', src: new URL('../../assets/sprites/tanLinesHud/win/h3_ball.png', import.meta.url).href },
	tlWinCaptainWind: { type: 'sprite', src: new URL('../../assets/sprites/tanLinesHud/win/captain_wind.png', import.meta.url).href },
	tlWinCaptainStrike: { type: 'sprite', src: new URL('../../assets/sprites/tanLinesHud/win/captain_strike.png', import.meta.url).href },
	tlWinCaptainBall: { type: 'sprite', src: new URL('../../assets/sprites/tanLinesHud/win/captain_ball.png', import.meta.url).href },
	tlWinAceWind: { type: 'sprite', src: new URL('../../assets/sprites/tanLinesHud/win/ace_wind.png', import.meta.url).href },
	tlWinAceStrike: { type: 'sprite', src: new URL('../../assets/sprites/tanLinesHud/win/ace_strike.png', import.meta.url).href },
	tlWinAceBall: { type: 'sprite', src: new URL('../../assets/sprites/tanLinesHud/win/ace_ball.png', import.meta.url).href },
	// ── buy-menu ticket scenes (ModalBuyBonus, read as DOM images; art batch E): QUALIFIER morning court, ROUND OF 16
	// the two balls, DRAW the draw drum, SEMIFINAL the night final
	tlBuyQualifier: { type: 'sprite', src: new URL('../../assets/sprites/tanLinesUi/buy/qualifier.jpg', import.meta.url).href },
	tlBuyRound16: { type: 'sprite', src: new URL('../../assets/sprites/tanLinesUi/buy/round16.jpg', import.meta.url).href },
	tlBuyDraw: { type: 'sprite', src: new URL('../../assets/sprites/tanLinesUi/buy/draw.jpg', import.meta.url).href },
	tlBuySemifinal: { type: 'sprite', src: new URL('../../assets/sprites/tanLinesUi/buy/semifinal.jpg', import.meta.url).href },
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

/** Each big-win tier's plate and player: BIG the overhead set (h1, day), SUPER the forearm pass (h3, golden hour),
 * MEGA the block at the net (captain, floodlights), EPIC the jump serve (ace, fireworks); MAX reuses EPIC. */
export const WIN_SCENES = {
	// windBall: her wind-up frame already holds the next ball (toss, set, incoming pass), so the ball she hit must be
	// gone before she is back in it — two balls on screen otherwise
	big: { bg: 'tlWinBigBg', player: 'h1', windBall: true, keys: { wind: 'tlWinH1Wind', strike: 'tlWinH1Strike', ball: 'tlWinH1Ball' } },
	superwin: { bg: 'tlWinSuperBg', player: 'h3', windBall: true, keys: { wind: 'tlWinH3Wind', strike: 'tlWinH3Strike', ball: 'tlWinH3Ball' } },
	mega: { bg: 'tlWinMegaBg', player: 'captain', windBall: false, keys: { wind: 'tlWinCaptainWind', strike: 'tlWinCaptainStrike', ball: 'tlWinCaptainBall' } },
	epic: { bg: 'tlWinEpicBg', player: 'ace', windBall: true, keys: { wind: 'tlWinAceWind', strike: 'tlWinAceStrike', ball: 'tlWinAceBall' } },
} as const;

/** Frame metrics measured by export_E.py: sizes, the feet's x (the two frames are aligned on it), where the ball
 * leaves the strike frame, and whether the strike is drawn airborne (jump serve, block). */
export { default as WIN_PLAYERS } from './winPlayers.json';
