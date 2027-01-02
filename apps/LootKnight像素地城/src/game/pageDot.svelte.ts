/** Css pixels to a dot on the menus' pages (`--d`): as large as a page of 620 x 340 dots allows (216 across on a phone held
 *  upright), in steps the screen can show evenly. One reading for all of them, kept while any is open. */
let dot = $state(2);
let shape = $state<'land' | 'port' | 'small'>('land');

const measure = () => {
	const { innerWidth: w, innerHeight: h, devicePixelRatio: ratio = 1 } = window;
	shape = h > w ? 'port' : h < 420 || w < 700 ? 'small' : 'land';
	const step = ratio > 1 ? 1 / ratio : 0.5;
	const room = shape === 'port' ? w / 216 : shape === 'small' ? Math.min(w / 330, h / 180) : Math.min(w / 620, h / 340);
	dot = Math.max(1, Math.floor(room / step) * step);
};
if (typeof window !== 'undefined') {
	measure();
	window.addEventListener('resize', measure);
}

export const page = {
	get dot() {
		return dot;
	},
	get shape() {
		return shape;
	},
};
