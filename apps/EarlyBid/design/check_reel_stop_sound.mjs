#!/usr/bin/env node
/**
 * Gate: five reels, five stops you can hear. Every reel that stops sounds (its own wooden stop, or the catalogue that lands
 * on it), and stops that fall together (stop button, super turbo) are put apart on the audio clock instead of on top of
 * each other.
 */
import { readFileSync } from 'node:fs';
import path from 'node:path';

const ROOT = path.resolve(import.meta.dirname, '..');
const state = readFileSync(path.join(ROOT, 'src/game/stateGame.svelte.ts'), 'utf8');
const sound = readFileSync(path.join(ROOT, 'src/components/Sound.svelte'), 'utf8');
const callback = state.match(/onReelStopping:\s*\(\) => \{([\s\S]*?)\n\t\t\},\n\t\tonSymbolLand/)?.[1] ?? '';
const failures = [];
if (!callback) failures.push('onReelStopping is not where it was');
if (/\breturn\b/.test(callback)) failures.push('a reel can stop without a sound');
if (!callback.includes('if (!catalogue) eventEmitter.broadcast') || !callback.includes('`reel_stop_${')) failures.push('a reel without a catalogue does not sound');
if (!/if \(rawSymbol\.name !== 'S'\) return;[\s\S]{0,120}`scatter_land_\$\{/.test(state)) failures.push('a catalogue lands without a sound');
if (!/const REEL_STOP_MIN_GAP = 0\.0[67]\d?;/.test(sound)) failures.push('stops are not spaced on the audio clock');
if (!sound.includes('(/^reel_stop_/.test(name) ? reelStop(name, rate)')) failures.push('a stop goes round the queue');
if (failures.length) {
	console.error(`FAIL: reel stops\n  ${failures.join('\n  ')}`);
	process.exit(1);
}
console.log('OK: every reel stop is heard, 60 ms apart at least');
