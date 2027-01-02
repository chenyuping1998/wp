// Visual timing only. A slow network, anticipation or a turbo stop must never
// advance the race lights before the corresponding physical reel stops.
const dark = -1e8;
export const garage = $state({ time: 0, start: dark, stops: [dark,dark,dark,dark,dark] });
let end = 0, frame = 0;
const tick = () => {
	garage.time = performance.now();
	frame = garage.time < end ? requestAnimationFrame(tick) : 0;
};
function wake(ms: number) {
	garage.time = performance.now();
	end = garage.time + ms;
	if (!frame) frame = requestAnimationFrame(tick);
}
export function ignition() {
	garage.stops.fill(dark);
	garage.start = dark;
	if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
	garage.start = performance.now();
	wake(1450);
}
export function seatGear(i: number) {
	if (garage.start === dark || i >= garage.stops.length) return;
	garage.stops[i] = performance.now();
	wake(1250);
}
export const smooth = (v:number) => {
	const u = Math.max(0,Math.min(1,v));
	return u*u*(3-2*u);
};
export function gust(delay = 0) {
	const t = garage.time - garage.start - delay;
	return smooth(t/185) * (1-smooth((t-185)/825));
}
export function spring(t: number) {
	if (t <= 0 || t >= 960) return 0;
	return Math.sin(t*.012)*Math.exp(-t*.0033)*(1-smooth((t-650)/310));
}
export function dashLamp(i: number) {
	const age = garage.time - garage.stops[i];
	const last = garage.stops[4] === dark ? 0 : garage.time - garage.stops[4];
	if (age < 0 || age >= 1800) return 0;
	return smooth(age/50)*(.46 + .54*(1-smooth((age-70)/240))) *
		(1-smooth((age-1450)/350))*(1-smooth((last-240-i*38)/310));
}
