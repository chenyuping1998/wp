// What is particular to the golfer's build. Units of the skeleton, feet at y = 0.
export default {
	name: 'mg',
	holds: true,
	towel: true,
	// how far each collar bone goes for one unit of `gi` (+: he turns to the board)
	girdle: { L: [4, 2], R: [-14, -5] },
	// what the shoes turn on; `toeUp`: the sign of the turn that lifts the toes
	foot: {
		L: { heel: { x: 0, y: 60 }, toe: { x: -140, y: 52 }, toeUp: -1 },
		R: { heel: { x: 82, y: 40 }, toe: { x: 190, y: 14 }, toeUp: 1 },
	},
	// a knee goes this far to the side for every unit he sinks
	knee: { L: -0.42, R: -0.3 },
	// which way an elbow points when the arm is led by the hand
	elbow: { L: -1, R: 1 },
	// the right wrist, from the middle of its place on the grip (putter upright), the hand's turn, the fingers' curl
	gripR: { x: 27, y: 64, turn: -44, curl: -26, thumb: 2 },
	thumb: 0.62,
	face: [null, 'smile'],
};
