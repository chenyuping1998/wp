import assetsMecha from './assetsMecha';

// Every picture is Mecha Squad's own: the scene, symbols, crew and words (assetsMecha.ts, design/cels/build_mecha_game.py)
// with the panels and buttons (design/cels/build_mecha_ui.py). The bet bar is drawn in code (bar v5).
export default {
	sound: {
		type: 'audio',
		src: new URL('../../assets/audio/sounds.json', import.meta.url).href,
		preload: true,
	},
	...assetsMecha,
} as const;
