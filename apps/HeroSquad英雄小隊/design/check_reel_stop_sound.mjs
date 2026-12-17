// Regression gate for the five-stop guarantee and tease-only pitch lift.
import fs from 'node:fs';

// CRLF -> LF: a Windows checkout (core.autocrlf) has CRLF, and the patterns below match \n\t\t.
const read = (file) => fs.readFileSync(file, 'utf8').replace(/\r\n/g, '\n');
const state = read('src/game/stateGame.svelte.ts');
const sound = read('src/components/Sound.svelte');
const callback = state.match(/onReelStopping:\s*\(\) => \{([\s\S]*?)\n\t\t\},\n\t\tonSymbolLand/)?.[1] ?? '';

const failures = [];
if (!callback) failures.push('cannot find onReelStopping callback');
if (/stickyWildReels[\s\S]{0,80}return/.test(callback)) failures.push('sticky reel still skips its stop sound');
// No merged blocks (2026-11-14, kept for Hairpin Heat). Every reel plays its own stop;
// a teased reel (two scatters down, or any EXTRA LAP reel) plays the heavy one.
// Ordinary stops are the gear-lever clunk a semitone up per reel (clapper_1..5), picked
// inside playReelStop; both go through the 72 ms audio-clock queue.
if (!callback.includes("teasing ? 'sfx_reel_stop_tease' : 'sfx_reel_stop'")) failures.push('tease routing is missing');
if (/return;/.test(callback)) failures.push('a reel can skip its own stop');
if (!sound.includes('const REEL_STOP_MIN_GAP = 0.072')) failures.push('audio-clock stop scheduler is missing');
if (!sound.includes("sfx_reel_stop: { name: 'reel_stop', volume: 0.6, rate: 1 }")) failures.push('normal stop is not unified at rate 1');
if (!sound.includes("name = `clapper_${reelStopCount + 1}` as CnSfxName")) failures.push('ordinary stops do not walk the clapper takes');
if (!sound.includes("sfx_reel_stop_tease: { name: 'reel_stop_block', volume: 0.6, rate: 1 }")) failures.push('tease stop is not routed to reel_stop_block');
if (!sound.includes('playReelStop(mapped.name, mapped.volume ?? 1, mapped.rate ?? 1)')) failures.push('tease stop bypasses the reel-stop queue');

if (failures.length) {
	console.error('FAIL: reel-stop sound contract');
	failures.forEach((failure) => console.error(`  - ${failure}`));
	process.exit(1);
}
console.log('OK: one stop per reel (clapper_1..5 in order), heavy stop on teased reels; 72ms collision spacing');
