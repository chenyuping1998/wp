// Regression gate for the five-stop guarantee and tease-only pitch lift.
import fs from 'node:fs';

const state = fs.readFileSync('src/game/stateGame.svelte.ts', 'utf8');
const sound = fs.readFileSync('src/components/Sound.svelte', 'utf8');
const callback = state.match(/onReelStopping:\s*\(\) => \{([\s\S]*?)\n\t\t\},\s*onSymbolLand/)?.[1] ?? '';

const failures = [];
if (!callback) failures.push('cannot find onReelStopping callback');
if (/stickyWildReels[\s\S]{0,80}return/.test(callback)) failures.push('sticky reel still skips its stop sound');
// Wild Alchemy (SPEC §2.2): a merged block lands as ONE wide reel — its first
// reel plays the raised stop, the reels it swallowed play nothing. Ordinary
// reels keep the unified stop; the tease pitch is for blocks (and teases).
if (!callback.includes("teasing || block ? 'sfx_reel_stop_tease' : 'sfx_reel_stop'")) failures.push('block/tease routing is missing');
if (!callback.includes('if (block && reelIndex !== block.reel) return;')) failures.push('a swallowed reel still plays its own stop');
if (!sound.includes('const REEL_STOP_MIN_GAP = 0.072')) failures.push('audio-clock stop scheduler is missing');
// 2026-11-25: the volumes went up (the user found the stops inaudible); the contract is the routing and the rate
if (!/sfx_reel_stop: \{ name: 'reel_stop', volume: [0-9.]+, rate: 1 \}/.test(sound)) failures.push('normal stop is not unified at rate 1');
// 2026-11-10: the block landing has its own heavier sound (reel_stop_block.wav,
// design/generate_wild_alchemy_audio.py) instead of the stop pitched up 1.18x.
// It still goes through the same 72ms audio-clock queue as the reel stops.
if (!/sfx_reel_stop_tease: \{ name: 'reel_stop_block', volume: [0-9.]+, rate: 1 \}/.test(sound)) failures.push('block stop is not routed to reel_stop_block');
if (!sound.includes('playReelStop(mapped.name, mapped.volume ?? 1, mapped.rate ?? 1, wait)')) failures.push('block stop bypasses the reel-stop queue');
// 2026-12-25: the stops are placed on the music (game/reelRhythm.ts). What is left to a stop's beat travels with the
// event and is spent on the audio clock, and the last reel has a stop of its own.
if (!/const hit = reelRhythm\.hit\(reelIndex\);[\s\S]{0,900}delay: hit\.delay,/.test(callback)) failures.push('the stop does not carry its delay to the beat');
if (!/if \(stop\?\.last\) playReelStop\('theme_stop_last', [0-9.]+, 1, wait\);/.test(sound)) failures.push('the last reel has no stop of its own');
if (!/const when = Math\.max\(ctx\.currentTime \+ delay, nextReelStopTime\);/.test(sound)) failures.push('the delay is not spent on the audio clock');

if (failures.length) {
	console.error('FAIL: reel-stop sound contract');
	failures.forEach((failure) => console.error(`  - ${failure}`));
	process.exit(1);
}
console.log('OK: reel stops on the music, the last one its own, one block-landing sound per merged block; 72ms collision spacing');
