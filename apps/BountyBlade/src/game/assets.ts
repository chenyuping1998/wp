import assetsBounty from './assetsBounty';
import assetsScene from './assetsScene';

// The asset registry. `bb*` keys are Bounty Blade's own art (assetsBounty.ts:
// HUD, feature reels, people, fx; assetsScene.ts: scene object layers); the fx*
// keys are generic soft particle textures; the coin sheet is code-drawn.
export default {
	// soft-falloff FX textures — every particle in the game is one of these,
	// tinted and drawn additively
	fxGlow: {
		type: 'sprite',
		src: new URL('../../assets/sprites/bountyBlade/fx/soft/fx_glow.png', import.meta.url).href,
		preload: true,
	},
	fxStar: {
		type: 'sprite',
		src: new URL('../../assets/sprites/bountyBlade/fx/soft/fx_star.png', import.meta.url).href,
		preload: true,
	},
	fxStreak: {
		type: 'sprite',
		src: new URL('../../assets/sprites/bountyBlade/fx/soft/fx_streak.png', import.meta.url).href,
		preload: true,
	},
	fxVignette: {
		type: 'sprite',
		src: new URL('../../assets/sprites/bountyBlade/fx/soft/fx_vignette.png', import.meta.url).href,
		preload: true,
	},
	// ── symbols (sprites/bountyBlade/symbols, 384 px) ─────────────────────────
	// H1, H4, W, FIRE, VS, S picked art; L1-L4 code-drawn tags (final);
	// H2, H3, H5, KILL grey INTERIM plates (design/INTERIM.md).
	bbH1: { type: 'sprite', src: new URL('../../assets/sprites/bountyBlade/symbols/H1.png', import.meta.url).href, preload: true },
	bbH2: { type: 'sprite', src: new URL('../../assets/sprites/bountyBlade/symbols/H2.png', import.meta.url).href, preload: true },
	bbH3: { type: 'sprite', src: new URL('../../assets/sprites/bountyBlade/symbols/H3.png', import.meta.url).href, preload: true },
	bbH4: { type: 'sprite', src: new URL('../../assets/sprites/bountyBlade/symbols/H4.png', import.meta.url).href, preload: true },
	bbH5: { type: 'sprite', src: new URL('../../assets/sprites/bountyBlade/symbols/H5.png', import.meta.url).href, preload: true },
	bbL1: { type: 'sprite', src: new URL('../../assets/sprites/bountyBlade/symbols/L1.png', import.meta.url).href, preload: true },
	bbL2: { type: 'sprite', src: new URL('../../assets/sprites/bountyBlade/symbols/L2.png', import.meta.url).href, preload: true },
	bbL3: { type: 'sprite', src: new URL('../../assets/sprites/bountyBlade/symbols/L3.png', import.meta.url).href, preload: true },
	bbL4: { type: 'sprite', src: new URL('../../assets/sprites/bountyBlade/symbols/L4.png', import.meta.url).href, preload: true },
	bbW: { type: 'sprite', src: new URL('../../assets/sprites/bountyBlade/symbols/W.png', import.meta.url).href, preload: true },
	bbFIRE: { type: 'sprite', src: new URL('../../assets/sprites/bountyBlade/symbols/FIRE.png', import.meta.url).href, preload: true },
	bbVS: { type: 'sprite', src: new URL('../../assets/sprites/bountyBlade/symbols/VS.png', import.meta.url).href, preload: true },
	bbKILL: { type: 'sprite', src: new URL('../../assets/sprites/bountyBlade/symbols/KILL.png', import.meta.url).href, preload: true },
	bbS: { type: 'sprite', src: new URL('../../assets/sprites/bountyBlade/symbols/S.png', import.meta.url).href, preload: true },

	// ── DUEL reel (sprites/bountyBlade/duel, art at 2x; DuelReel.svelte) ─────────
	// four 15-drawing actions as pixi spritesheets (every frame anchored on the
	// planted foot) and four stills
	bbDuelRoninStrike: { type: 'spriteSheet', src: new URL('../../assets/sprites/bountyBlade/duel/ronin_strike.json', import.meta.url).href, preload: true },
	bbDuelRivalStrike: { type: 'spriteSheet', src: new URL('../../assets/sprites/bountyBlade/duel/rival_strike.json', import.meta.url).href, preload: true },
	bbDuelRoninFalls: { type: 'spriteSheet', src: new URL('../../assets/sprites/bountyBlade/duel/ronin_falls.json', import.meta.url).href, preload: true },
	bbDuelRivalFalls: { type: 'spriteSheet', src: new URL('../../assets/sprites/bountyBlade/duel/rival_falls.json', import.meta.url).href, preload: true },
	bbStandoffRonin: { type: 'sprite', src: new URL('../../assets/sprites/bountyBlade/duel/standoff_ronin.webp', import.meta.url).href, preload: true },
	bbStandoffRival: { type: 'sprite', src: new URL('../../assets/sprites/bountyBlade/duel/standoff_rival.webp', import.meta.url).href, preload: true },
	bbVictoryRonin: { type: 'sprite', src: new URL('../../assets/sprites/bountyBlade/duel/victory_ronin.webp', import.meta.url).href, preload: true },
	bbVictoryRival: { type: 'sprite', src: new URL('../../assets/sprites/bountyBlade/duel/victory_rival.webp', import.meta.url).href, preload: true },

	sound: {
		type: 'audio',
		src: new URL('../../assets/audio/sounds.json', import.meta.url).href,
		preload: true,
	},
	...assetsBounty,
	...assetsScene,
} as const;
