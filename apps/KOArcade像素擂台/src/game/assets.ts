import assetsBounty from './assetsBounty';

// The existing keys form the renderers' asset contract. Loot Knight artwork and
// sprite sheets are built by design/build_loot_knight_art.py.
export default {
	// soft-falloff FX textures — every particle in the game is one of these,
	// tinted and drawn additively
	fxGlow: {
		type: 'sprite',
		src: new URL('../../assets/sprites/common/fx/soft/fx_glow.png', import.meta.url).href,
		preload: false,
	},
	fxStar: {
		type: 'sprite',
		src: new URL('../../assets/sprites/common/fx/soft/fx_star.png', import.meta.url).href,
		preload: false,
	},
	fxStreak: {
		type: 'sprite',
		src: new URL('../../assets/sprites/common/fx/soft/fx_streak.png', import.meta.url).href,
		preload: false,
	},
	fxVignette: {
		type: 'sprite',
		src: new URL('../../assets/sprites/common/fx/soft/fx_vignette.png', import.meta.url).href,
		preload: false,
	},
	// ── KO Arcade figures: batch 0 direction sheets, pixelized (design/cels/ko_batch0.py), stand-ins until the
	// drawn frames arrive. Fighters 160x160 art px, feet at 150; the boss 240x240, feet at 230 (fightRules.ts).
	// 12-18 KO Arcade drawn fighters (batch 2 keys + in-betweens; design/cels/build_ko_cels.py). Keys: fighterSheets.ts
	koMasterIdle: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/cast/master_idle.json', import.meta.url).href, preload: true },
	koMasterWatch: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/cast/master_watch.json', import.meta.url).href, preload: true },
	koMasterJab: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/cast/master_jab.json', import.meta.url).href, preload: false },
	koMasterSuperCol: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/cast/master_super_col.json', import.meta.url).href, preload: false },
	koMasterSuperRow: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/cast/master_super_row.json', import.meta.url).href, preload: false },
	koMasterFinisher: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/cast/master_finisher.json', import.meta.url).href, preload: false },
	koMasterWinSmall: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/cast/master_win_small.json', import.meta.url).href, preload: false },
	koMasterWinBig: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/cast/master_win_big.json', import.meta.url).href, preload: false },
	koMasterWinBigLow: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/cast/master_win_big_low.json', import.meta.url).href, preload: false },
	koMasterSigh: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/cast/master_sigh.json', import.meta.url).href, preload: false },
	koMasterCutin: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/cast/master_cutin.json', import.meta.url).href, preload: false },
	koWrestlerIdle: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/cast/wrestler_idle.json', import.meta.url).href, preload: true },
	koWrestlerWatch: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/cast/wrestler_watch.json', import.meta.url).href, preload: true },
	koWrestlerJab: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/cast/wrestler_jab.json', import.meta.url).href, preload: false },
	koWrestlerSuperCol: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/cast/wrestler_super_col.json', import.meta.url).href, preload: false },
	koWrestlerSuperRow: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/cast/wrestler_super_row.json', import.meta.url).href, preload: false },
	koWrestlerFinisher: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/cast/wrestler_finisher.json', import.meta.url).href, preload: false },
	koWrestlerWinSmall: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/cast/wrestler_win_small.json', import.meta.url).href, preload: false },
	koWrestlerWinBig: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/cast/wrestler_win_big.json', import.meta.url).href, preload: false },
	koWrestlerWinBigLow: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/cast/wrestler_win_big_low.json', import.meta.url).href, preload: false },
	koWrestlerSigh: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/cast/wrestler_sigh.json', import.meta.url).href, preload: false },
	koWrestlerCutin: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/cast/wrestler_cutin.json', import.meta.url).href, preload: false },
	koRobotIdle: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/cast/robot_idle.json', import.meta.url).href, preload: true },
	koRobotWatch: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/cast/robot_watch.json', import.meta.url).href, preload: true },
	koRobotJab: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/cast/robot_jab.json', import.meta.url).href, preload: false },
	koRobotSuperCol: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/cast/robot_super_col.json', import.meta.url).href, preload: false },
	koRobotSuperRow: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/cast/robot_super_row.json', import.meta.url).href, preload: false },
	koRobotFinisher: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/cast/robot_finisher.json', import.meta.url).href, preload: false },
	koRobotWinSmall: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/cast/robot_win_small.json', import.meta.url).href, preload: false },
	koRobotWinBig: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/cast/robot_win_big.json', import.meta.url).href, preload: false },
	koRobotWinBigLow: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/cast/robot_win_big_low.json', import.meta.url).href, preload: false },
	koRobotSigh: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/cast/robot_sigh.json', import.meta.url).href, preload: false },
	koRobotCutin: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/cast/robot_cutin.json', import.meta.url).href, preload: false },
	koWrestlerRun: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/cast/wrestler_run.json', import.meta.url).href, preload: false },
	koMaster: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/cast/master.png', import.meta.url).href, preload: true },
	koWrestler: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/cast/wrestler.png', import.meta.url).href, preload: true },
	koRobot: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/cast/robot.png', import.meta.url).href, preload: true },
	koBoss: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/cast/boss.png', import.meta.url).href, preload: true },
	// ── symbols (sprites/common/symbols, 384 px; export 1123) ───────────
	// H1-H5 premiums, L1-L4 = A K Q J (four colours), VS / KILL feature icons, S (SCATTER lettered on
	// its ribbon in the art: never typeset again), W = the WILD lettering alone (its road is card_W).
	// Keys keep the inherited bb* prefix (design/INHERITED.md); the files are this game's.
	bbH1: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/symbols/H1.png', import.meta.url).href, preload: false },
	bbH2: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/symbols/H2.png', import.meta.url).href, preload: false },
	bbH3: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/symbols/H3.png', import.meta.url).href, preload: false },
	bbH4: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/symbols/H4.png', import.meta.url).href, preload: false },
	bbH5: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/symbols/H5.png', import.meta.url).href, preload: false },
	bbL1: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/symbols/L1.png', import.meta.url).href, preload: false },
	bbL2: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/symbols/L2.png', import.meta.url).href, preload: false },
	bbL3: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/symbols/L3.png', import.meta.url).href, preload: false },
	bbL4: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/symbols/L4.png', import.meta.url).href, preload: false },
	bbW: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/symbols/blank.png', import.meta.url).href, preload: false },
	bbVS: { type: 'sprite', src: new URL('../../assets/sprites/common/symbols/VS.png', import.meta.url).href, preload: false },
	bbKILL: { type: 'sprite', src: new URL('../../assets/sprites/common/symbols/KILL.png', import.meta.url).href, preload: false },
	bbS: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/symbols/S.png', import.meta.url).href, preload: false },
	// ── Hairpin Heat car (brief 1123B, carTimeline.ts CAR_KEYS): hand-drawn frames exported by
	// art/2026-11-23-car-frames-r2/review/export_car_atlas.py. car_rest = drawing 00 alone (the reel icon,
	// pay table, rules); the launch (8 drawings) and drive loop (4) sheets carry a ground-line anchor per frame.
	hhCarRest: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/symbols/blank.png', import.meta.url).href, preload: false },
	// the side drivers' hand-drawn big-win reactions (game/castBigTimeline.ts, 11-27 review fix): played instead of
	// the rigs' win_big on the side band and on the FG / big-win cards
	// 12-02 the duel loser's hand-drawn reaction (art/2026-12-02-duel-lose; rest + 4 drawings, the win_big atlases' px scale)
	// the rival's blue car (DuelReel placeholder, brief 1123C §6): same export, same anchors
	// WILD road tile at 2x (448x294, one cell, tiles top to bottom)
	hhRoadTile: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/symbols/blank.png', import.meta.url).href, preload: false },
	// car fx (brief 1123C §5): smoke puffs (normal blend), burnout plumes (200x300, bottom-anchored, normal
	// blend), sparks (omen kerb frame), the three multiplier plates and the WILD wordmark
	hhSpark0: { type: 'sprite', src: new URL('../../assets/sprites/common/fx/spark_0.png', import.meta.url).href, preload: false },
	hhSpark1: { type: 'sprite', src: new URL('../../assets/sprites/common/fx/spark_1.png', import.meta.url).href, preload: false },
	hhSpark2: { type: 'sprite', src: new URL('../../assets/sprites/common/fx/spark_2.png', import.meta.url).href, preload: false },
	hhSpark3: { type: 'sprite', src: new URL('../../assets/sprites/common/fx/spark_3.png', import.meta.url).href, preload: false },
	hhSpark4: { type: 'sprite', src: new URL('../../assets/sprites/common/fx/spark_4.png', import.meta.url).href, preload: false },
	hhSpark5: { type: 'sprite', src: new URL('../../assets/sprites/common/fx/spark_5.png', import.meta.url).href, preload: false },
	// 12-02 themed free-games cards (art/2026-12-02-fg-cards; FreeSpinAnimation `art`)
	// finish line + banner (SlashReel placeholder), the chequered-flag wipe, coins / streamers / confetti / stars
	// brief 1123D: the waving flag (8 drawings, one glove anchor; flagTimeline.ts plays 9 steps of it), the
	// starting-grid box painted on the road, tyre skid marks and speed streaks (both drawn horizontal: the
	// reels rotate them a quarter turn to lie along the road)

	hhCoin0: { type: 'sprite', src: new URL('../../assets/sprites/common/fx/coin_0.png', import.meta.url).href, preload: false },
	hhCoin1: { type: 'sprite', src: new URL('../../assets/sprites/common/fx/coin_1.png', import.meta.url).href, preload: false },
	hhCoin2: { type: 'sprite', src: new URL('../../assets/sprites/common/fx/coin_2.png', import.meta.url).href, preload: false },
	hhCoin3: { type: 'sprite', src: new URL('../../assets/sprites/common/fx/coin_3.png', import.meta.url).href, preload: false },
	hhCoin4: { type: 'sprite', src: new URL('../../assets/sprites/common/fx/coin_4.png', import.meta.url).href, preload: false },
	hhCoin5: { type: 'sprite', src: new URL('../../assets/sprites/common/fx/coin_5.png', import.meta.url).href, preload: false },
	hhCoin6: { type: 'sprite', src: new URL('../../assets/sprites/common/fx/coin_6.png', import.meta.url).href, preload: false },
	hhCoin7: { type: 'sprite', src: new URL('../../assets/sprites/common/fx/coin_7.png', import.meta.url).href, preload: false },
	hhStreamer0: { type: 'sprite', src: new URL('../../assets/sprites/common/fx/streamer_0.png', import.meta.url).href, preload: false },
	hhStreamer1: { type: 'sprite', src: new URL('../../assets/sprites/common/fx/streamer_1.png', import.meta.url).href, preload: false },
	hhStreamer2: { type: 'sprite', src: new URL('../../assets/sprites/common/fx/streamer_2.png', import.meta.url).href, preload: false },
	hhConfetti0: { type: 'sprite', src: new URL('../../assets/sprites/common/fx/confetti_0.png', import.meta.url).href, preload: false },
	hhConfetti1: { type: 'sprite', src: new URL('../../assets/sprites/common/fx/confetti_1.png', import.meta.url).href, preload: false },
	hhConfetti2: { type: 'sprite', src: new URL('../../assets/sprites/common/fx/confetti_2.png', import.meta.url).href, preload: false },
	hhStar1: { type: 'sprite', src: new URL('../../assets/sprites/common/fx/star_1.png', import.meta.url).href, preload: false },
	// the two drivers as stills (intro / outro / buy cards / big win) until the rigs arrive (brief 1123C §8-9)
	hhDriver: { type: 'sprite', src: new URL('../../assets/sprites/common/people/driver.png', import.meta.url).href, preload: false },
	hhRival: { type: 'sprite', src: new URL('../../assets/sprites/common/people/rival.png', import.meta.url).href, preload: false },

	sound: {
		type: 'audio',
		src: new URL('../../assets/audio/sounds.json', import.meta.url).href,
		preload: true,
	},
	// ── Hero Squad batch 1 + 2 (12-11, design/cels/build_hero_cels.py): the three heroes, their WILD tiles, frame acts ──
	hsKnightTileLand: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/mech/w_master_land.json', import.meta.url).href, preload: false },
	hsKnightTile: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/mech/w_master.png', import.meta.url).href, preload: false },
	hsMageTileLand: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/mech/w_robot_land.json', import.meta.url).href, preload: false },
	hsMageTile: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/mech/w_robot.png', import.meta.url).href, preload: false },
	hsArcherTileLand: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/mech/w_wrestler_land.json', import.meta.url).href, preload: false },
	hsArcherTile: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/mech/w_wrestler.png', import.meta.url).href, preload: false },
	// 12-19 the KO tile split into a base and its two letters, which jump (design/cels/build_ko_tile_letters.py)
	hsKnightTileBase: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/mech/w_master_base.png', import.meta.url).href, preload: false },
	hsKnightTileK: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/mech/w_master_k.png', import.meta.url).href, preload: false },
	hsKnightTileO: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/mech/w_master_o.png', import.meta.url).href, preload: false },
	hsMageTileBase: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/mech/w_robot_base.png', import.meta.url).href, preload: false },
	hsMageTileK: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/mech/w_robot_k.png', import.meta.url).href, preload: false },
	hsMageTileO: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/mech/w_robot_o.png', import.meta.url).href, preload: false },
	hsArcherTileBase: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/mech/w_wrestler_base.png', import.meta.url).href, preload: false },
	hsArcherTileK: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/mech/w_wrestler_k.png', import.meta.url).href, preload: false },
	hsArcherTileO: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/mech/w_wrestler_o.png', import.meta.url).href, preload: false },
	// Hero Squad 12-11 second delivery (design/cels/build_hero_cels.py): §3-1 reactions, board heroes, bust idle,
	// the badge wins, the free-game crest (landing, win) and its flips to the three owners
	// 12-13 third round (design/cels/build_hero_round3.py): kneel-down disappointment + stand-up (Loot Knight's set), idle flourish
	// 12-18 KO Arcade free-game word marks (design/build_ko_words.py), 216x44 art, x3
	// 12-18 KO batch 3 symbol frames (design/cels/build_ko_batch3_cels.py): koXf1..15 acts (56 px), koIdleXf1..12 idles (58 px)
	koSymH1ActSheet: { type: 'sprites', src: new URL('../../assets/sprites/koArcade/symbols/H1_act.json', import.meta.url).href, preload: false },
	koSymH1IdleSheet: { type: 'sprites', src: new URL('../../assets/sprites/koArcade/symbols/H1_idle.json', import.meta.url).href, preload: false },
	koSymH2ActSheet: { type: 'sprites', src: new URL('../../assets/sprites/koArcade/symbols/H2_act.json', import.meta.url).href, preload: false },
	koSymH2IdleSheet: { type: 'sprites', src: new URL('../../assets/sprites/koArcade/symbols/H2_idle.json', import.meta.url).href, preload: false },
	koSymH3ActSheet: { type: 'sprites', src: new URL('../../assets/sprites/koArcade/symbols/H3_act.json', import.meta.url).href, preload: false },
	koSymH3IdleSheet: { type: 'sprites', src: new URL('../../assets/sprites/koArcade/symbols/H3_idle.json', import.meta.url).href, preload: false },
	koSymH4ActSheet: { type: 'sprites', src: new URL('../../assets/sprites/koArcade/symbols/H4_act.json', import.meta.url).href, preload: false },
	koSymH4IdleSheet: { type: 'sprites', src: new URL('../../assets/sprites/koArcade/symbols/H4_idle.json', import.meta.url).href, preload: false },
	koSymH5ActSheet: { type: 'sprites', src: new URL('../../assets/sprites/koArcade/symbols/H5_act.json', import.meta.url).href, preload: false },
	koSymH5IdleSheet: { type: 'sprites', src: new URL('../../assets/sprites/koArcade/symbols/H5_idle.json', import.meta.url).href, preload: false },
	koSymL1ActSheet: { type: 'sprites', src: new URL('../../assets/sprites/koArcade/symbols/L1_act.json', import.meta.url).href, preload: false },
	koSymL1IdleSheet: { type: 'sprites', src: new URL('../../assets/sprites/koArcade/symbols/L1_idle.json', import.meta.url).href, preload: false },
	koSymL2ActSheet: { type: 'sprites', src: new URL('../../assets/sprites/koArcade/symbols/L2_act.json', import.meta.url).href, preload: false },
	koSymL2IdleSheet: { type: 'sprites', src: new URL('../../assets/sprites/koArcade/symbols/L2_idle.json', import.meta.url).href, preload: false },
	koSymL3ActSheet: { type: 'sprites', src: new URL('../../assets/sprites/koArcade/symbols/L3_act.json', import.meta.url).href, preload: false },
	koSymL3IdleSheet: { type: 'sprites', src: new URL('../../assets/sprites/koArcade/symbols/L3_idle.json', import.meta.url).href, preload: false },
	koSymL4ActSheet: { type: 'sprites', src: new URL('../../assets/sprites/koArcade/symbols/L4_act.json', import.meta.url).href, preload: false },
	koSymL4IdleSheet: { type: 'sprites', src: new URL('../../assets/sprites/koArcade/symbols/L4_idle.json', import.meta.url).href, preload: false },
	koSymSActSheet: { type: 'sprites', src: new URL('../../assets/sprites/koArcade/symbols/S_act.json', import.meta.url).href, preload: false },
	koSymSIdleSheet: { type: 'sprites', src: new URL('../../assets/sprites/koArcade/symbols/S_idle.json', import.meta.url).href, preload: false },
	// 12-18 KO batch 3 backdrop life (components/KoSceneLife.svelte, game/koSceneLife.ts)
	koObjLanterns: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/scene/lanterns.json', import.meta.url).href, preload: false },
	koObjCat: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/scene/cat.json', import.meta.url).href, preload: false },
	koObjLamp: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/scene/lamp.json', import.meta.url).href, preload: false },
	koObjBeacon: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/scene/beacon.json', import.meta.url).href, preload: false },
	koObjCrowdA: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/scene/crowd_a.json', import.meta.url).href, preload: false },
	koObjCrowdB: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/scene/crowd_b.json', import.meta.url).href, preload: false },
	koSceneMgNeonOffFar: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/scene/mg_neon_off_far.png', import.meta.url).href, preload: false },
	koSceneMgNeonOffPort: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/scene/mg_neon_off_port.png', import.meta.url).href, preload: false },
	// 12-19 the MG neon's colour cycle, tower rim light and puddles following it (design/cels/build_ko_neon_cycle.py)
	koSceneMgNeonCycleFar: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/scene/mg_neon_cycle_far.json', import.meta.url).href, preload: false },
	koSceneMgNeonCyclePort: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/scene/mg_neon_cycle_port.json', import.meta.url).href, preload: false },
	// 12-18 KO batch 3 fight HUD (FightHud.svelte)
	koKoCounter: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/mech/ko_counter.json', import.meta.url).href, preload: false },
	koPlateThug: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/mech/plate_thug.png', import.meta.url).href, preload: false },
	koPlateSumo: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/mech/plate_sumo.png', import.meta.url).href, preload: false },
	koPlateNinja: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/mech/plate_ninja.png', import.meta.url).href, preload: false },
	koPlateChamp: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/mech/plate_champ.png', import.meta.url).href, preload: false },
	koPlateBoss: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/mech/plate_boss.png', import.meta.url).href, preload: false },
	koMultBronze: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/mech/mult_bronze.png', import.meta.url).href, preload: false },
	koMultSilver: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/mech/mult_silver.png', import.meta.url).href, preload: false },
	koMultGold: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/mech/mult_gold.png', import.meta.url).href, preload: false },
	koMultRainbow: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/mech/mult_rainbow.png', import.meta.url).href, preload: false },
	// 12-18 KO batch 3 opponents (FightFigure.svelte, fighterSheets.ts OPPONENT_TABLES) and fist projectiles (HeroStage jab)
	koOppThugEnter: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/opponents/thug_enter.json', import.meta.url).href, preload: false },
	koOppThugIdle: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/opponents/thug_idle.json', import.meta.url).href, preload: false },
	koOppThugHitSmall: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/opponents/thug_hit_small.json', import.meta.url).href, preload: false },
	koOppThugHitBig: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/opponents/thug_hit_big.json', import.meta.url).href, preload: false },
	koOppThugKo: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/opponents/thug_ko.json', import.meta.url).href, preload: false },
	koOppSumoEnter: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/opponents/sumo_enter.json', import.meta.url).href, preload: false },
	koOppSumoIdle: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/opponents/sumo_idle.json', import.meta.url).href, preload: false },
	koOppSumoHitSmall: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/opponents/sumo_hit_small.json', import.meta.url).href, preload: false },
	koOppSumoHitBig: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/opponents/sumo_hit_big.json', import.meta.url).href, preload: false },
	koOppSumoKo: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/opponents/sumo_ko.json', import.meta.url).href, preload: false },
	koOppNinjaEnter: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/opponents/ninja_enter.json', import.meta.url).href, preload: false },
	koOppNinjaIdle: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/opponents/ninja_idle.json', import.meta.url).href, preload: false },
	koOppNinjaHitSmall: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/opponents/ninja_hit_small.json', import.meta.url).href, preload: false },
	koOppNinjaHitBig: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/opponents/ninja_hit_big.json', import.meta.url).href, preload: false },
	koOppNinjaKo: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/opponents/ninja_ko.json', import.meta.url).href, preload: false },
	koOppChampEnter: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/opponents/champ_enter.json', import.meta.url).href, preload: false },
	koOppChampIdle: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/opponents/champ_idle.json', import.meta.url).href, preload: false },
	koOppChampHitSmall: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/opponents/champ_hit_small.json', import.meta.url).href, preload: false },
	koOppChampHitBig: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/opponents/champ_hit_big.json', import.meta.url).href, preload: false },
	koOppChampKo: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/opponents/champ_ko.json', import.meta.url).href, preload: false },
	koOppBossEnter: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/opponents/boss_enter.json', import.meta.url).href, preload: false },
	koOppBossIdle: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/opponents/boss_idle.json', import.meta.url).href, preload: false },
	koOppBossHitSmall: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/opponents/boss_hit_small.json', import.meta.url).href, preload: false },
	koOppBossHitBig: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/opponents/boss_hit_big.json', import.meta.url).href, preload: false },
	koOppBossKo: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/opponents/boss_ko.json', import.meta.url).href, preload: false },
	kofx_charge_archer: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/fx/kofx_charge_archer.json', import.meta.url).href, preload: true }, // 12-19 pixelfx (MIT), design/build_ko_fx.py
	kofx_charge_knight: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/fx/kofx_charge_knight.json', import.meta.url).href, preload: true }, // 12-19 pixelfx (MIT), design/build_ko_fx.py
	kofx_charge_mage: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/fx/kofx_charge_mage.json', import.meta.url).href, preload: true }, // 12-19 pixelfx (MIT), design/build_ko_fx.py
	kofx_hit_archer: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/fx/kofx_hit_archer.json', import.meta.url).href, preload: true }, // 12-19 pixelfx (MIT), design/build_ko_fx.py
	kofx_hit_knight: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/fx/kofx_hit_knight.json', import.meta.url).href, preload: true }, // 12-19 pixelfx (MIT), design/build_ko_fx.py
	kofx_hit_mage: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/fx/kofx_hit_mage.json', import.meta.url).href, preload: true }, // 12-19 pixelfx (MIT), design/build_ko_fx.py
	kofx_pave_archer: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/fx/kofx_pave_archer.json', import.meta.url).href, preload: true }, // 12-19 pixelfx (MIT), design/build_ko_fx.py
	kofx_pave_knight: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/fx/kofx_pave_knight.json', import.meta.url).href, preload: true }, // 12-19 pixelfx (MIT), design/build_ko_fx.py
	kofx_pave_mage: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/fx/kofx_pave_mage.json', import.meta.url).href, preload: true }, // 12-19 pixelfx (MIT), design/build_ko_fx.py
	kofx_dust: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/fx/ko_dust.json', import.meta.url).href, preload: true }, // 12-19 pixelfx (MIT), design/build_ko_fx.py
	kofx_levelup: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/fx/ko_burst.json', import.meta.url).href, preload: true }, // 12-19 pixelfx (MIT), design/build_ko_fx.py
	kofx_confetti_a: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/fx/kofx_confetti_a.json', import.meta.url).href, preload: true }, // 12-19 pixelfx (MIT), design/build_ko_fx.py
	kofx_confetti_b: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/fx/kofx_confetti_b.json', import.meta.url).href, preload: true }, // 12-19 pixelfx (MIT), design/build_ko_fx.py
	kofx_confetti_c: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/fx/kofx_confetti_c.json', import.meta.url).href, preload: true }, // 12-19 pixelfx (MIT), design/build_ko_fx.py
	// 12-19 第 4 批 (design/cels/build_ko_batch4_cels.py)
	koWordDrunkenSweep: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/hud/words/drunken_sweep.png', import.meta.url).href, preload: false },
	koWordClotheslineCrash: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/hud/words/clothesline_crash.png', import.meta.url).href, preload: false },
	koWordRocketUppercut: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/hud/words/rocket_uppercut.png', import.meta.url).href, preload: false },
	koWordTripleKo: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/hud/words/triple_ko.png', import.meta.url).href, preload: false },
	koWordKo: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/hud/words/ko.png', import.meta.url).href, preload: true },
	koWordPerfect: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/hud/words/perfect.png', import.meta.url).href, preload: true },
	koWordChallenger: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/hud/words/challenger.png', import.meta.url).href, preload: true },
	koWordVs: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/hud/words/vs.png', import.meta.url).href, preload: false },
	koWordRound: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/hud/words/round.png', import.meta.url).href, preload: true },
	koWordFight: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/hud/words/fight.png', import.meta.url).href, preload: true },
	koBanner: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/hud/banner.json', import.meta.url).href, preload: true },
	koCursor1p: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/hud/cursor_1p.png', import.meta.url).href, preload: true },
	koBigWinBg1: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/scene/bigwin_bg_1.png', import.meta.url).href, preload: true },
	koBigWinBg2: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/scene/bigwin_bg_2.png', import.meta.url).href, preload: true },
	koBigWinBg3: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/scene/bigwin_bg_3.png', import.meta.url).href, preload: true },
	koMasterFist: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/fx/master_fist.json', import.meta.url).href, preload: true },
	koMasterFistHeavy: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/fx/master_fist_heavy.json', import.meta.url).href, preload: true },
	koWrestlerFist: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/fx/wrestler_fist.json', import.meta.url).href, preload: true },
	koWrestlerFistHeavy: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/fx/wrestler_fist_heavy.json', import.meta.url).href, preload: true },
	koRobotFist: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/fx/robot_fist.json', import.meta.url).href, preload: true },
	koRobotFistHeavy: { type: 'spriteSheet', src: new URL('../../assets/sprites/koArcade/fx/robot_fist_heavy.json', import.meta.url).href, preload: true },
	koWordSurvival: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/hud/words/survival.png', import.meta.url).href, preload: false },
	koWordSuper: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/hud/words/super_survival.png', import.meta.url).href, preload: false },
	koWordUltra: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/hud/words/ultra_survival.png', import.meta.url).href, preload: false },
	// the ULTRA transition's centre word (110x34 art, x6)
	koUltraBig: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/hud/words/ultra_big.png', import.meta.url).href, preload: true },
	hsWinPlate: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/hud/big_win_plate.png', import.meta.url).href, preload: false }, // 12-12 big-win amount plate (batch 4)
	hsQuestScroll: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/hud/fg_spins_counter.png', import.meta.url).href, preload: false }, // 12-11 batch 4 (design/cels/build_hero_ui.py)
	hsTotalCard: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/hud/fg_result_plate.png', import.meta.url).href, preload: false }, // 12-11 batch 4 (design/cels/build_hero_ui.py)
	// 12-13 third round (design/cels/build_hero_round3.py): kneel-down disappointment + stand-up (Loot Knight's set), idle flourish
	// 12-13 third round (design/cels/build_hero_round3.py): kneel-down disappointment + stand-up (Loot Knight's set), idle flourish
	hsHeroBadgeT: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/symbols/blank.png', import.meta.url).href, preload: false },
	hsHeroBadgeM: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/symbols/blank.png', import.meta.url).href, preload: false },
	hsHeroBadgeA: { type: 'sprite', src: new URL('../../assets/sprites/koArcade/symbols/blank.png', import.meta.url).href, preload: false },
	...assetsBounty,
} as const;
