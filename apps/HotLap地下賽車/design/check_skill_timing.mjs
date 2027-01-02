import assert from 'node:assert/strict';
import { accentDelay, accentRate, accents, seatTime, bottleBeats, impactDuration, impactPose } from '../src/game/skillTiming.ts';

for (const speed of [1, 1.35, 2]) {
	for (const [name, [contact, attack]] of Object.entries(accents)) {
		const rate = accentRate(name, speed);
		assert.ok(seatTime[name] > contact && seatTime[name] < 1.7);
		assert.ok((seatTime[name]-contact)/speed >= .08);
		if (name === 'H1') assert.ok(Math.abs(accentDelay(name,speed,rate)+.56/rate-.71/speed) < .025);
		const error = accentDelay(name, speed, rate) + attack/rate - contact/speed;
		assert.ok(Math.abs(error) < .025, name+' transient '+error);
	}
}
for (const k of [1, .55]) {
	for (const count of [0, 1, 2, 3, 8]) {
		const beats = bottleBeats(count, k);
		assert.equal(beats.length, count * 2);
		assert.ok(beats.every((b, i) => !i || b.ms >= beats[i - 1].ms));
		for (let i = 0; i < count; i++) {
			const pair = beats.filter(b => b.i === i);
			assert.deepEqual(pair.map(b => b.launch), [true, false]);
			assert.equal(pair[0].ms, 190*i*k);
			assert.ok(Math.abs(pair[1].ms-pair[0].ms-360*k) < .01);
		}
	}
	for (const nitro of [false, true]) for (const top of [false, true]) {
		const duration = impactDuration(k);
		for (const hz of [30, 60]) {
			const frames = Math.ceil(duration * hz / 1000);
			const poses = Array.from({length: frames + 1}, (_, i) => impactPose(i/frames, nitro, top));
			for (const pose of [poses[0], poses.at(-1)]) {
				assert.equal(pose.sx, 1);
				assert.equal(pose.sy, 1);
				assert.ok(!pose.angle && !pose.x && !pose.y);
			}
			assert.ok(Math.min(...poses.map(p => p.sy)) < .9);
			assert.ok(Math.max(...poses.map(p => p.sy)) > (nitro ? 1.06 : 1.16));
			assert.ok(poses.every(p => p.y >= (top ? -.02 : -.08) && p.sy < 1.18 && p.sx < 1.18));
		}
	}
}
console.log('Hot Lap skill timing OK: bottle release, impact, rebound and return at both speeds, 30/60 Hz.');
