// node --experimental-strip-types design/check_sprint.mjs
import assert from 'node:assert/strict';
import config from '../src/game/config.ts';
import { raceCourse, roundPayline, sprintDuration, FLAG_END } from '../src/game/fangPresentation.ts';

let tested = 0, peak = 0, error = 0;
for (const [line,rows] of Object.entries(config.paylines)) {
	for (let n=3; n<=rows.length; n++) {
		const points = rows.slice(0,n).map((y,x) => ({x,y}));
		const route = raceCourse(points,1);
		const duration = sprintDuration(points,1);
		const nearest = points.map(() => Infinity);
		let prev = route.at(0);
		const label = 'payline '+line+', length '+n;
		assert.deepEqual(roundPayline(points,0),points,label);
		assert(duration + FLAG_END < 1.85, label);
		for (let f=0; f<=Math.ceil(60*duration); f++) {
			const car = route.at(f/(60*duration));
			assert(car.d>=prev.d && Number.isFinite(car.angle), label);
			peak = Math.max(peak, Math.abs(car.angle-prev.angle)*180/Math.PI);
			points.forEach((p,i) => {
				nearest[i] = Math.min(nearest[i],Math.hypot(p.x-car.x,p.y-car.y));
			});
			prev = car;
		}
		error = Math.max(error,...nearest);
		assert(Math.abs(prev.d-route.distance)<1e-6, label);
		assert(error<.25, 'Car missed a paid cell on '+label);
		assert(peak<10, 'Sudden change of heading on '+label);
		tested++;
	}
}
console.log(tested+' routes, peak yaw step '+peak.toFixed(2)+' degrees at 60 Hz, maximum miss '+error.toFixed(3)+' cells.');
