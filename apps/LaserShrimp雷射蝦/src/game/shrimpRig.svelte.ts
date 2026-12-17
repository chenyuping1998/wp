import { stateLayoutDerived } from './stateLayout';
import { stateGameDerived } from './stateGame.svelte';
import { BOARD_BEZEL } from './constants';
import type { Position } from './types';
import { cellCenter } from './utils';
import { clamp01, ease, lerp } from './motion';

type Point = { x: number; y: number };
export const CAPTAIN = { width: 1199, height: 1312, footY: 1290, centerX: 600 };
export const CHEST_PIVOT = { x: 635, y: 706 };
export const BREATH_MS = 5650;
export const PISTOL = { width: 322, height: 242, grip: { x: .06, y: .84 }, muzzle: { x: .96, y: .30 } };
const rad = (degrees: number) => degrees * Math.PI / 180;
const upperLength = 155;
const foreLength = 150;
export const HOLDS = [
	{ x: .60 * CAPTAIN.width, y: .47 * CAPTAIN.height, upper: rad(-31), fore: rad(-12), rest: rad(-24) },
	{ x: .32 * CAPTAIN.width, y: .45 * CAPTAIN.height, upper: rad(58), fore: rad(-74), rest: rad(2) },
] as const;
const AIM = [
	{ portrait: { upper: -.58, fore: 1.02 }, wide: { upper: -.90, fore: 1.52 } },
	{ portrait: { upper: .64, fore: -1.19 }, wide: { upper: .94, fore: -1.64 } },
];

export const rig = $state({
	lift: [0, 0], recoil: [0, 0], target: null as Point | null,
	crouch: 0, cheer: 0, nod: 0, breathe: 0, squint: 0, reveal: 0, brace: 0, air: 0, lean: 0, landing: -1,
	// Owned by Shrimp.svelte (never by the shot acting): leaning in to watch the board, and the dead-spin slump.
	peer: 0, slump: 0,
});

export const shrimpLayout = () => {
	const layout = stateLayoutDerived.mainLayout();
	const board = stateGameDerived.boardLayout();
	const portrait = layout.height > layout.width;
	if (portrait) {
		const boardTop = board.y - (board.height / 2 + BOARD_BEZEL.overhang.y) * board.scale;
		const scale = layout.height * .294 / CAPTAIN.height;
		return { x: layout.width * .235, footY: boardTop - 126 * scale, scale, portrait };
	}
	const boardEdge = board.x - (board.width / 2 + BOARD_BEZEL.overhang.x) * board.scale;
	const x = boardEdge * .418;
	// Leave room beyond the fin pivot for the fully aimed blaster.
	const scale = Math.min(
		layout.height * .56 / CAPTAIN.height,
		(boardEdge - x - layout.width * .007) / 710,
	);
	return { x, footY: layout.height * .78, scale, portrait };
};

export const breathLift = (phase: number) => {
	const p = (phase + 1) % 1;
	if (p < .29) return ease(p / .29);
	if (p < .41) return 1;
	return 1 - ease((p - .41) / .59);
};

// The full silhouette rocks around the planted fins. Aiming and beam emission
// both read this pose, so the extra movement never separates the muzzle from its ray.
export const shrimpStage = () => {
	const layout = shrimpLayout();
	const recoil = rig.recoil[0] + rig.recoil[1];
	const anticipation = rig.brace + .45 * rig.crouch;
	// Keep the crouch and jump travel while limiting the forward pitch
	// next to the board, especially as the gun swings up from rest.
	const pitch = layout.portrait ? 1 : .50;
	// The larger side-by-side pose keeps the tail on screen during recoil.
	const recoilTravel = layout.portrait ? 1 : .20;
	return {
		...layout,
		x: layout.x + layout.scale * (pitch * (16 * anticipation + 30 * rig.lean + 24 * rig.peer) - 23 * recoil * recoilTravel + 9 * rig.nod + 19 * rig.air - 6 * rig.slump),
		footY: layout.footY + layout.scale * (18 * anticipation - 20 * rig.cheer + 7 * recoil + 9 * rig.nod - 118 * rig.air + 8 * rig.peer + 12 * rig.slump),
		rotation: pitch * (.055 * anticipation + .074 * rig.lean + .062 * rig.peer) - .054 * recoil * recoilTravel + .043 * rig.nod - .041 * rig.cheer - .027 * rig.air - .028 * rig.slump,
	};
};

