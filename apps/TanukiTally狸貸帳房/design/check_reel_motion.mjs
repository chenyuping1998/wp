import assert from 'node:assert/strict';
import { createSprayReelBlur, spraySpinOptions } from '../../../packages/utils-slots/src/sprayReelFx.ts';

const sweep = (fps) => {
	const blur = createSprayReelBlur(200), key = {};
	let value = 0;
	for (let i = 0; i <= fps / 2; i++) {
		const t = i * 1000 / fps;
		value = blur.sample({ now: t, offset: t * 4, key, motion: 'spinning' });
	}
	return { blur, key, value };
};
const at30 = sweep(30), at60 = sweep(60);
assert.ok(Math.abs(at30.value - at60.value) < 0.01, 'Blur depends on frame rate');
assert.ok(at60.value > 20 && at60.value <= 28, 'Full-speed sweep is not bounded');
const rebase = at60.blur.sample({ now: 516, offset: -8000, key: {}, motion: 'spinning' });
assert.equal(rebase, at60.value, 'Padding replacement causes a blur flash');
const key = {};
at60.blur.sample({ now: 532, offset: 0, key, motion: 'bouncing' });
let sharpened = rebase;
for (let i = 1; i <= 8; i++) sharpened = at60.blur.sample({ now: 532 + 16 * i, offset: i * 1.6, key, motion: 'bouncing' });
assert.ok(sharpened < rebase * 0.1, 'Blur obscures the stop and landing');
assert.equal(at60.blur.sample({ now: 676, offset: 15, key, motion: 'stopped' }), 0, 'Stopped strip remains blurred');
const normal = spraySpinOptions(160);
const turbo = spraySpinOptions(160, 1);
assert.ok(normal.reelSpinDelay > 0 && turbo.reelSpinDelay === 0, 'Only normal mode staggers startup');
assert.ok(turbo.reelStaggerInTurbo && turbo.reelStopSchedule.gapMs < normal.reelStopSchedule.gapMs, 'Turbo keeps shorter sequential stops');
const pre = createSprayReelBlur(160);
const fullSpeed = normal.reelSpinSpeed;
const sample = (now, offset) => pre.sample({ now, offset, key, motion: 'fake', fullSpeed });
sample(0, 0);
assert.equal(sample(16, -16), 0, 'Startup pullback is sharp');
assert.ok(sample(32, -16 + 16 * fullSpeed) > 0, 'Startup builds blur once the reel is moving down at speed');
console.log('OK: reel blur is frame-rate independent; strip replacement is stable; stop sharpens before landing');
