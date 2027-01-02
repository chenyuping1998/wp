// What is particular to the caddie's build. Units of the skeleton, feet at y = 0.
export default {
	name: 'fg',
	holds: false,
	girdle: { L: [4, 1], R: [-8, -3] },
	foot: {
		L: { heel: { x: -8, y: 22 }, toe: { x: -160, y: 38 }, toeUp: -1 },
		R: { heel: { x: 47, y: 50 }, toe: { x: 134, y: 12 }, toeUp: 1 },
	},
	knee: { L: -0.4, R: -0.12 },
	elbow: { L: -1, R: 1 },
	thumb: 0.5,
	// drawn looking to the board already: there is little room further that way
	gaze: [-1.5, 8, -6, 6],
	face: [null, null],
};
