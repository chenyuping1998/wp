import assetsBounty from './assetsBounty';
import assetsScene from './assetsScene';
import { castSpineOn } from './castSet';

/**
 * The driver's v25 drawn moves (win_big, win, trigger). Not fetched while his rig plays them (12-26, castSet.ts): the rig's one
 * atlas (2048x1000) stands in for these three sheets and the v25 rig's atlas (2048x6083 together).
 */
type Sheet = { type: 'spriteSheet'; src: string; preload: true };
const driverSheets = (castSpineOn('driver')
	? {}
	: {
			hhCastBigDriver: { type: 'spriteSheet' as const, src: new URL('../../assets/sprites/hairpinHeat/castbig/driver_win_big.json', import.meta.url).href, preload: true as const },
			hhCastWinDriver: { type: 'spriteSheet' as const, src: new URL('../../assets/sprites/hairpinHeat/castbig/driver_win.json', import.meta.url).href, preload: true as const },
			hhCastTriggerDriver: { type: 'spriteSheet' as const, src: new URL('../../assets/sprites/hairpinHeat/castbig/driver_trigger.json', import.meta.url).href, preload: true as const },
		}) as { hhCastBigDriver: Sheet; hhCastWinDriver: Sheet; hhCastTriggerDriver: Sheet };

/** the rival's three, the same way (12-26) */
const rivalSheets = (castSpineOn('rival')
	? {}
	: {
			hhCastBigRival: { type: 'spriteSheet' as const, src: new URL('../../assets/sprites/hairpinHeat/castbig/rival_win_big.json', import.meta.url).href, preload: true as const },
			hhCastWinRival: { type: 'spriteSheet' as const, src: new URL('../../assets/sprites/hairpinHeat/castbig/rival_win.json', import.meta.url).href, preload: true as const },
			hhCastTriggerRival: { type: 'spriteSheet' as const, src: new URL('../../assets/sprites/hairpinHeat/castbig/rival_trigger.json', import.meta.url).href, preload: true as const },
		}) as { hhCastBigRival: Sheet; hhCastWinRival: Sheet; hhCastTriggerRival: Sheet };

