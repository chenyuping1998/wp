// Regression gate for the five-stop guarantee and tease-only pitch lift.
import fs from 'node:fs';

// CRLF -> LF: a Windows checkout (core.autocrlf) has CRLF, and the patterns below match \n\t\t.
const read = (file) => fs.readFileSync(file, 'utf8').replace(/\r\n/g, '\n');
const state = read('src/game/stateGame.svelte.ts');
const sound = read('src/components/Sound.svelte');
const callback = state.match(/onReelStopping:\s*\(\) => \{([\s\S]*?)\n\t\t\},\n\t\tonSymbolLand/)?.[1] ?? '';

// what a stop sounds like: handed over ahead of its beat by a timer, or by the callback when the reel is down first
const tell = state.match(/const tellStop = \([\s\S]*?\n\};/)?.[0] ?? '';

const failures = [];
if (!tell) failures.push('cannot find tellStop');
if (!callback) failures.push('cannot find onReelStopping callback');
if (/stickyWildReels[\s\S]{0,80}return/.test(callback)) failures.push('sticky reel still skips its stop sound');
// No merged blocks (2026-11-14, kept for Zombie Siege). Every reel plays its own stop;
// a teased reel plays the heavy one.
// Ordinary stops are a clunk a semitone up per reel (reel_1..5), picked
// inside playReelStop; both go through the 50 ms audio-clock queue.
if (!callback.includes('tellStop(reelIndex, symbols, landingAt(reelIndex))')) failures.push('a reel that is down early says nothing');
if (!tell.includes('if (told[reelIndex]) return;') || !/told\.fill\(false\)/.test(state)) failures.push('a stop can be heard twice, or never again');
if (!tell.includes("teasing ? 'sfx_reel_stop_tease' : 'sfx_reel_stop'")) failures.push('tease routing is missing');
// on the beat the reel was aimed at (src/game/reelBeat.ts, design/check_reel_beat.mjs)
if (!/const delay = at === undefined \? 0 : delayTo\(at\)/.test(tell)) failures.push('a stop is not put on its beat');
// early enough to be heard on it: the output's lag and a late timer (src/game/audioClock.ts)
if (!/setTimeout\(\(\) => tellStop\(reelIndex, visible, at\), at - musicClock\.leadMs\(\) - TELL_MS/.test(state)) failures.push('a stop is not handed over ahead of its beat');
if (/return;/.test(callback)) failures.push('a reel can skip its own stop');
if (!sound.includes('const REEL_STOP_MIN_GAP = 0.05')) failures.push('audio-clock stop scheduler is missing');
if (!sound.includes("sfx_reel_stop: { name: 'reel_1', volume: 0.6, rate: 1 }")) failures.push('normal stop is not unified at rate 1');
if (!sound.includes("name = `reel_${reelStopCount + 1}` as SfxName")) failures.push('ordinary stops do not walk the numbered takes');
if (!sound.includes("sfx_reel_stop_tease: { name: 'reel_heavy', volume: 0.65, rate: 1 }")) failures.push('tease stop is not routed to reel_heavy');
if (!sound.includes('playReelStop(mapped.name, mapped.volume ?? 1, mapped.rate ?? 1, delay ?? 0)')) failures.push('tease stop bypasses the reel-stop queue');

if (failures.length) {
	console.error('FAIL: reel-stop sound contract');
	failures.forEach((failure) => console.error(`  - ${failure}`));
	process.exit(1);
}
console.log('OK: one stop per reel (reel_1..5 in order), heavy stop on teased reels; 50ms collision spacing');
