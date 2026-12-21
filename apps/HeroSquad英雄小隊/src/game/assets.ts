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
	// ── symbols (sprites/common/symbols, 384 px; export 1123) ───────────
	// H1-H5 premiums, L1-L4 = A K Q J (four colours), VS / KILL feature icons, S (SCATTER lettered on
	// its ribbon in the art: never typeset again), W = the WILD lettering alone (its road is card_W).
	// Keys keep the inherited bb* prefix (design/INHERITED.md); the files are this game's.
	bbH1: { type: 'sprite', src: new URL('../../assets/sprites/heroSquad/symbols/H1.png', import.meta.url).href, preload: false },
	bbH2: { type: 'sprite', src: new URL('../../assets/sprites/heroSquad/symbols/H2.png', import.meta.url).href, preload: false },
	bbH3: { type: 'sprite', src: new URL('../../assets/sprites/heroSquad/symbols/H3.png', import.meta.url).href, preload: false },
	bbH4: { type: 'sprite', src: new URL('../../assets/sprites/heroSquad/symbols/H4.png', import.meta.url).href, preload: false },
	bbH5: { type: 'sprite', src: new URL('../../assets/sprites/heroSquad/symbols/H5.png', import.meta.url).href, preload: false },
	bbL1: { type: 'sprite', src: new URL('../../assets/sprites/heroSquad/symbols/L1.png', import.meta.url).href, preload: false },
	bbL2: { type: 'sprite', src: new URL('../../assets/sprites/heroSquad/symbols/L2.png', import.meta.url).href, preload: false },
	bbL3: { type: 'sprite', src: new URL('../../assets/sprites/heroSquad/symbols/L3.png', import.meta.url).href, preload: false },
	bbL4: { type: 'sprite', src: new URL('../../assets/sprites/heroSquad/symbols/L4.png', import.meta.url).href, preload: false },
	bbW: { type: 'sprite', src: new URL('../../assets/sprites/common/symbols/W.png', import.meta.url).href, preload: false },
	bbVS: { type: 'sprite', src: new URL('../../assets/sprites/common/symbols/VS.png', import.meta.url).href, preload: false },
	bbKILL: { type: 'sprite', src: new URL('../../assets/sprites/common/symbols/KILL.png', import.meta.url).href, preload: false },
	bbS: { type: 'sprite', src: new URL('../../assets/sprites/heroSquad/symbols/S.png', import.meta.url).href, preload: false },
	// ── Hairpin Heat car (brief 1123B, carTimeline.ts CAR_KEYS): hand-drawn frames exported by
	// art/2026-11-23-car-frames-r2/review/export_car_atlas.py. car_rest = drawing 00 alone (the reel icon,
	// pay table, rules); the launch (8 drawings) and drive loop (4) sheets carry a ground-line anchor per frame.
	hhCarRest: { type: 'sprite', src: new URL('../../assets/sprites/heroSquad/symbols/HERO.png', import.meta.url).href, preload: false },
	// the side drivers' hand-drawn big-win reactions (game/castBigTimeline.ts, 11-27 review fix): played instead of
	// the rigs' win_big on the side band and on the FG / big-win cards
	// 12-02 the duel loser's hand-drawn reaction (art/2026-12-02-duel-lose; rest + 4 drawings, the win_big atlases' px scale)
	// the rival's blue car (DuelReel placeholder, brief 1123C §6): same export, same anchors
	// WILD road tile at 2x (448x294, one cell, tiles top to bottom)
	hhRoadTile: { type: 'sprite', src: new URL('../../assets/sprites/heroSquad/tiles/knight.png', import.meta.url).href, preload: false },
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
	hsKnightIdle: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/people/knight_idle.json', import.meta.url).href, preload: false },
	hsKnightStill: { type: 'sprite', src: new URL('../../assets/sprites/heroSquad/people/knight.png', import.meta.url).href, preload: false },
	hsKnightPickIdle: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/people/knight_pick_idle.json', import.meta.url).href, preload: false },
	hsKnightPickReady: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/people/knight_pick_ready.json', import.meta.url).href, preload: false },
	hsKnightSkill: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/castbig/knight_skill.json', import.meta.url).href, preload: false },
	hsKnightBust: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/bust/knight_call.json', import.meta.url).href, preload: false },
	hsKnightTileLand: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/tiles/knight_land.json', import.meta.url).href, preload: false },
	hsKnightTile: { type: 'sprite', src: new URL('../../assets/sprites/heroSquad/tiles/knight.png', import.meta.url).href, preload: false },
	hsMageIdle: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/people/mage_idle.json', import.meta.url).href, preload: false },
	hsMageStill: { type: 'sprite', src: new URL('../../assets/sprites/heroSquad/people/mage.png', import.meta.url).href, preload: false },
	hsMagePickIdle: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/people/mage_pick_idle.json', import.meta.url).href, preload: false },
	hsMagePickReady: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/people/mage_pick_ready.json', import.meta.url).href, preload: false },
	hsMageSkill: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/castbig/mage_skill.json', import.meta.url).href, preload: false },
	hsMageBust: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/bust/mage_call.json', import.meta.url).href, preload: false },
	hsMageTileLand: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/tiles/mage_land.json', import.meta.url).href, preload: false },
	hsMageTile: { type: 'sprite', src: new URL('../../assets/sprites/heroSquad/tiles/mage.png', import.meta.url).href, preload: false },
	hsArcherIdle: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/people/archer_idle.json', import.meta.url).href, preload: false },
	hsArcherStill: { type: 'sprite', src: new URL('../../assets/sprites/heroSquad/people/archer.png', import.meta.url).href, preload: false },
	hsArcherPickIdle: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/people/archer_pick_idle.json', import.meta.url).href, preload: false },
	hsArcherPickReady: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/people/archer_pick_ready.json', import.meta.url).href, preload: false },
	hsArcherSkill: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/castbig/archer_skill.json', import.meta.url).href, preload: false },
	hsArcherBust: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/bust/archer_call.json', import.meta.url).href, preload: false },
	hsArcherTileLand: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/tiles/archer_land.json', import.meta.url).href, preload: false },
	hsArcherTile: { type: 'sprite', src: new URL('../../assets/sprites/heroSquad/tiles/archer.png', import.meta.url).href, preload: false },
	hsL1fSheet: { type: 'sprites', src: new URL('../../assets/sprites/heroSquad/symbolFrames/sheets/hsL1f.json', import.meta.url).href, preload: false }, // 12-12 pack_symbol_frames.py: 13 drawings, frames named hsL1f2..hsL1f14
	hsHEROfSheet: { type: 'sprites', src: new URL('../../assets/sprites/heroSquad/symbolFrames/sheets/hsHEROf.json', import.meta.url).href, preload: false }, // 12-12 pack_symbol_frames.py: 11 drawings, frames named hsHEROf1..hsHEROf11
	hsIdleH1fSheet: { type: 'sprites', src: new URL('../../assets/sprites/heroSquad/symbolFrames/sheets/hsIdleH1f.json', import.meta.url).href, preload: false }, // 12-12 pack_symbol_frames.py: 12 drawings, frames named hsIdleH1f1..hsIdleH1f12
	hsIdleL1fSheet: { type: 'sprites', src: new URL('../../assets/sprites/heroSquad/symbolFrames/sheets/hsIdleL1f.json', import.meta.url).href, preload: false }, // 12-12 pack_symbol_frames.py: 12 drawings, frames named hsIdleL1f1..hsIdleL1f12
	hsIdleHEROfSheet: { type: 'sprites', src: new URL('../../assets/sprites/heroSquad/symbolFrames/sheets/hsIdleHEROf.json', import.meta.url).href, preload: false }, // 12-12 pack_symbol_frames.py: 12 drawings, frames named hsIdleHEROf1..hsIdleHEROf12
	hsIdleH2fSheet: { type: 'sprites', src: new URL('../../assets/sprites/heroSquad/symbolFrames/sheets/hsIdleH2f.json', import.meta.url).href, preload: false }, // 12-12 pack_symbol_frames.py: 12 drawings, frames named hsIdleH2f1..hsIdleH2f12
	hsIdleH3fSheet: { type: 'sprites', src: new URL('../../assets/sprites/heroSquad/symbolFrames/sheets/hsIdleH3f.json', import.meta.url).href, preload: false }, // 12-12 pack_symbol_frames.py: 12 drawings, frames named hsIdleH3f1..hsIdleH3f12
	hsIdleH4fSheet: { type: 'sprites', src: new URL('../../assets/sprites/heroSquad/symbolFrames/sheets/hsIdleH4f.json', import.meta.url).href, preload: false }, // 12-12 pack_symbol_frames.py: 12 drawings, frames named hsIdleH4f1..hsIdleH4f12
	hsIdleH5fSheet: { type: 'sprites', src: new URL('../../assets/sprites/heroSquad/symbolFrames/sheets/hsIdleH5f.json', import.meta.url).href, preload: false }, // 12-12 pack_symbol_frames.py: 12 drawings, frames named hsIdleH5f1..hsIdleH5f12
	hsIdleSfSheet: { type: 'sprites', src: new URL('../../assets/sprites/heroSquad/symbolFrames/sheets/hsIdleSf.json', import.meta.url).href, preload: false }, // 12-12 pack_symbol_frames.py: 12 drawings, frames named hsIdleSf1..hsIdleSf12
	hsIdleL2fSheet: { type: 'sprites', src: new URL('../../assets/sprites/heroSquad/symbolFrames/sheets/hsIdleL2f.json', import.meta.url).href, preload: false }, // 12-12 pack_symbol_frames.py: 12 drawings, frames named hsIdleL2f1..hsIdleL2f12
	hsIdleL3fSheet: { type: 'sprites', src: new URL('../../assets/sprites/heroSquad/symbolFrames/sheets/hsIdleL3f.json', import.meta.url).href, preload: false }, // 12-12 pack_symbol_frames.py: 12 drawings, frames named hsIdleL3f1..hsIdleL3f12
	hsIdleL4fSheet: { type: 'sprites', src: new URL('../../assets/sprites/heroSquad/symbolFrames/sheets/hsIdleL4f.json', import.meta.url).href, preload: false }, // 12-12 pack_symbol_frames.py: 12 drawings, frames named hsIdleL4f1..hsIdleL4f12
	hsIdleHEROMfSheet: { type: 'sprites', src: new URL('../../assets/sprites/heroSquad/symbolFrames/sheets/hsIdleHEROMf.json', import.meta.url).href, preload: false }, // 12-12 pack_symbol_frames.py: 12 drawings, frames named hsIdleHEROMf1..hsIdleHEROMf12
	hsIdleHEROAfSheet: { type: 'sprites', src: new URL('../../assets/sprites/heroSquad/symbolFrames/sheets/hsIdleHEROAf.json', import.meta.url).href, preload: false }, // 12-12 pack_symbol_frames.py: 12 drawings, frames named hsIdleHEROAf1..hsIdleHEROAf12
	// Hero Squad 12-11 second delivery (design/cels/build_hero_cels.py): §3-1 reactions, board heroes, bust idle,
	// the badge wins, the free-game crest (landing, win) and its flips to the three owners
	// 12-13 third round (design/cels/build_hero_round3.py): kneel-down disappointment + stand-up (Loot Knight's set), idle flourish
	hsfx_bg_campfire: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/fx/bg_campfire.json', import.meta.url).href, preload: true }, // 12-11 pixelfx (MIT), design/build_hero_fx.py
	hsfx_bg_fireflies: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/fx/bg_fireflies.json', import.meta.url).href, preload: true }, // 12-11 pixelfx (MIT), design/build_hero_fx.py
	hsfx_bg_leaves: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/fx/bg_leaves.json', import.meta.url).href, preload: true }, // 12-11 pixelfx (MIT), design/build_hero_fx.py
	hsfx_charge_archer: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/fx/charge_archer.json', import.meta.url).href, preload: true }, // 12-11 pixelfx (MIT), design/build_hero_fx.py
	hsfx_charge_knight: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/fx/charge_knight.json', import.meta.url).href, preload: true }, // 12-11 pixelfx (MIT), design/build_hero_fx.py
	hsfx_charge_mage: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/fx/charge_mage.json', import.meta.url).href, preload: true }, // 12-11 pixelfx (MIT), design/build_hero_fx.py
	hsfx_dust: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/fx/dust.json', import.meta.url).href, preload: true }, // 12-11 pixelfx (MIT), design/build_hero_fx.py
	hsfx_firework_gold: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/fx/firework_gold.json', import.meta.url).href, preload: true }, // 12-11 pixelfx (MIT), design/build_hero_fx.py
	hsfx_firework_leaf: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/fx/firework_leaf.json', import.meta.url).href, preload: true }, // 12-11 pixelfx (MIT), design/build_hero_fx.py
	hsfx_firework_violet: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/fx/firework_violet.json', import.meta.url).href, preload: true }, // 12-11 pixelfx (MIT), design/build_hero_fx.py
	hsfx_hit_archer: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/fx/hit_archer.json', import.meta.url).href, preload: true }, // 12-11 pixelfx (MIT), design/build_hero_fx.py
	hsfx_hit_knight: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/fx/hit_knight.json', import.meta.url).href, preload: true }, // 12-11 pixelfx (MIT), design/build_hero_fx.py
	hsfx_hit_mage: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/fx/hit_mage.json', import.meta.url).href, preload: true }, // 12-11 pixelfx (MIT), design/build_hero_fx.py
	hsfx_levelup: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/fx/levelup.json', import.meta.url).href, preload: true }, // 12-11 pixelfx (MIT), design/build_hero_fx.py
	hsfx_pave_archer: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/fx/pave_archer.json', import.meta.url).href, preload: true }, // 12-11 pixelfx (MIT), design/build_hero_fx.py
	hsfx_pave_knight: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/fx/pave_knight.json', import.meta.url).href, preload: true }, // 12-11 pixelfx (MIT), design/build_hero_fx.py
	hsfx_pave_mage: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/fx/pave_mage.json', import.meta.url).href, preload: true }, // 12-11 pixelfx (MIT), design/build_hero_fx.py
	hsfx_portal: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/fx/portal.json', import.meta.url).href, preload: true }, // 12-11 pixelfx (MIT), design/build_hero_fx.py
	hsfx_proj_archer: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/fx/proj_archer.json', import.meta.url).href, preload: true }, // 12-11 pixelfx (MIT), design/build_hero_fx.py
	hsfx_proj_knight: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/fx/proj_knight.json', import.meta.url).href, preload: true }, // 12-11 pixelfx (MIT), design/build_hero_fx.py
	hsfx_proj_mage: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/fx/proj_mage.json', import.meta.url).href, preload: true }, // 12-11 pixelfx (MIT), design/build_hero_fx.py
	hsKnightBoardExit: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/board/knight_exit.json', import.meta.url).href, preload: false }, // 12-11 dissolve off the board, design/build_hero_exit.py
	hsMageBoardExit: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/board/mage_exit.json', import.meta.url).href, preload: false }, // 12-11 dissolve off the board, design/build_hero_exit.py
	hsArcherBoardExit: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/board/archer_exit.json', import.meta.url).href, preload: false }, // 12-11 dissolve off the board, design/build_hero_exit.py
	hsWordDashStrike: { type: 'sprite', src: new URL('../../assets/sprites/heroSquad/hud/words/dash_strike.png', import.meta.url).href, preload: false }, // 12-11 batch 4 (design/cels/build_hero_ui.py)
	hsWordFireball: { type: 'sprite', src: new URL('../../assets/sprites/heroSquad/hud/words/fireball.png', import.meta.url).href, preload: false }, // 12-11 batch 4 (design/cels/build_hero_ui.py)
	hsWordArrowRain: { type: 'sprite', src: new URL('../../assets/sprites/heroSquad/hud/words/arrow_rain.png', import.meta.url).href, preload: false }, // 12-11 batch 4 (design/cels/build_hero_ui.py)
	hsWordHeroSquad: { type: 'sprite', src: new URL('../../assets/sprites/heroSquad/hud/words/hero_squad.png', import.meta.url).href, preload: false }, // 12-11 batch 4 (design/cels/build_hero_ui.py)
	hsWordDeepDungeon: { type: 'sprite', src: new URL('../../assets/sprites/heroSquad/hud/words/deep_dungeon.png', import.meta.url).href, preload: false }, // 12-11 batch 4 (design/cels/build_hero_ui.py)
	hsWordBossLair: { type: 'sprite', src: new URL('../../assets/sprites/heroSquad/hud/words/boss_lair.png', import.meta.url).href, preload: false }, // 12-11 batch 4 (design/cels/build_hero_ui.py)
	hsWordFreeSpins: { type: 'sprite', src: new URL('../../assets/sprites/heroSquad/hud/words/free_spins.png', import.meta.url).href, preload: false }, // 12-11 batch 4 (design/cels/build_hero_ui.py)
	hsWordHeroStrike: { type: 'sprite', src: new URL('../../assets/sprites/heroSquad/hud/words/hero_strike.png', import.meta.url).href, preload: false }, // 12-11 batch 4 (design/cels/build_hero_ui.py)
	hsWordWild: { type: 'sprite', src: new URL('../../assets/sprites/heroSquad/hud/words/wild.png', import.meta.url).href, preload: false }, // 12-11 batch 4 (design/cels/build_hero_ui.py)
	hsWinPlate: { type: 'sprite', src: new URL('../../assets/sprites/heroSquad/hud/win_plate.png', import.meta.url).href, preload: false }, // 12-12 big-win amount plate (batch 4)
	hsQuestScroll: { type: 'sprite', src: new URL('../../assets/sprites/heroSquad/hud/quest_scroll.png', import.meta.url).href, preload: false }, // 12-11 batch 4 (design/cels/build_hero_ui.py)
	hsTotalCard: { type: 'sprite', src: new URL('../../assets/sprites/heroSquad/hud/total_card.png', import.meta.url).href, preload: false }, // 12-11 batch 4 (design/cels/build_hero_ui.py)
	hsObj_flag_a: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/scene/obj/flag_a.json', import.meta.url).href, preload: true }, // 12-11 batch 3 backdrop objects (design/cels/build_hero_scene.py)
	hsObj_flag_b: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/scene/obj/flag_b.json', import.meta.url).href, preload: true }, // 12-11 batch 3 backdrop objects (design/cels/build_hero_scene.py)
	hsObj_lantern: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/scene/obj/lantern.json', import.meta.url).href, preload: true }, // 12-11 batch 3 backdrop objects (design/cels/build_hero_scene.py)
	hsObj_drip: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/scene/obj/drip.json', import.meta.url).href, preload: true }, // 12-11 batch 3 backdrop objects (design/cels/build_hero_scene.py)
	hsObj_lamp: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/scene/obj/lamp.json', import.meta.url).href, preload: true }, // 12-11 batch 3 backdrop objects (design/cels/build_hero_scene.py)
	hsObj_coin_slide: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/scene/obj/coin_slide.json', import.meta.url).href, preload: true }, // 12-11 batch 3 backdrop objects (design/cels/build_hero_scene.py)
	hsObj_lava_bubble: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/scene/obj/lava_bubble.json', import.meta.url).href, preload: true }, // 12-11 batch 3 backdrop objects (design/cels/build_hero_scene.py)
	hsMultPlate0: { type: 'sprite', src: new URL('../../assets/sprites/heroSquad/board/mult_plate_0.png', import.meta.url).href, preload: true }, // 12-11 batch 3 plate-a (design/cels/build_hero_scene.py)
	hsMultPlate1: { type: 'sprite', src: new URL('../../assets/sprites/heroSquad/board/mult_plate_1.png', import.meta.url).href, preload: true },
	hsMultPlate2: { type: 'sprite', src: new URL('../../assets/sprites/heroSquad/board/mult_plate_2.png', import.meta.url).href, preload: true },
	hsLevelStar: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/board/level_star.json', import.meta.url).href, preload: true }, // star-a, 8 drawings
	hsBanner: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/board/banner.json', import.meta.url).href, preload: true }, // banner-a, 8 drawings: roll, unroll x3, open, tassels out / back, rest
	hsKnightBoardIdle: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/board/knight_idle.json', import.meta.url).href, preload: false },
	hsKnightBoardWalk: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/board/knight_walk.json', import.meta.url).href, preload: false },
	hsKnightBoardLevelup: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/board/knight_levelup.json', import.meta.url).href, preload: false },
	hsKnightBustIdle: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/bust/knight_idle.json', import.meta.url).href, preload: false },
	// 12-13 third round (design/cels/build_hero_round3.py): kneel-down disappointment + stand-up (Loot Knight's set), idle flourish
	hsMageBoardIdle: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/board/mage_idle.json', import.meta.url).href, preload: false },
	hsMageBoardWalk: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/board/mage_walk.json', import.meta.url).href, preload: false },
	hsMageBoardLevelup: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/board/mage_levelup.json', import.meta.url).href, preload: false },
	hsMageBustIdle: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/bust/mage_idle.json', import.meta.url).href, preload: false },
	// 12-13 third round (design/cels/build_hero_round3.py): kneel-down disappointment + stand-up (Loot Knight's set), idle flourish
	hsArcherBoardIdle: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/board/archer_idle.json', import.meta.url).href, preload: false },
	hsArcherBoardWalk: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/board/archer_walk.json', import.meta.url).href, preload: false },
	hsArcherBoardLevelup: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/board/archer_levelup.json', import.meta.url).href, preload: false },
	hsArcherBustIdle: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/bust/archer_idle.json', import.meta.url).href, preload: false },
	hsHEROwinfSheet: { type: 'sprites', src: new URL('../../assets/sprites/heroSquad/symbolFrames/sheets/hsHEROwinf.json', import.meta.url).href, preload: false }, // 12-12 pack_symbol_frames.py: 13 drawings, frames named hsHEROwinf2..hsHEROwinf14
	hsHEROMwinfSheet: { type: 'sprites', src: new URL('../../assets/sprites/heroSquad/symbolFrames/sheets/hsHEROMwinf.json', import.meta.url).href, preload: false }, // 12-12 pack_symbol_frames.py: 13 drawings, frames named hsHEROMwinf2..hsHEROMwinf14
	hsHEROAwinfSheet: { type: 'sprites', src: new URL('../../assets/sprites/heroSquad/symbolFrames/sheets/hsHEROAwinf.json', import.meta.url).href, preload: false }, // 12-12 pack_symbol_frames.py: 13 drawings, frames named hsHEROAwinf2..hsHEROAwinf14
	hsHEROTwinfSheet: { type: 'sprites', src: new URL('../../assets/sprites/heroSquad/symbolFrames/sheets/hsHEROTwinf.json', import.meta.url).href, preload: false }, // 12-12 pack_symbol_frames.py: 13 drawings, frames named hsHEROTwinf2..hsHEROTwinf14
	hsHeroBadgeT: { type: 'sprite', src: new URL('../../assets/sprites/heroSquad/symbols/HERO_T.png', import.meta.url).href, preload: false },
	hsHEROTfSheet: { type: 'sprites', src: new URL('../../assets/sprites/heroSquad/symbolFrames/sheets/hsHEROTf.json', import.meta.url).href, preload: false }, // 12-12 pack_symbol_frames.py: 11 drawings, frames named hsHEROTf1..hsHEROTf11
	hsHEROT2KfSheet: { type: 'sprites', src: new URL('../../assets/sprites/heroSquad/symbolFrames/sheets/hsHEROT2Kf.json', import.meta.url).href, preload: false }, // 12-12 pack_symbol_frames.py: 11 drawings, frames named hsHEROT2Kf1..hsHEROT2Kf11
	hsHEROT2MfSheet: { type: 'sprites', src: new URL('../../assets/sprites/heroSquad/symbolFrames/sheets/hsHEROT2Mf.json', import.meta.url).href, preload: false }, // 12-12 pack_symbol_frames.py: 11 drawings, frames named hsHEROT2Mf1..hsHEROT2Mf11
	hsHEROT2AfSheet: { type: 'sprites', src: new URL('../../assets/sprites/heroSquad/symbolFrames/sheets/hsHEROT2Af.json', import.meta.url).href, preload: false }, // 12-12 pack_symbol_frames.py: 11 drawings, frames named hsHEROT2Af1..hsHEROT2Af11
	hsH2fSheet: { type: 'sprites', src: new URL('../../assets/sprites/heroSquad/symbolFrames/sheets/hsH2f.json', import.meta.url).href, preload: false }, // 12-12 pack_symbol_frames.py: 13 drawings, frames named hsH2f2..hsH2f14
	hsH3fSheet: { type: 'sprites', src: new URL('../../assets/sprites/heroSquad/symbolFrames/sheets/hsH3f.json', import.meta.url).href, preload: false }, // 12-12 pack_symbol_frames.py: 13 drawings, frames named hsH3f2..hsH3f14
	hsH4fSheet: { type: 'sprites', src: new URL('../../assets/sprites/heroSquad/symbolFrames/sheets/hsH4f.json', import.meta.url).href, preload: false }, // 12-12 pack_symbol_frames.py: 13 drawings, frames named hsH4f2..hsH4f14
	hsH5fSheet: { type: 'sprites', src: new URL('../../assets/sprites/heroSquad/symbolFrames/sheets/hsH5f.json', import.meta.url).href, preload: false }, // 12-12 pack_symbol_frames.py: 13 drawings, frames named hsH5f2..hsH5f14
	hsSfSheet: { type: 'sprites', src: new URL('../../assets/sprites/heroSquad/symbolFrames/sheets/hsSf.json', import.meta.url).href, preload: false }, // 12-12 pack_symbol_frames.py: 13 drawings, frames named hsSf2..hsSf14
	hsL2fSheet: { type: 'sprites', src: new URL('../../assets/sprites/heroSquad/symbolFrames/sheets/hsL2f.json', import.meta.url).href, preload: false }, // 12-12 pack_symbol_frames.py: 13 drawings, frames named hsL2f2..hsL2f14
	hsL3fSheet: { type: 'sprites', src: new URL('../../assets/sprites/heroSquad/symbolFrames/sheets/hsL3f.json', import.meta.url).href, preload: false }, // 12-12 pack_symbol_frames.py: 13 drawings, frames named hsL3f2..hsL3f14
	hsL4fSheet: { type: 'sprites', src: new URL('../../assets/sprites/heroSquad/symbolFrames/sheets/hsL4f.json', import.meta.url).href, preload: false }, // 12-12 pack_symbol_frames.py: 13 drawings, frames named hsL4f2..hsL4f14
	hsHeroBadgeM: { type: 'sprite', src: new URL('../../assets/sprites/heroSquad/symbols/HERO_M.png', import.meta.url).href, preload: false },
	hsHeroBadgeA: { type: 'sprite', src: new URL('../../assets/sprites/heroSquad/symbols/HERO_A.png', import.meta.url).href, preload: false },
	hsHEROMfSheet: { type: 'sprites', src: new URL('../../assets/sprites/heroSquad/symbolFrames/sheets/hsHEROMf.json', import.meta.url).href, preload: false }, // 12-12 pack_symbol_frames.py: 11 drawings, frames named hsHEROMf1..hsHEROMf11
	hsHEROAfSheet: { type: 'sprites', src: new URL('../../assets/sprites/heroSquad/symbolFrames/sheets/hsHEROAf.json', import.meta.url).href, preload: false }, // 12-12 pack_symbol_frames.py: 11 drawings, frames named hsHEROAf1..hsHEROAf11
	...assetsBounty,
} as const;

