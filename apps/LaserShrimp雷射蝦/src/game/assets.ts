import { assets as assetBase } from '$app/paths';

const art = (file: string, preload = false) => ({
	type: 'sprite' as const,
	src: assetBase + '/assets/game-art/' + file,
	preload,
});

const assets = {
	// scenes
	bgBase: art('salvage-yard.webp', true),
	bgFree: art('deep-chamber.webp'),
	bezel: art('salvage-bezel.webp', true),
	wordmark: art('laser-shrimp-wordmark.webp', true),
	// the shrimp: body, the two pistols, and the air tank behind him
	captain: { type: 'sprite' as const, src: assetBase + '/assets/brine-captain.png', preload: true },
	pistol: art('pistol-assembly.webp', true),
	tank: art('backpack-canister.png', true),
	upperArm: art('arm-upper.webp', true),
	foreArm: art('arm-fore.webp', true),
	// panels and emblems
	panelFree: art('panel-free.webp'),
	panelScore: art('panel-score.webp'),
	panelScan: art('panel-scan.webp'),
	emblemBonus: art('emblem-bonus.webp'),
	emblemHaul: art('emblem-haul.webp'),
	emblemScore: art('emblem-score.webp'),
	// laser fx (single frames)
	fxMuzzle: art('fx-muzzle.webp'),
	fxBeamStrip: art('fx-effekseer-beam.webp'),
	fxImpact: art('fx-impact.webp'),
	fxRing: art('fx-ring.webp'),
	fxWild: art('fx-wild.webp'),
	// atlases: pressure burst 4×3 @208, wild overload 6×3 @208
	fxBurst: art('fx-pressure-burst.webp'),
	fxOverload: art('fx-wild-overload.webp'),
	// symbols and their motion trails
	symH1: art('symbol-crystal-v2.webp', true),
	trailH1: art('reel-trail-crystal-v2.webp'),
	symH2: art('symbol-coil-v2.webp', true),
	trailH2: art('reel-trail-coil-v2.webp'),
	symH3: art('symbol-shell-v2.webp', true),
	trailH3: art('reel-trail-shell-v2.webp'),
	symL1: art('symbol-capsule-v2.webp', true),
	trailL1: art('reel-trail-capsule-v2.webp'),
	symL2: art('symbol-coral-v2.webp', true),
	trailL2: art('reel-trail-coral-v2.webp'),
	symE: art('symbol-energy-v2.webp', true),
	trailE: art('reel-trail-energy-v2.webp'),
	symS: art('symbol-beacon-v2.webp', true),
	trailS: art('reel-trail-beacon-v2.webp'),
	symW: art('symbol-wild-v2.webp', true),
	trailW: art('reel-trail-wild-v2.webp'),
};

export default assets;