export const bodyOffset = () => ({
	x: -(rig.recoil[0] + rig.recoil[1]) * 12 + rig.crouch * 13 + rig.brace * 10 + 10 * breathLift(rig.breathe),
	y: -36 * breathLift(rig.breathe) + 31 * rig.crouch + 20 * rig.brace - 23 * rig.cheer + (rig.recoil[0] + rig.recoil[1]) * 9 + 14 * rig.peer + 26 * rig.slump,
});

export const chestTransform = () => {
	const breath = breathLift(rig.breathe);
	const body = bodyOffset();
	return { x: body.x * .76, y: body.y * .56, sx: 1 + .102 * breath, sy: 1 + .146 * breath - .045 * rig.crouch - .035 * rig.brace };
};

export const armTransform = (index: number, stage = shrimpStage()) => {
	const hold = HOLDS[index];
	const lift = rig.lift[index];
	const recoil = rig.recoil[index];
	const counter = rig.recoil[1 - index];
	const breath = breathLift(rig.breathe - (index === 0 ? .095 : .025));
	const chest = chestTransform();
	const shoulder = {
		x: CHEST_PIVOT.x + (hold.x - CHEST_PIVOT.x) * chest.sx + chest.x,
		y: CHEST_PIVOT.y + (hold.y - CHEST_PIVOT.y) * chest.sy + chest.y,
	};
	let target: Point | null = null;
	if (rig.target) {
		const x = (rig.target.x - stage.x) / stage.scale;
		const y = (rig.target.y - stage.footY) / stage.scale;
		const c = Math.cos(stage.rotation);
		const s = Math.sin(stage.rotation);
		target = { x: CAPTAIN.centerX + x * c + y * s, y: CAPTAIN.footY - x * s + y * c };
	}
	const bearing = target ? Math.atan2(target.y - shoulder.y, target.x - shoulder.x) : hold.rest;
	const aim = AIM[index][stage.portrait ? 'portrait' : 'wide'];
	const upper = lerp(hold.upper - (index ? .34 : .27) * breath + (index ? .24 : -.20) * rig.cheer
		+ .13 * rig.crouch + .16 * rig.brace + .14 * counter + (index ? .10 : -.08) * rig.slump + .07 * rig.peer, bearing + aim.upper, lift) - .25 * recoil;
	const fore = lerp(hold.fore + (index ? .22 : .17) * breath - .19 * rig.crouch
		- (index ? .14 : .39) * rig.cheer + (index ? -.22 : .23) * counter + .14 * rig.nod, aim.fore, lift) + .29 * recoil;
	const reach = (p: Point, angle: number, length: number) => ({ x: p.x + Math.cos(angle) * length, y: p.y + Math.sin(angle) * length });
	const elbow = reach(shoulder, upper, upperLength);
	const grip = reach(elbow, upper + fore, foreLength);
	const barrelOffset = (PISTOL.muzzle.y - PISTOL.grip.y) * PISTOL.height;
	const axis = target ? Math.atan2(target.y - grip.y, target.x - grip.x) - Math.asin(
		Math.max(-.92, Math.min(.92, barrelOffset / Math.max(1, Math.hypot(target.x - grip.x, target.y - grip.y)))),
	) : hold.rest;
	const restingWrist = hold.rest - .20 * breath - (index ? .24 : .69) * rig.cheer + .18 * rig.nod
		+ .15 * rig.brace + (index ? -.26 : .30) * counter - .27 * rig.air + (index ? .16 : -.13) * rig.lean
		+ .22 * rig.slump + .10 * rig.peer;
	const rotation = lerp(restingWrist, axis, ease(clamp01(lift)));
	return { shoulder, elbow, grip, upper, fore: upper + fore, rotation };
};

export function muzzleOf(index: number) {
	const stage = shrimpStage();
	const { grip, rotation } = armTransform(index, stage);
	const dx = (PISTOL.muzzle.x - PISTOL.grip.x) * PISTOL.width;
	const dy = (PISTOL.muzzle.y - PISTOL.grip.y) * PISTOL.height;
	const c = Math.cos(rotation);
	const s = Math.sin(rotation);
	const x = grip.x + dx * c - dy * s - CAPTAIN.centerX;
	const y = grip.y + dx * s + dy * c - CAPTAIN.footY;
	const sc = Math.cos(stage.rotation);
	const ss = Math.sin(stage.rotation);
	return {
		x: stage.x + (x * sc - y * ss) * stage.scale,
		y: stage.footY + (x * ss + y * sc) * stage.scale,
	};
}

export const cellOnMain = (position: Position) => {
	const board = stateGameDerived.boardLayout();
	const local = cellCenter(position);
	return { x: board.x + (local.x - board.pivot.x) * board.scale, y: board.y + (local.y - board.pivot.y) * board.scale };
};

