// The brake graphic and the audio must be driven by the same physical reel stop.
import fs from 'node:fs';
const read = (file) => fs.readFileSync(file, 'utf8').replace(/\r\n/g, '\n');
const state = read('src/game/stateGame.svelte.ts');
const sound = read('src/components/Sound.svelte');
const callback = state.match(/onReelStopping:\s*\(\) => \{([\s\S]*?)\n\t\t\},\n\t\tonSymbolLand/)?.[1] ?? '';
const failures = [];
if ((callback.match(/type: 'reelBrake', reel: reelIndex, teased: teasing/g) ?? []).length !== 1 || /return;/.test(callback))
	failures.push('Each physical stop must broadcast one brake event.');
if (callback.includes('sfx_reel_stop')) failures.push('The legacy play would double the brake sound.');
if (!sound.includes("const dialClicks = ['dial_1', 'dial_2', 'dial_3', 'dial_4', 'dial_5']") || !sound.includes('const click = dialClicks[reel]'))
	failures.push('Dial sounds must use the physical index even after a long tease.');
if (!sound.includes('reelBrake: ({ reel, teased }) => playReelStop(reel, teased)') || !sound.includes("playSfx('dial_heavy'"))
	failures.push('The brake event must play the indexed click and support a heavy accent.');
if (!sound.includes('REEL_STOP_MIN_GAP = 0.072') || !sound.includes('TURBO_STOP_MIN_GAP = 0.04'))
	failures.push('The audio queue must space overlapping normal and Turbo stops.');
if (failures.length) {
	console.error(failures.join('\n'));
	process.exit(1);
}
console.log('OK: indexed brake clicks, heavy accent and normal/Turbo collision spacing');