/**
 * The side hero's body sheets (castbig, 7 per hero, ~23 MB decoded each hero). 2026-12-19 (Engine: iPhone 12
 * crashed during Free Spins): only the PICKED hero's set is in memory — game/heroBodySheets.svelte.ts loads it into
 * loadedAssets and unloads the other two. They are not in the default registry, so AssetsLoader never loads them.
 * The Skill sheets stay in the registry: the pick cards play all three.
 */
export const HERO_BODY_SHEETS = {
	knight: {
		hsKnightWatch: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/castbig/knight_watch.json', import.meta.url).href },
		hsKnightWinSmall: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/castbig/knight_win_small.json', import.meta.url).href },
		hsKnightWinBig: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/castbig/knight_win_big.json', import.meta.url).href },
		hsKnightWinBigLow: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/castbig/knight_win_big_low.json', import.meta.url).href },
		hsKnightSighKneel: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/castbig/knight_sigh_kneel.json', import.meta.url).href },
		hsKnightStandup: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/castbig/knight_standup.json', import.meta.url).href },
		hsKnightFlourish: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/castbig/knight_flourish.json', import.meta.url).href },
	},
	mage: {
		hsMageWatch: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/castbig/mage_watch.json', import.meta.url).href },
		hsMageWinSmall: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/castbig/mage_win_small.json', import.meta.url).href },
		hsMageWinBig: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/castbig/mage_win_big.json', import.meta.url).href },
		hsMageWinBigLow: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/castbig/mage_win_big_low.json', import.meta.url).href },
		hsMageSighKneel: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/castbig/mage_sigh_kneel.json', import.meta.url).href },
		hsMageStandup: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/castbig/mage_standup.json', import.meta.url).href },
		hsMageFlourish: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/castbig/mage_flourish.json', import.meta.url).href },
	},
	archer: {
		hsArcherWatch: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/castbig/archer_watch.json', import.meta.url).href },
		hsArcherWinSmall: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/castbig/archer_win_small.json', import.meta.url).href },
		hsArcherWinBig: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/castbig/archer_win_big.json', import.meta.url).href },
		hsArcherWinBigLow: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/castbig/archer_win_big_low.json', import.meta.url).href },
		hsArcherSighKneel: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/castbig/archer_sigh_kneel.json', import.meta.url).href },
		hsArcherStandup: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/castbig/archer_standup.json', import.meta.url).href },
		hsArcherFlourish: { type: 'spriteSheet', src: new URL('../../assets/sprites/heroSquad/castbig/archer_flourish.json', import.meta.url).href },
	},
} as const;
