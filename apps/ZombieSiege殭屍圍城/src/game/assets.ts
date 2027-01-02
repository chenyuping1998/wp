import assetsZombie from './assetsZombie';

// Every picture is Zombie Siege's own: the scene, symbols, crew and words (assetsZombie.ts, design/cels/build_zombie_game.py)
// and the panels and buttons below (design/cels/build_zombie_ui.py). The bet bar is drawn in code (bar v5).
export default {
	sound: {
		type: 'audio',
		src: new URL('../../assets/audio/sounds.json', import.meta.url).href,
		preload: true,
	},
	zsFramePanel: { type: 'sprite', src: new URL('../../assets/sprites/zombieSiege/ui/kit/frame_panel.png', import.meta.url).href, preload: false },
	zsFrameCard: { type: 'sprite', src: new URL('../../assets/sprites/zombieSiege/ui/kit/frame_card.png', import.meta.url).href, preload: false },
	zsFrameCardTop: { type: 'sprite', src: new URL('../../assets/sprites/zombieSiege/ui/kit/frame_card_top.png', import.meta.url).href, preload: false },
	zsFrameCardLit: { type: 'sprite', src: new URL('../../assets/sprites/zombieSiege/ui/kit/frame_card_lit.png', import.meta.url).href, preload: false },
	zsBtnMain: { type: 'sprite', src: new URL('../../assets/sprites/zombieSiege/ui/kit/btn_main.png', import.meta.url).href, preload: false },
	zsBtnMainLit: { type: 'sprite', src: new URL('../../assets/sprites/zombieSiege/ui/kit/btn_main_lit.png', import.meta.url).href, preload: false },
	zsBtnSteel: { type: 'sprite', src: new URL('../../assets/sprites/zombieSiege/ui/kit/btn_steel.png', import.meta.url).href, preload: false },
	zsBtnSteelLit: { type: 'sprite', src: new URL('../../assets/sprites/zombieSiege/ui/kit/btn_steel_lit.png', import.meta.url).href, preload: false },
	zsMessage: { type: 'sprite', src: new URL('../../assets/sprites/zombieSiege/ui/kit/message.png', import.meta.url).href, preload: false },
	...assetsZombie,
} as const;
