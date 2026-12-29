import { easeIn, easeInOut, easeOut } from './animate';
import { lakeShow } from './lakeShow.svelte';
import { seconds } from './showClock';
import { showTime } from './showTime.svelte';
import { BIGGER, ROOF } from './showTiming';
import { BREAKS, CRACKS, OUT, PRESSED, wallAt } from './tallWall';

/** TALLER THAN THE DOOR: how far the wall has scrolled down at this moment, in heights of its picture, and how much of the crack is there */
export const wallNow = () => {
	const { value, from, at } = lakeShow.product;
	if (from < BREAKS && value >= BREAKS) return breakNow();
	const u = Math.max(0, Math.min(1, (showTime.t - at) / seconds(BIGGER.tally)));
	const [old, next] = [wallAt(from), wallAt(value)];
	// a step nearer comes down with a thud; once the roof is open it glides
	const way = next < 0.5 ? easeOut(u) : easeInOut(u);
	return { at: old + (next - old) * way, crack: value >= CRACKS ? (from >= CRACKS ? 1 : u) : 0 };
};
const part = (u: number, from: number, to: number) => Math.max(0, Math.min(1, (u - from) / (to - from)));
/** ... in the spin that goes through the roof: it falls on the cabinet, springs a little, and stands; the cracks run from the blow on; then it gives way */
const breakNow = () => {
	const { value, from, at } = lakeShow.product;
	const u = part((showTime.t - at) / seconds(BIGGER.roof), 0, 1);
	const [old, next] = [Math.min(wallAt(from), PRESSED), wallAt(value)];
	const { thud, breaks } = ROOF;
	const since = (u - thud) * 40;
	const down = old + (PRESSED - old) * easeIn(part(u, 0, thud)) - (u > thud ? 0.012 * Math.exp(-since * 0.45) * Math.abs(Math.sin(since)) : 0);
	return { at: u < breaks ? down : PRESSED + (next - PRESSED) * easeInOut(part(u, breaks, 1)), crack: from >= CRACKS ? 1 : easeOut(part(u, thud, breaks)) };
};
/** seconds since the roof gave way, null: it has not, or that is long ago */
export const sinceRoof = () => {
	const { value, from, at } = lakeShow.product;
	if (from >= BREAKS || value < BREAKS) return null;
	const since = showTime.t - at - seconds(BIGGER.roof) * ROOF.breaks;
	return since >= 0 && since < 2 ? since : null;
};
/** the roof's dark beams are at the top of the page: from the crack to the open sky, 0–1 */
export const underBeams = () => {
	const { at, crack } = wallNow();
	return Math.min(crack, 1 - Math.max(0, Math.min(1, (at - OUT + 0.1) / 0.1)));
};
/** the pictures of the room cover the page: how large they are, canvas px */
export const roomSize = (canvas: { width: number; height: number }) => {
	const [w, h] = canvas.height > canvas.width ? [1080, 1920] : [1920, 1080];
	const k = Math.max(canvas.width / w, canvas.height / h);
	return { width: w * k, height: h * k };
};
