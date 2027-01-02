type Layout = { canvasSizes: () => { width: number; height: number }; mainLayout: () => { width: number; height: number; x: number; y: number; scale: number } };
/** the middle of the WIN at the foot of the screen, in the main layout's coordinates: where every amount that is paid goes */
export const winFoot = ({ canvasSizes, mainLayout }: Layout) => {
	const canvas = canvasSizes(), main = mainLayout();
	return { x: main.width / 2 + (canvas.width / 2 - main.x) / main.scale, y: main.height / 2 + (canvas.height * 0.94 - main.y) / main.scale };
};
/** how far along its way an amount is: a short pull up first, then it falls */
export const payFall = (t: number) => (t < 0.22 ? -0.05 * Math.sin((Math.PI / 2) * (t / 0.22)) : -0.05 + 1.05 * ((t - 0.22) / 0.78) ** 2);