// The asset registry. Every file is Hairpin Heat's (sprites/hairpinHeat/, export 1123). The `bb*` key
// names are inherited from the source game and kept so the consumers did not all change at once
// (design/INHERITED.md); `hh*` keys are new in this game. assetsBounty.ts: HUD, panels, cards, fx;
// assetsScene.ts: scene plates and object layers.
export default {
	// soft-falloff FX textures — every particle in the game is one of these,
	// tinted and drawn additively
	fxGlow: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hairpinHeat/fx/soft/fx_glow.webp', import.meta.url).href,
		preload: true,
	},
	fxStar: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hairpinHeat/fx/soft/fx_star.webp', import.meta.url).href,
		preload: true,
	},
	fxStreak: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hairpinHeat/fx/soft/fx_streak.webp', import.meta.url).href,
		preload: true,
	},
	fxVignette: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hairpinHeat/fx/soft/fx_vignette.webp', import.meta.url).href,
		preload: true,
	},
	// ── symbols (sprites/hairpinHeat/symbols, 384 px; export 1123) ───────────
	// H1-H5 premiums, L1-L4 = A K Q J (four colours), VS / KILL feature icons, S (SCATTER lettered on
	// its ribbon in the art: never typeset again), W = the WILD lettering alone (its road is card_W).
	// Keys keep the inherited bb* prefix (design/INHERITED.md); the files are this game's.
	bbH1: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbols/H1.webp', import.meta.url).href, preload: true },
	bbH2: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbols/H2.webp', import.meta.url).href, preload: true },
	bbH3: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbols/H3.webp', import.meta.url).href, preload: true },
	bbH4: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbols/H4.webp', import.meta.url).href, preload: true },
	bbH5: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbols/H5.webp', import.meta.url).href, preload: true },
	bbL1: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbols/L1.webp', import.meta.url).href, preload: true },
	bbL2: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbols/L2.webp', import.meta.url).href, preload: true },
	bbL3: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbols/L3.webp', import.meta.url).href, preload: true },
	bbL4: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbols/L4.webp', import.meta.url).href, preload: true },
	bbW: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbols/W.webp', import.meta.url).href, preload: true },
	bbVS: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbols/VS.webp', import.meta.url).href, preload: true },
	bbKILL: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbols/KILL.webp', import.meta.url).href, preload: true },
	bbS: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbols/S.webp', import.meta.url).href, preload: true },
	// ── Hairpin Heat car (brief 1123B, carTimeline.ts CAR_KEYS): hand-drawn frames exported by
	// art/2026-11-23-car-frames-r2/review/export_car_atlas.py. car_rest = drawing 00 alone (the reel icon,
	// pay table, rules); the launch (8 drawings) and drive loop (4) sheets carry a ground-line anchor per frame.
	hhCarRest: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/car/car_rest.webp', import.meta.url).href, preload: true },
	hhCarLaunch: { type: 'spriteSheet', src: new URL('../../assets/sprites/hairpinHeat/car/car_launch.json', import.meta.url).href, preload: true },
	hhCarDrive: { type: 'spriteSheet', src: new URL('../../assets/sprites/hairpinHeat/car/car_drive.json', import.meta.url).href, preload: true },
	// the side drivers' hand-drawn big-win reactions (game/castBigTimeline.ts, 11-27 review fix): played instead of
	// the rigs' win_big on the side band and on the FG / big-win cards
	...driverSheets,
	...rivalSheets,
	// 12-09 the drivers' drawn win and trigger moves (game/castBigTimeline.ts CAST_DRAWN; art/2026-12-09-cast-moves)
	// 12-02 the duel loser's hand-drawn reaction (art/2026-12-02-duel-lose; rest + 4 drawings, the win_big atlases' px scale)
	hhCastLoseDriver: { type: 'spriteSheet', src: new URL('../../assets/sprites/hairpinHeat/castbig/driver_lose.json', import.meta.url).href, preload: true },
	hhCastLoseRival: { type: 'spriteSheet', src: new URL('../../assets/sprites/hairpinHeat/castbig/rival_lose.json', import.meta.url).href, preload: true },
	// the rival's blue car (DuelReel placeholder, brief 1123C §6): same export, same anchors
	hhRivalRest: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/car/rival_rest.webp', import.meta.url).href, preload: true },
	hhRivalLaunch: { type: 'spriteSheet', src: new URL('../../assets/sprites/hairpinHeat/car/rival_launch.json', import.meta.url).href, preload: true },
	hhRivalDrive: { type: 'spriteSheet', src: new URL('../../assets/sprites/hairpinHeat/car/rival_drive.json', import.meta.url).href, preload: true },
	// WILD road tile at 2x (448x294, one cell, tiles top to bottom)
	hhRoadTile: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/road_tile.webp', import.meta.url).href, preload: true },
	// car fx (brief 1123C §5): smoke puffs (normal blend), burnout plumes (200x300, bottom-anchored, normal
	// blend), sparks (omen kerb frame), the three multiplier plates and the WILD wordmark
	hhSmoke00: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/smoke_00.webp', import.meta.url).href, preload: true },
	hhSmoke01: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/smoke_01.webp', import.meta.url).href, preload: true },
	hhSmoke02: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/smoke_02.webp', import.meta.url).href, preload: true },
	hhSmoke03: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/smoke_03.webp', import.meta.url).href, preload: true },
	hhSmoke04: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/smoke_04.webp', import.meta.url).href, preload: true },
	hhSmoke05: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/smoke_05.webp', import.meta.url).href, preload: true },
	hhSmoke06: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/smoke_06.webp', import.meta.url).href, preload: true },
	hhSmoke07: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/smoke_07.webp', import.meta.url).href, preload: true },
	hhSmoke08: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/smoke_08.webp', import.meta.url).href, preload: true },
	hhSmoke09: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/smoke_09.webp', import.meta.url).href, preload: true },
	hhSmoke10: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/smoke_10.webp', import.meta.url).href, preload: true },
	hhSmoke11: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/smoke_11.webp', import.meta.url).href, preload: true },
	hhSpark0: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/spark_0.webp', import.meta.url).href, preload: true },
	hhSpark1: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/spark_1.webp', import.meta.url).href, preload: true },
	hhSpark2: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/spark_2.webp', import.meta.url).href, preload: true },
	hhSpark3: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/spark_3.webp', import.meta.url).href, preload: true },
	hhSpark4: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/spark_4.webp', import.meta.url).href, preload: true },
	hhSpark5: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/spark_5.webp', import.meta.url).href, preload: true },
	hhMultPlate0: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/multiplier_plate_0.webp', import.meta.url).href, preload: true },
	hhMultPlate1: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/multiplier_plate_1.webp', import.meta.url).href, preload: true },
	hhMultPlate2: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/multiplier_plate_2.webp', import.meta.url).href, preload: true },
	hhWildWordmark: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/wild_wordmark.webp', import.meta.url).href, preload: true },
	// 12-02 themed free-games cards (art/2026-12-02-fg-cards; FreeSpinAnimation `art`)
	hhFsPitBoard: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/fs_pit_board.webp', import.meta.url).href, preload: true },
	hhFsWinnerWreath: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/fs_winner_wreath.webp', import.meta.url).href, preload: true },
	// 12-03 review fix ("line and symbol win animations lack polish"): lit-cell gold frame (the card's own frame relit,
	// new-games/hairpin-heat/art/2026-12-03-review-fix/tools/build_win_frame.py) and the comic star glints
	hhWinFrame: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/win_frame.webp', import.meta.url).href, preload: true },
	hhWinBurst: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/win_burst.webp', import.meta.url).href, preload: true }, // 12-03 lit-cell ray burst
	hhLineRibbon: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/line_ribbon.webp', import.meta.url).href, preload: true }, // 12-03 painted win line (WinRope)
	// 12-03 bet bar as a painted dashboard (review tag "Poor bet UI bar"): BET window and arrow keys
	hhBetWindow: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/bet_window.webp', import.meta.url).href, preload: true },
	hhStepUp: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/step_up.webp', import.meta.url).href, preload: true },
	hhStepDown: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/step_down.webp', import.meta.url).href, preload: true },
	hhLanePlateRed: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/lane_plate_red.webp', import.meta.url).href, preload: true }, // 12-03 D8 duel lane plate
	hhLanePlateBlue: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/hud/lane_plate_blue.webp', import.meta.url).href, preload: true }, // 12-03 D8 duel lane plate
	hhWildPennant2: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/wild_pennant_2.webp', import.meta.url).href, preload: true }, // 12-02 WILD act (game/wildPennant.ts)
	hhWildPennant3: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/wild_pennant_3.webp', import.meta.url).href, preload: true }, // 12-02 WILD act (game/wildPennant.ts)
	hhWildPennant4: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/wild_pennant_4.webp', import.meta.url).href, preload: true }, // 12-02 WILD act (game/wildPennant.ts)
	hhWildPennant5: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/wild_pennant_5.webp', import.meta.url).href, preload: true }, // 12-02 WILD act (game/wildPennant.ts)
	hhWildPennant6: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/wild_pennant_6.webp', import.meta.url).href, preload: true }, // 12-02 WILD act (game/wildPennant.ts)
	hhWildPennant7: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/symbolFrames/wild_pennant_7.webp', import.meta.url).href, preload: true }, // 12-02 WILD act (game/wildPennant.ts)
	// finish line + banner (SlashReel placeholder), the chequered-flag wipe, coins / streamers / confetti / stars
	hhFinishLine: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/finish/line.webp', import.meta.url).href, preload: true },
	hhFinishBanner: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/finish/banner.webp', import.meta.url).href, preload: true },
	// brief 1123D: the waving flag (8 drawings, one glove anchor; flagTimeline.ts plays 9 steps of it), the
	// starting-grid box painted on the road, tyre skid marks and speed streaks (both drawn horizontal: the
	// reels rotate them a quarter turn to lie along the road)
	hhFlagWave: { type: 'spriteSheet', src: new URL('../../assets/sprites/hairpinHeat/flag/flag_wave.json', import.meta.url).href, preload: true },
	hhGridSlot: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/finish/grid_slot.webp', import.meta.url).href, preload: true },
	hhSkid0: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/skid_0.webp', import.meta.url).href, preload: true },
	hhSkid1: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/skid_1.webp', import.meta.url).href, preload: true },
	hhSkid2: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/skid_2.webp', import.meta.url).href, preload: true },
	hhSkid3: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/skid_3.webp', import.meta.url).href, preload: true },
	hhStreak0: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/streak_0.webp', import.meta.url).href, preload: true },
	hhStreak1: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/streak_1.webp', import.meta.url).href, preload: true },
	hhStreak2: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/streak_2.webp', import.meta.url).href, preload: true },
	hhStreak3: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/streak_3.webp', import.meta.url).href, preload: true },
	hhStreak4: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/streak_4.webp', import.meta.url).href, preload: true },
	hhStreak5: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/streak_5.webp', import.meta.url).href, preload: true },
	hhTransitionFlag: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/transition_flag.jpg', import.meta.url).href, preload: true },
	hhCoin0: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/coin_0.webp', import.meta.url).href, preload: true },
	hhCoin1: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/coin_1.webp', import.meta.url).href, preload: true },
	hhCoin2: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/coin_2.webp', import.meta.url).href, preload: true },
	hhCoin3: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/coin_3.webp', import.meta.url).href, preload: true },
	hhCoin4: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/coin_4.webp', import.meta.url).href, preload: true },
	hhCoin5: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/coin_5.webp', import.meta.url).href, preload: true },
	hhCoin6: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/coin_6.webp', import.meta.url).href, preload: true },
	hhCoin7: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/coin_7.webp', import.meta.url).href, preload: true },
	hhStreamer0: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/streamer_0.webp', import.meta.url).href, preload: true },
	hhStreamer1: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/streamer_1.webp', import.meta.url).href, preload: true },
	hhStreamer2: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/streamer_2.webp', import.meta.url).href, preload: true },
	hhConfetti0: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/confetti_0.webp', import.meta.url).href, preload: true },
	hhConfetti1: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/confetti_1.webp', import.meta.url).href, preload: true },
	hhConfetti2: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/confetti_2.webp', import.meta.url).href, preload: true },
	hhStar0: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/star_0.webp', import.meta.url).href, preload: true },
	hhStar1: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/star_1.webp', import.meta.url).href, preload: true },
	hhStar2: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/star_2.webp', import.meta.url).href, preload: true },
	hhStar3: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/star_3.webp', import.meta.url).href, preload: true },
	// the two drivers as stills (intro / outro / buy cards / big win) until the rigs arrive (brief 1123C §8-9)
	hhDriver: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/people/driver.webp', import.meta.url).href, preload: true },
	hhRival: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/people/rival.webp', import.meta.url).href, preload: true },

	sound: {
		type: 'audio',
		src: new URL('../../assets/audio/sounds.json', import.meta.url).href,
		preload: true,
	},
	...assetsBounty,
	...assetsScene,
} as const;
