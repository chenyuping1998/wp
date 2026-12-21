import assetsBounty from './assetsBounty';

// The existing keys form the renderers' asset contract. Loot Knight artwork and
// sprite sheets are built by design/build_loot_knight_art.py.
export default {
	// soft-falloff FX textures — every particle in the game is one of these,
	// tinted and drawn additively
	fxGlow: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hairpinHeat/fx/soft/fx_glow.png', import.meta.url).href,
		preload: false,
	},
	fxStar: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hairpinHeat/fx/soft/fx_star.png', import.meta.url).href,
		preload: false,
	},
	fxStreak: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hairpinHeat/fx/soft/fx_streak.png', import.meta.url).href,
		preload: false,
	},
	fxVignette: {
		type: 'sprite',
		src: new URL('../../assets/sprites/hairpinHeat/fx/soft/fx_vignette.png', import.meta.url).href,
		preload: false,
	},
	// ── symbols (sprites/lootKnight/symbols, 384 px; export 1123) ───────────
	// H1-H5 premiums, L1-L4 = A K Q J (four colours), VS / KILL feature icons, S (SCATTER lettered on
	// its ribbon in the art: never typeset again), W = the WILD lettering alone (its road is card_W).
	// Keys keep the inherited bb* prefix (design/INHERITED.md); the files are this game's.
	bbH1: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/symbols/H1.png', import.meta.url).href, preload: false },
	bbH2: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/symbols/H2.png', import.meta.url).href, preload: false },
	bbH3: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/symbols/H3.png', import.meta.url).href, preload: false },
	bbH4: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/symbols/H4.png', import.meta.url).href, preload: false },
	bbH5: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/symbols/H5.png', import.meta.url).href, preload: false },
	bbL1: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/symbols/L1.png', import.meta.url).href, preload: false },
	bbL2: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/symbols/L2.png', import.meta.url).href, preload: false },
	bbL3: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/symbols/L3.png', import.meta.url).href, preload: false },
	bbL4: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/symbols/L4.png', import.meta.url).href, preload: false },
	bbW: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/symbols/W.png', import.meta.url).href, preload: false },
	bbVS: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/symbols/VS.png', import.meta.url).href, preload: false },
	bbKILL: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/symbols/KILL.png', import.meta.url).href, preload: true },
	bbS: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/symbols/S.png', import.meta.url).href, preload: false },
	// ── Hairpin Heat car (brief 1123B, carTimeline.ts CAR_KEYS): hand-drawn frames exported by
	// art/2026-11-23-car-frames-r2/review/export_car_atlas.py. car_rest = drawing 00 alone (the reel icon,
	// pay table, rules); the launch (8 drawings) and drive loop (4) sheets carry a ground-line anchor per frame.
	hhCarRest: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/car/car_rest.png', import.meta.url).href, preload: false },
	hhCarLaunch: { type: 'spriteSheet', src: new URL('../../assets/sprites/lootKnight/car/car_launch.json', import.meta.url).href, preload: false },
	hhCarDrive: { type: 'spriteSheet', src: new URL('../../assets/sprites/lootKnight/car/car_drive.json', import.meta.url).href, preload: true },
	// the side drivers' hand-drawn big-win reactions (game/castBigTimeline.ts, 11-27 review fix): played instead of
	// the rigs' win_big on the side band and on the FG / big-win cards
	hhCastBigDriver: { type: 'spriteSheet', src: new URL('../../assets/sprites/lootKnight/castbig/driver_win_big.json', import.meta.url).href, preload: false },
	hhCastBigRival: { type: 'spriteSheet', src: new URL('../../assets/sprites/lootKnight/castbig/rival_win_big.json', import.meta.url).href, preload: false },
	// 12-02 the duel loser's hand-drawn reaction (art/2026-12-02-duel-lose; rest + 4 drawings, the win_big atlases' px scale)
	hhCastLoseDriver: { type: 'spriteSheet', src: new URL('../../assets/sprites/lootKnight/castbig/driver_lose.json', import.meta.url).href, preload: false },
	hhCastLoseRival: { type: 'spriteSheet', src: new URL('../../assets/sprites/lootKnight/castbig/rival_lose.json', import.meta.url).href, preload: false },
	lkKnightSmall: { type: 'spriteSheet', src: new URL('../../assets/sprites/lootKnight/castbig/driver_small.json', import.meta.url).href, preload: false }, // 12-05 small reaction cels
	lkBossSmall: { type: 'spriteSheet', src: new URL('../../assets/sprites/lootKnight/castbig/rival_small.json', import.meta.url).href, preload: false }, // 12-05 small reaction cels
	// 12-12 round 2 (design/cels/round2_cast.py): the idle flourish, the get-up after a lost tease, the duel attack
	lkKnightFlourish: { type: 'spriteSheet', src: new URL('../../assets/sprites/lootKnight/castbig/driver_flourish.json', import.meta.url).href, preload: false },
	lkBossFlourish: { type: 'spriteSheet', src: new URL('../../assets/sprites/lootKnight/castbig/rival_flourish.json', import.meta.url).href, preload: false },
	lkKnightGetup: { type: 'spriteSheet', src: new URL('../../assets/sprites/lootKnight/castbig/driver_getup.json', import.meta.url).href, preload: false },
	lkBossGetup: { type: 'spriteSheet', src: new URL('../../assets/sprites/lootKnight/castbig/rival_getup.json', import.meta.url).href, preload: false },
	lkKnightDuel: { type: 'spriteSheet', src: new URL('../../assets/sprites/lootKnight/castbig/driver_duel.json', import.meta.url).href, preload: false },
	lkBossDuel: { type: 'spriteSheet', src: new URL('../../assets/sprites/lootKnight/castbig/rival_duel.json', import.meta.url).href, preload: false },
	lkLifeMgLand: { type: 'spriteSheet', src: new URL('../../assets/sprites/lootKnight/scene/mg/life_land.json', import.meta.url).href, preload: true }, // 12-05 backdrop life (design/build_scene_life.py)
	lkLifeMgPort: { type: 'spriteSheet', src: new URL('../../assets/sprites/lootKnight/scene/mg/life_port.json', import.meta.url).href, preload: true }, // 12-05 backdrop life (design/build_scene_life.py)
	lkLifeFgLand: { type: 'spriteSheet', src: new URL('../../assets/sprites/lootKnight/scene/fg/life_land.json', import.meta.url).href, preload: true }, // 12-05 backdrop life (design/build_scene_life.py)
	lkLifeFgPort: { type: 'spriteSheet', src: new URL('../../assets/sprites/lootKnight/scene/fg/life_port.json', import.meta.url).href, preload: true }, // 12-05 backdrop life (design/build_scene_life.py)
	lkLifeSfgLand: { type: 'spriteSheet', src: new URL('../../assets/sprites/lootKnight/scene/sfg/life_land.json', import.meta.url).href, preload: true }, // 12-05 backdrop life (design/build_scene_life.py)
	lkLifeCritters: { type: 'spriteSheet', src: new URL('../../assets/sprites/lootKnight/scene/critters.json', import.meta.url).href, preload: true }, // 12-05 backdrop life (design/build_scene_life.py)
	lkKnightWatch: { type: 'spriteSheet', src: new URL('../../assets/sprites/lootKnight/castbig/driver_watch.json', import.meta.url).href, preload: false }, // 12-05 ready pose while the reels spin
	lkBossWatch: { type: 'spriteSheet', src: new URL('../../assets/sprites/lootKnight/castbig/rival_watch.json', import.meta.url).href, preload: false }, // 12-05 ready pose while the reels spin
	lkDuelAuraKnight: { type: 'spriteSheet', src: new URL('../../assets/sprites/lootKnight/fx/duel/aura_knight.json', import.meta.url).href, preload: false }, // 12-05 duel fx from wp/library/pixelfx (MIT)
	lkDuelAuraBoss: { type: 'spriteSheet', src: new URL('../../assets/sprites/lootKnight/fx/duel/aura_boss.json', import.meta.url).href, preload: false }, // 12-05 duel fx from wp/library/pixelfx (MIT)
	lkDuelClash: { type: 'spriteSheet', src: new URL('../../assets/sprites/lootKnight/fx/duel/clash.json', import.meta.url).href, preload: false }, // 12-05 duel fx from wp/library/pixelfx (MIT)
	lkCastSlash: { type: 'spriteSheet', src: new URL('../../assets/sprites/lootKnight/fx/cast/cast_slash.json', import.meta.url).href, preload: false }, // 12-18 side-figure fx, pixelfx melee/sword-slash (MIT), design/build_cast_fx.py
	lkCastLanding: { type: 'spriteSheet', src: new URL('../../assets/sprites/lootKnight/fx/cast/cast_landing.json', import.meta.url).href, preload: false }, // 12-18 side-figure fx, pixelfx impacts/heavy-landing (MIT)
	lkCastClang: { type: 'spriteSheet', src: new URL('../../assets/sprites/lootKnight/fx/cast/cast_clang.json', import.meta.url).href, preload: false }, // 12-18 side-figure fx, pixelfx impacts/parry (MIT)
	lkCastSlam: { type: 'spriteSheet', src: new URL('../../assets/sprites/lootKnight/fx/cast/cast_slam.json', import.meta.url).href, preload: false }, // 12-18 side-figure fx, pixelfx impacts/ground-slam (MIT)
	lkLineSlash: { type: 'spriteSheet', src: new URL('../../assets/sprites/lootKnight/fx/line/proj_knight.json', import.meta.url).href, preload: false }, // 12-19 win-line sword crescent, from Hero Squad fx/proj_knight (pixelfx, MIT)
	lkLineHit: { type: 'spriteSheet', src: new URL('../../assets/sprites/lootKnight/fx/line/hit_knight.json', import.meta.url).href, preload: false }, // 12-19 win-line cell hit, from Hero Squad fx/hit_knight (pixelfx, MIT)
	lkDuelBossPoof: { type: 'spriteSheet', src: new URL('../../assets/sprites/lootKnight/fx/duel/boss_poof.json', import.meta.url).href, preload: false }, // 12-05 duel fx from wp/library/pixelfx (MIT)
	lkDuelKnightHit: { type: 'spriteSheet', src: new URL('../../assets/sprites/lootKnight/fx/duel/knight_hit.json', import.meta.url).href, preload: false }, // 12-05 duel fx from wp/library/pixelfx (MIT)
	lkDuelWinKnight: { type: 'spriteSheet', src: new URL('../../assets/sprites/lootKnight/fx/duel/win_knight.json', import.meta.url).href, preload: false }, // 12-05 duel fx from wp/library/pixelfx (MIT)
	lkDuelWinBoss: { type: 'spriteSheet', src: new URL('../../assets/sprites/lootKnight/fx/duel/win_boss.json', import.meta.url).href, preload: false }, // 12-05 duel fx from wp/library/pixelfx (MIT)
	// the rival's blue car (DuelReel placeholder, brief 1123C §6): same export, same anchors
	hhRivalRest: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/car/rival_rest.png', import.meta.url).href, preload: false },
	hhRivalLaunch: { type: 'spriteSheet', src: new URL('../../assets/sprites/lootKnight/car/rival_launch.json', import.meta.url).href, preload: false },
	hhRivalDrive: { type: 'spriteSheet', src: new URL('../../assets/sprites/lootKnight/car/rival_drive.json', import.meta.url).href, preload: false },
	// WILD road tile at 2x (448x294, one cell, tiles top to bottom)
	hhRoadTile: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/road_tile.png', import.meta.url).href, preload: false },
	// car fx (brief 1123C §5): smoke puffs (normal blend), burnout plumes (200x300, bottom-anchored, normal
	// blend), sparks (omen kerb frame), the three multiplier plates and the WILD wordmark
	hhSmoke00: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/smoke_00.png', import.meta.url).href, preload: false },
	hhSmoke01: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/smoke_01.png', import.meta.url).href, preload: false },
	hhSmoke02: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/smoke_02.png', import.meta.url).href, preload: false },
	hhSmoke03: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/smoke_03.png', import.meta.url).href, preload: false },
	hhSmoke04: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/smoke_04.png', import.meta.url).href, preload: false },
	hhSmoke05: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/smoke_05.png', import.meta.url).href, preload: false },
	hhSmoke06: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/smoke_06.png', import.meta.url).href, preload: false },
	hhSmoke07: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/smoke_07.png', import.meta.url).href, preload: false },
	hhSmoke08: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/smoke_08.png', import.meta.url).href, preload: false },
	hhSmoke09: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/smoke_09.png', import.meta.url).href, preload: false },
	hhSmoke10: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/smoke_10.png', import.meta.url).href, preload: false },
	hhSmoke11: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/smoke_11.png', import.meta.url).href, preload: false },
	hhSpark0: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/spark_0.png', import.meta.url).href, preload: false },
	hhSpark1: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/spark_1.png', import.meta.url).href, preload: false },
	hhSpark2: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/spark_2.png', import.meta.url).href, preload: false },
	hhSpark3: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/spark_3.png', import.meta.url).href, preload: false },
	hhSpark4: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/spark_4.png', import.meta.url).href, preload: false },
	hhSpark5: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/spark_5.png', import.meta.url).href, preload: false },
	hhMultPlate0: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/hud/multiplier_plate_0.png', import.meta.url).href, preload: false },
	hhMultPlate1: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/hud/multiplier_plate_1.png', import.meta.url).href, preload: false },
	hhMultPlate2: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/hud/multiplier_plate_2.png', import.meta.url).href, preload: false },
	hhWildWordmark: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/hud/wild_wordmark.png', import.meta.url).href, preload: false },
	// 12-02 themed free-games cards (art/2026-12-02-fg-cards; FreeSpinAnimation `art`)
	hhFsPitBoard: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/hud/fs_pit_board.png', import.meta.url).href, preload: false },
	hhFsWinnerWreath: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/hud/fs_winner_wreath.png', import.meta.url).href, preload: false },
	hhWildPennant2: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/symbolFrames/wild_pennant_2.webp', import.meta.url).href, preload: false }, // 12-02 WILD act (game/wildPennant.ts)
	hhWildPennant3: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/symbolFrames/wild_pennant_3.webp', import.meta.url).href, preload: false }, // 12-02 WILD act (game/wildPennant.ts)
	hhWildPennant4: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/symbolFrames/wild_pennant_4.webp', import.meta.url).href, preload: false }, // 12-02 WILD act (game/wildPennant.ts)
	hhWildPennant5: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/symbolFrames/wild_pennant_5.webp', import.meta.url).href, preload: false }, // 12-02 WILD act (game/wildPennant.ts)
	hhWildPennant6: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/symbolFrames/wild_pennant_6.webp', import.meta.url).href, preload: false }, // 12-02 WILD act (game/wildPennant.ts)
	hhWildPennant7: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/symbolFrames/wild_pennant_7.webp', import.meta.url).href, preload: false }, // 12-02 WILD act (game/wildPennant.ts)
	// finish line + banner (SlashReel placeholder), the chequered-flag wipe, coins / streamers / confetti / stars
	hhFinishLine: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/finish/line.png', import.meta.url).href, preload: false },
	hhFinishBanner: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/finish/banner.png', import.meta.url).href, preload: false },
	// brief 1123D: the waving flag (8 drawings, one glove anchor; flagTimeline.ts plays 9 steps of it), the
	// starting-grid box painted on the road, tyre skid marks and speed streaks (both drawn horizontal: the
	// reels rotate them a quarter turn to lie along the road)
	hhFlagWave: { type: 'spriteSheet', src: new URL('../../assets/sprites/lootKnight/flag/flag_wave.json', import.meta.url).href, preload: false },
	hhGridSlot: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/finish/grid_slot.png', import.meta.url).href, preload: false },
	hhSkid0: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/skid_0.png', import.meta.url).href, preload: false },
	hhSkid1: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/skid_1.png', import.meta.url).href, preload: false },
	hhSkid2: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/skid_2.png', import.meta.url).href, preload: false },
	hhSkid3: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/skid_3.png', import.meta.url).href, preload: false },
	hhStreak0: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/streak_0.png', import.meta.url).href, preload: false },
	hhStreak1: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/streak_1.png', import.meta.url).href, preload: false },
	hhStreak2: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/streak_2.png', import.meta.url).href, preload: false },
	hhStreak3: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/streak_3.png', import.meta.url).href, preload: false },
	hhStreak4: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/streak_4.png', import.meta.url).href, preload: false },
	hhStreak5: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/streak_5.png', import.meta.url).href, preload: false },

	hhCoin0: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/coin_0.png', import.meta.url).href, preload: false },
	hhCoin1: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/coin_1.png', import.meta.url).href, preload: false },
	hhCoin2: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/coin_2.png', import.meta.url).href, preload: false },
	hhCoin3: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/coin_3.png', import.meta.url).href, preload: false },
	hhCoin4: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/coin_4.png', import.meta.url).href, preload: false },
	hhCoin5: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/coin_5.png', import.meta.url).href, preload: false },
	hhCoin6: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/coin_6.png', import.meta.url).href, preload: false },
	hhCoin7: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/coin_7.png', import.meta.url).href, preload: false },
	hhStreamer0: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/streamer_0.png', import.meta.url).href, preload: false },
	hhStreamer1: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/streamer_1.png', import.meta.url).href, preload: false },
	hhStreamer2: { type: 'sprite', src: new URL('../../assets/sprites/hairpinHeat/fx/streamer_2.png', import.meta.url).href, preload: false },
	hhConfetti0: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/confetti_0.png', import.meta.url).href, preload: false },
	hhConfetti1: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/confetti_1.png', import.meta.url).href, preload: false },
	hhConfetti2: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/confetti_2.png', import.meta.url).href, preload: false },
	hhStar0: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/star_0.png', import.meta.url).href, preload: false },
	hhStar1: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/star_1.png', import.meta.url).href, preload: false },
	hhStar2: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/star_2.png', import.meta.url).href, preload: false },
	hhStar3: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/fx/star_3.png', import.meta.url).href, preload: false },
	// the two drivers as stills (intro / outro / buy cards / big win) until the rigs arrive (brief 1123C §8-9)
	hhDriver: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/people/driver.png', import.meta.url).href, preload: false },
	hhRival: { type: 'sprite', src: new URL('../../assets/sprites/lootKnight/people/rival.png', import.meta.url).href, preload: false },

	sound: {
		type: 'audio',
		src: new URL('../../assets/audio/sounds.json', import.meta.url).href,
		preload: true,
	},
	lkKnightIdle: { type: 'spriteSheet', src: new URL('../../assets/sprites/lootKnight/people/driver_idle.json', import.meta.url).href, preload: true },
	lkBossIdle: { type: 'spriteSheet', src: new URL('../../assets/sprites/lootKnight/people/rival_idle.json', import.meta.url).href, preload: true },
	...assetsBounty,
} as const;
