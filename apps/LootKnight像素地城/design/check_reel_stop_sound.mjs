// Regression gate: one stop per reel, each on its beat, and none can be skipped.
//
// 12-25 contract (src/game/stateGame.svelte.ts -> soundReelStop -> Sound.svelte playReelStop):
//   - every reel plays its own stop, a step up the scale each (clapper_1..4), the slab on the last (clapper_5)
//   - a teased reel (two scatters down, or any reel of a SLASH SPIN) drops the gate (reel_stop_block)
//   - the sound is scheduled on the reel's beat (reelBeat.ts), not on the frame that reported it
//   - a row the player stops sounds at once, as one hit: the small stops are strewn a few ms before the slab
//   - the running bed always ends with the last reel, or with a slam
// The grid itself is checked by design/check_reel_beat.mjs.
import fs from 'node:fs';

// CRLF -> LF: a Windows checkout (core.autocrlf) has CRLF, and the patterns below match \n\t\t.
const read = (file) => fs.readFileSync(file, 'utf8').replace(/\r\n/g, '\n');
const state = read('src/game/stateGame.svelte.ts');
const sound = read('src/components/Sound.svelte');
const callback = state.match(/onReelStopping:\s*\(\) => \{([\s\S]*?)\n\t\t\},\n\t\tonSymbolLand/)?.[1] ?? '';
const player = sound.match(/const playReelStop = ([\s\S]*?)\n\t\};/)?.[1] ?? '';

const failures = [];
const need = (text, part, message) => {
	if (!text.includes(part)) failures.push(message);
};
if (!callback) failures.push('cannot find the onReelStopping callback');
if (!player) failures.push('cannot find playReelStop');
if (/\breturn\b/.test(callback)) failures.push('a reel can skip its own stop');
need(callback, "type: 'soundReelStop', reel: reelIndex, last, tease, at, slam", 'a reel does not report its own stop');
need(callback, 'const at = landingAt(reelIndex);', 'a stop is not tied to its planned beat');
need(callback, 'last || slam ? 0', 'the running bed can outlive the reels');
need(sound, 'soundReelStop: playReelStop', 'the stop is not routed to playReelStop');
need(player, '`clapper_${Math.min(4, reel + 1)}`', 'ordinary stops do not climb');
need(player, "playCnSfx('clapper_5', 1, { at, fit: true", 'the last reel has lost its slab, or its beat');
need(player, "playCnSfx('reel_stop_block', 0.95, { at, fit: true", 'a teased reel has lost its gate, or its beat');
need(player, 'playCnSfx(step, 0.78 + 0.04 * reel, { at, fit: true', 'an ordinary stop has lost its beat');

if (failures.length) {
	console.error('FAIL: reel-stop sound contract');
	failures.forEach((failure) => console.error(`  - ${failure}`));
	process.exit(1);
}
console.log('OK: one stop per reel on its beat (clapper_1..4, the slab last), the gate on teased reels, one hit on a slam');
