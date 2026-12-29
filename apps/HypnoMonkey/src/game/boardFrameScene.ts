import { Container, Graphics, NineSliceSprite, Sprite, type Texture } from 'pixi.js';
import { BOARD_BACKING } from './symbolCards';

/**
 * The board's frame (12-09 overhaul, style frame A): one painted brass rail with red-and-cream rosette corners,
 * drawn round the board as a nine-slice so the rosettes keep their shape and the rails stretch (they were painted
 * uniform for that). `band` (from design/art-1209/install/build_cards.py, board_frame.json) is how far the frame reaches out from the board on each side
 * (rail plus the rosettes' overhang), in texture px; it is drawn FRAME_REACH board units wide.
 * Behind the cards: a flat plum backing, so the red-framed cards read against it.
 */
const FRAME_REACH = 33;
const frameGeometry = { band: [70, 74, 70, 74], slice: [97, 102, 97, 102] } as const;

export function createBoardFrameScene(textures: { frame: Texture; logo: Texture }, width: number, height: number, portrait = false) {
	const root = new Container();
	root.eventMode = 'none';
	root.label = 'Circus board frame';
	// the backing runs a little under the rails so no gap shows at their rounded inner corners
	const fill = new Graphics().roundRect(-6, -6, width + 12, height + 12, 6).fill(BOARD_BACKING);
	root.addChild(fill);
	const [bl, bt, br, bb] = frameGeometry.band;
	const [sl, st, sr, sb] = frameGeometry.slice;
	const k = FRAME_REACH / ((bl + bt + br + bb) / 4);
	const frame = new NineSliceSprite({ texture: textures.frame, leftWidth: sl, topHeight: st, rightWidth: sr, bottomHeight: sb });
	frame.width = width / k + bl + br;
	frame.height = height / k + bt + bb;
	frame.scale.set(k);
	frame.position.set(-bl * k, -bt * k);
	root.addChild(frame);
	const logo = new Sprite(textures.logo);
	logo.anchor.set(0.5);
	root.addChild(logo);
	const setPortrait = (isPortrait: boolean) => {
		logo.width = width * (isPortrait ? 0.38 : 0.46);
		logo.height = logo.width * 0.375;
		logo.position.set(isPortrait ? width * 0.34 : width / 2, -47);
	};
	setPortrait(portrait);
	return { root, setPortrait, destroy() { root.destroy({ children: true }); } };
}
