import assetsPigs from './assetsPigs';

// Every picture is Brick Hogs's own: the scene, symbols, crew and words (assetsPigs.ts, design/build_interim_art.py)
// with the panels and buttons (design/build_interim_art.py). The bet bar is drawn in code (bar v5).
export default {
	sound: {
		type: 'audio',
		src: new URL('../../assets/audio/sounds.json', import.meta.url).href,
		preload: true,
	},
	...assetsPigs,
} as const;
