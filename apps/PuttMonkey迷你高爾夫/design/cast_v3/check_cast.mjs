// The gate for the two figures, on the files the game ships (npm run check:cast, and in the build):
//  1. every clip: no folded triangle in the drawing, no joint past its reach (tools/blender-fx/audit_rig.mjs)
//  2. every move cut at every few tenths of a second by another: nothing jumps (check_actor.mjs, --step 0.3)
//  3. every name the game asks for is a clip of the figure it asks
// `--full` cuts at every tenth, as it was done when the player was written (about 100 s).
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url)), app = path.resolve(here, '../..');
const step = process.argv.includes('--full') ? '0.1' : '0.3';
const run = (...args) => new Promise((done) => {
	const p = spawn(process.execPath, ['--experimental-strip-types', '--no-warnings', ...args], { cwd: here });
	let out = ''; p.stdout.on('data', (d) => (out += d)); p.stderr.on('data', (d) => (out += d)); p.on('close', (code) => done({ code, out }));
});
const failed = [];
const mascot = fs.readFileSync(path.join(app, 'src/components/Mascot.svelte'), 'utf8'), meter = fs.readFileSync(path.join(app, 'src/components/BanditMeter.svelte'), 'utf8');
await Promise.all([['mg', 'sushiMaster', 'gbBandit'], ['fg', 'sushiApprentice', 'gbLookout']].flatMap(([who, dir, key]) => {
	const at = path.join(app, 'static/assets/spines', dir), has = new Set(Object.keys(JSON.parse(fs.readFileSync(path.join(at, 'monkey.json'), 'utf8')).animations));
	const block = mascot.split(`\t\t${key}: {`)[1].split('\n\t\t},')[0];
	const asked = new Set([...block.matchAll(/'(\w+)'/g)].map((m) => m[1]).concat(['idle', 'anticipation', 'dance', 'peek', 'alert', 'bow', 'chestbeat', 'cheer'], who === 'mg' ? ['tapIn'] : ['signal']));
	if (who === 'fg' && !meter.includes("'signal'")) failed.push('BanditMeter no longer asks for signal');
	const missing = [...asked].filter((n) => !has.has(n));
	if (missing.length) failed.push(`${dir}: no clip for ${missing.join(', ')}`);
	return [
		run(path.resolve(app, '../../tools/blender-fx/audit_rig.mjs'), path.join(at, 'monkey.json')).then(({ code, out }) => {
			if (code || !/\b0 with issues/.test(out)) failed.push(`${dir} rig audit:\n${out}`); else console.log(`${dir}: ${out.trim().split('|').pop().trim()}`);
		}),
		run('check_actor.mjs', at, who, '--step', step).then(({ code, out }) => {
			if (code) failed.push(`${dir} hand-overs:\n${out}`); else console.log(`${dir}: ${out.split('\n')[0]}\n${dir}: ${out.trim().split('\n').pop()}`);
		}),
	];
}));
if (failed.length) { console.error(`FAIL check_cast\n${failed.join('\n')}`); process.exit(1); }
console.log('PASS check_cast');
