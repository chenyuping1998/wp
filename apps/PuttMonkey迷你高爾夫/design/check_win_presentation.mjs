import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import ts from 'typescript';
import assert from 'node:assert/strict';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const source = fs.readFileSync(path.join(root, 'src/game/puttWinPresentation.ts'), 'utf8');
const { outputText } = ts.transpileModule(source, { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 } });
const module = { exports: {} };
new Function('exports', 'module', outputText)(module.exports, module);
const { validWinCells } = module.exports;
assert.deepEqual(validWinCells([{ reel: 0, row: 1 }, { reel: 0, row: 1 }, { reel: -1, row: 2 }, { reel: 1, row: 0 }, { reel: 5, row: 1 }, { reel: 1, row: 4 }], 5, 4), [{ reel: 0, row: 1 }, { reel: 1, row: 4 }]);
for (const dir of ['sushiMaster', 'sushiApprentice']) {
	const raw = JSON.parse(fs.readFileSync(path.join(root, 'static/assets/spines', dir, 'monkey.json')));
	const bones = raw.animations.anticipation.bones;
	for (const name of ['root', ...['pompom', 'clubs', 'towel', 'tail'].filter(n => bones[n])]) {
		for (const keys of Object.values(bones[name])) {
			const first = keys[0], last = keys.at(-1);
			for (const field of ['x', 'y', 'value']) if (field in first) assert.equal(first[field], last[field], `${dir}/${name}: loop seam`);
		}
	}
	if (dir === 'sushiMaster') assert.equal(raw.animations.cheer.bones.root.translatex.at(-1).time, 2.3, 'putt recovery must not be shortened');
	if (dir === 'sushiApprentice') {
		const source = JSON.parse(fs.readFileSync(path.join(root, 'design/source/putt/animation/fg-cheer.source.json')));
		const peakSpeed = keys => Math.max(...keys.slice(1).map((k, i) => Math.abs((k.y - keys[i].y) / (k.time - keys[i].time))));
		assert.ok(peakSpeed(raw.animations.cheer.bones.root.translate) < peakSpeed(source.bones.root.translate) * 0.9, 'celebration should reduce the former peak jump speed');
	}
}
console.log('PASS: cell deduplication/bounds, both anticipation loop seams, putt recovery and reduced jump velocity');
