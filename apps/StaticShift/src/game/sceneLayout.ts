/**
 * Static Shift backdrop layers (review 2026-11-13 "The background is too static";
 * order design/審核修正_20261113). Coordinates are PLATE units: landscape plate
 * 1920x1080, portrait plate 1080x1920. Kinds and fields: components/SceneLife.svelte.
 * only: 'land' | 'port'. A layer whose key is not loaded is skipped.
 *
 * What a screen actually shows of the plate (measured on the real layout):
 *   landscape 16:9  board frame x 470-1450, the cast from x ~1520; the frame
 *                   runs top to bottom, so life lives in the left strip (and
 *                   around the cast's head on the right)
 *   portrait        the cover crop leaves x 96-984; cast x 437-870 y 193-728,
 *                   board y 734-1462, floor strip y 1467-1593
 * Nothing that moves sits behind the board; the cast's own side gets no pale
 * light (cast-reads-off-background). Things against the UI (the studio sign the
 * free-spin ticket hangs under, the pigeon above the bet bar) are StudioLife's.
 *
 * Object sprites are stored at ~1.5x their size here; `s` scales them down.
 */
const sceneLayout = {
	plates: {
		mg: { land: 'gbBgBase', port: 'ssBgMgPort' },
		fg: { land: 'gbBgFeature', port: 'ssBgFgPort' },
	},
	mg: {
		layers: [
			// 12-28 (B22, the newest games' bar for a living background): the ceiling fan's shadow over the whole room
			{ only: 'land', kind: 'fan', x: 960, y: 470, radius: 1180, count: 4, angle: 30, rpm: 5, squash: 0.86, alpha: 0.3,
				_: 'hub behind the reel case' },
			{ only: 'port', kind: 'fan', x: 540, y: 1000, radius: 1150, count: 4, angle: 30, rpm: 5, alpha: 0.3 },
			// ---- landscape: the night studio --------------------------------
			{ only: 'land', kind: 'wave', quad: [78, 30, 292, 100, 75, 232], rect: [0.08, 0.42], color: 0xb8d080,
				_: 'the wall monitor: a scrolling signal trace (StudioLife sign covers its lower half at 16:9)' },
			{ only: 'land', kind: 'wave', quad: [108, 458, 208, 462, 106, 487], rect: [0.15, 0.85], color: 0x15191f,
				_: 'left console read-out' },
			{ only: 'land', kind: 'wave', quad: [334, 468, 408, 472, 336, 494], rect: [0.15, 0.85], color: 0x15191f,
				_: 'right console read-out' },
			{ only: 'land', kind: 'sprite', key: 'ssScDeck', x: 395, y: 297, s: 0.664, ax: 0.5, ay: 1,
				_: 'reel-to-reel deck standing on the shelf' },
			{ only: 'land', kind: 'spin', key: 'ssScReel', x: 362, y: 190, s: 0.68, rpm: 22, burst: [11, 1.4], _: 'left reel' },
			{ only: 'land', kind: 'spin', key: 'ssScReel', x: 428, y: 190, s: 0.68, rpm: 22, burst: [11, 1.4], _: 'right reel' },
			{ only: 'land', kind: 'sway', key: 'ssScPlantTall', x: 380, y: 886, s: 0.667, amp: 1.6, period: 2.8,
				_: 'rubber plant on the floor by the stool' },
			{ only: 'land', kind: 'swing', key: 'ssScLampC', x: 1712, y: 0, s: 0.66, amp: 2.2, period: 3.6,
				_: 'pendant lamp over the door, above the DJ (no light wedge on the cast side)' },
			{ only: 'land', kind: 'hall', rect: [1768, 226, 44, 246], period: 7.5, duty: 0.32, phase: 0.55,
				_: '12-06: the corridor behind the studio door window — breathing strip light + someone walking past' },
			// ---- portrait: the same studio, centre of the room ---------------
			{ only: 'port', kind: 'swing', key: 'ssScPlantHang', x: 150, y: 92, s: 0.6, ax: 0.5, ay: 0, amp: 2, period: 3.1, phase: 0.3,
				_: 'pothos hanging from the ceiling pipe' },
			{ only: 'port', kind: 'swing', key: 'ssScLampB', x: 300, y: 0, s: 0.667, amp: 2.5, period: 3.9,
				cone: { x: 0, y: 292, len: 360, top: 46, bottom: 150, alpha: 0.12 }, _: 'pendant lamp and its flat light (kept off the cast)' },
			{ only: 'port', kind: 'blink', keys: ['ssScSignOff', 'ssScSignOn'], x: 262, y: 525, s: 0.71, pattern: 'neon',
				label: { lines: ['STATIC', '89.4 FM'], x: 38, y: -26, size: [36, 20], color: 0x15191f },
				aboveBoard: { gap: 18, minY: 420, minScale: 0.7 },
				_: 'the studio light box (landscape has it as StudioLife\'s sign)' },
		],
	},
	fg: {
		layers: [
			// 12-28 (B22): a searchlight over the city in the sky's own blue, cloud shadows on the roof. The light only ever
			// sweeps the side the host is NOT on (house-rules B7: nothing pale behind the cast).
			{ only: 'land', kind: 'beam', x: 700, y: 640, len: 1300, top: 26, bottom: 420, angle: 148, amp: 24, period: 9, screen: true, color: 0x5f6fa8, alpha: 0.5 },
			{ only: 'land', kind: 'shade', rect: [0, 712, 1920, 368], count: 5, period: 21, alpha: 0.34 },
			{ only: 'port', kind: 'beam', x: 250, y: 780, len: 1100, top: 24, bottom: 330, angle: 170, amp: 11, period: 9, screen: true, color: 0x5f6fa8, alpha: 0.5 },
			{ only: 'port', kind: 'shade', rect: [0, 1400, 1080, 520], count: 3, period: 16, alpha: 0.3 },
			// ---- landscape: the radio-tower rooftop --------------------------
			{ only: 'land', kind: 'rings', x: 130, y: -30, radius: 380, angle: 70, count: 3, period: 2.4, color: 0xb8d080,
				_: 'signal arcs from the tower top (off the top edge)' },
			{ only: 'land', kind: 'blink', keys: ['ssScBeaconOff', 'ssScBeaconOn'], x: 284, y: 168, s: 0.61, ay: 1, period: 1.2, duty: 0.5,
				_: 'warning beacon on the upper gusset plate' },
			{ only: 'land', kind: 'blink', keys: ['ssScBeaconOff', 'ssScBeaconOn'], x: 326, y: 486, s: 0.61, ay: 1, period: 1.2, duty: 0.5, phase: 0.5,
				_: 'warning beacon on the lower gusset plate, alternating' },
			{ only: 'land', kind: 'blink', keys: ['ssScNeonStarOff', 'ssScNeonStarOn'], x: 410, y: 558, s: 0.583, ay: 1, pattern: 'neon',
				_: 'neon star on the near building' },
			{ only: 'land', kind: 'bulbs', keys: ['ssScBulbOff', 'ssScBulbOn'], points: [8, 652, 452, 704], sag: 46, count: 7, s: 0.7,
				_: 'string lights across the tower legs' },
			{ only: 'land', kind: 'sprite', key: 'ssScMount', x: 380, y: 757, s: 0.57, ax: 0.5, ay: 1, _: 'dish mount on the footing' },
			{ only: 'land', kind: 'swing', key: 'ssScDish', x: 380, y: 708, s: 0.575, ax: 0.55, ay: 0.72, amp: 8, period: 6.5,
				_: 'the dish swivels on its mount' },
			{ only: 'land', kind: 'drift', key: 'ssScCloudB', x: 1250, y: 150, s: 0.8, dx: 850, period: 50,
				_: 'clouds crossing the moon behind the host' },
			{ only: 'land', kind: 'drift', key: 'ssScCloudC', x: 1300, y: 64, s: 0.8, dx: 800, period: 38, phase: 0.5 },
			// ---- portrait ------------------------------------------------------
			{ only: 'port', kind: 'rings', x: 120, y: -40, radius: 330, angle: 70, count: 3, period: 2.4, color: 0xb8d080 },
			{ only: 'port', kind: 'blink', keys: ['ssScBeaconOff', 'ssScBeaconOn'], x: 236, y: 178, s: 0.61, ay: 1, period: 1.2, duty: 0.5 },
			{ only: 'port', kind: 'blink', keys: ['ssScBeaconOff', 'ssScBeaconOn'], x: 250, y: 420, s: 0.61, ay: 1, period: 1.2, duty: 0.5, phase: 0.5 },
			{ only: 'port', kind: 'blink', keys: ['ssScNeonStarOff', 'ssScNeonStarOn'], x: 330, y: 400, s: 0.5, ay: 1, pattern: 'neon' },
			{ only: 'port', kind: 'sprite', key: 'ssScMount', x: 370, y: 600, s: 0.5, ax: 0.5, ay: 1 },
			{ only: 'port', kind: 'swing', key: 'ssScDish', x: 370, y: 558, s: 0.5, ax: 0.55, ay: 0.72, amp: 8, period: 6.5 },
			{ only: 'port', kind: 'drift', key: 'ssScCloudB', x: 260, y: 120, s: 0.7, dx: 900, period: 46 },
			{ only: 'port', kind: 'drift', key: 'ssScCloudC', x: 300, y: 260, s: 0.7, dx: 800, period: 34, phase: 0.5 },
		],
	},
};

export default sceneLayout;
