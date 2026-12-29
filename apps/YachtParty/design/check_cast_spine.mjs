// Build gate for the cast (Spine 4.3 rigs run live; design/build_game_cast.py packs
// them, design/measure_cast.mjs measures them). Fails when:
//   - a runtime file is missing (rig, atlas sheet, atlas page) or not registered in assets.ts,
//   - the rig is not Spine 4.3, lacks one of its clips (measure_cast.mjs CLIPS: the 8 approved moves and the
//     spin-time charge ready_in / ready / ready_up) or the events the game times on,
//   - the source rig's charge is not the one art/cast/tools/add_ready.py builds (a kit regeneration without it),
//   - an attachment has no frame in the atlas, or a frame lies outside the page,
//   - the shipped rig is stale against its source (checked when the source folder is present:
//     it lives outside this repository),
//   - src/game/castMeasure.ts (the stage's numbers) is stale against the shipped rigs.
// Source consistency only: the rendered motion review (every clip, in game, at 1:1) is still required.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { CAST_FILES, CLIPS, measureAll, render } from './measure_cast.mjs';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

const problems = [];
const fail = (message) => problems.push(message);
const EVENTS = { gaze: 'throw', win_big: 'hat_off', win_big_end: 'hat_on' };
const registry = fs.readFileSync(path.join(root, 'src/game/assets.ts'), 'utf8');
const figure = fs.readFileSync(path.join(root, 'src/components/CastFigure.svelte'), 'utf8');

let drawings = 0;
let addReadyPy = '';
for (const name of Object.values(CAST_FILES)) {
	const dir = path.join(root, 'static/assets/castSpine43', name);
	const files = ['cast.json', 'cast_atlas.json', 'cast_atlas.png'].map((f) => path.join(dir, f));
	const missing = files.filter((f) => !fs.existsSync(f));
	if (missing.length) {
		fail(`${name}: missing ${missing.map((f) => path.relative(root, f)).join(', ')} - run design/build_game_cast.py`);
		continue;
	}
	if (!registry.includes(`assets/castSpine43/${name}/cast_atlas.json`)) fail(`${name}: atlas not registered in src/game/assets.ts`);
	if (!figure.includes(`assets/castSpine43/${name}/cast.json`)) fail(`${name}: rig URL not in CastFigure.svelte`);
	const rig = JSON.parse(fs.readFileSync(files[0], 'utf8'));
	const sheet = JSON.parse(fs.readFileSync(files[1], 'utf8'));
	const png = fs.readFileSync(files[2]);
	const page = { w: png.readUInt32BE(16), h: png.readUInt32BE(20) };
	if (!rig.skeleton?.spine?.startsWith('4.3.')) fail(`${name}: shipped rig is not Spine 4.3`);
	const meta = rig.yachtParty;
	if (!meta?.prefix) {
		fail(`${name}: rig has no yachtParty block - rebuild with design/build_game_cast.py`);
		continue;
	}
	if (!figure.includes(`'${meta.prefix}'`)) fail(`${name}: prefix ${meta.prefix} not in CastFigure.svelte`);
	for (const clip of CLIPS) if (!rig.animations?.[clip]) fail(`${name}: missing clip ${clip}`);
	for (const [clip, event] of Object.entries(EVENTS))
		if (!(rig.animations?.[clip]?.events ?? []).some((e) => e.name === event)) fail(`${name}: ${clip} has no '${event}' event`);
	if (sheet.meta.size.w !== page.w || sheet.meta.size.h !== page.h) fail(`${name}: atlas page ${page.w}x${page.h} != sheet ${sheet.meta.size.w}x${sheet.meta.size.h}`);
	for (const [slot, atts] of Object.entries(rig.skins[0].attachments)) {
		for (const [att, a] of Object.entries(atts)) {
			const f = sheet.frames[meta.prefix + att]?.frame;
			if (!f) {
				fail(`${name}: ${slot}/${att} has no atlas frame`);
				continue;
			}
			if (f.x < 0 || f.y < 0 || f.x + f.w > page.w || f.y + f.h > page.h) fail(`${name}: ${att} frame outside the page`);
			if (f.w !== a.width || f.h !== a.height) fail(`${name}: ${att} frame ${f.w}x${f.h} != attachment ${a.width}x${a.height}`);
			drawings++;
		}
	}
	if (meta.fuse && !rig.skins[0].attachments[meta.fuse.slot]?.[meta.fuse.attachment]) fail(`${name}: fuse drawing ${meta.fuse.slot}/${meta.fuse.attachment} not in the rig`);
	const source = path.join(root, 'design', meta.source);
	if (fs.existsSync(source)) {
		const sha = crypto.createHash('sha256').update(fs.readFileSync(source)).digest('hex').slice(0, 16);
		if (sha !== meta.sourceSha256_16) fail(`${name}: shipped rig is stale against its source - rerun design/build_game_cast.py`);
		// the spin-time charge (2026-12-14): written into the source rig by the cast tools (rig.sh runs it last)
		const addReady = path.join(path.dirname(source), '../../tools/add_ready.py');
		addReadyPy = addReady;
		const r = spawnSync('/Applications/anaconda3/bin/python3', [addReady, source, '--check'], { encoding: 'utf8' });
		if (r.status !== 0) fail(`${name}: source rig's charge missing or stale - run ${path.relative(root, addReady)} ${path.relative(root, source)}`);
	} else console.log(`  (${name}: source rig not on this machine; skipped the staleness check)`);
}

// Cast.svelte enters the charge's clips part-way (riseNow / tryCharge) by add_ready.py's own timing: the hold at rest
// before going down and the share of the stand-up the body takes must be the ones the clips were made with
if (addReadyPy) {
	const py = fs.readFileSync(addReadyPy, 'utf8');
	const cast = fs.readFileSync(path.join(root, 'src/components/Cast.svelte'), 'utf8');
	const hold = py.match(/^HOLD = ([\d.]+)/m)?.[1];
	const body = py.match(/def depth_up\(t\):\s*return depth \* \(1 - ease_in_out\(min\(1\.0, t \/ \(UP \* ([\d.]+)\)\)\)\)/)?.[1];
	const castHold = cast.match(/const READY_HOLD = ([\d.]+);/)?.[1];
	const castBody = cast.match(/const UP_BODY = ([\d.]+);/)?.[1];
	if (!hold || !body || Number(hold) !== Number(castHold) || Number(body) !== Number(castBody))
		fail(`Cast.svelte READY_HOLD ${castHold} / UP_BODY ${castBody} != add_ready.py HOLD ${hold} / stand-up body share ${body}`);
}

const measured = fs.existsSync(path.join(root, 'src/game/castMeasure.ts')) ? fs.readFileSync(path.join(root, 'src/game/castMeasure.ts'), 'utf8') : '';
if (!problems.length && measured !== render(measureAll())) fail('src/game/castMeasure.ts is stale against the shipped rigs - run node design/measure_cast.mjs');

// 12-29: the figures whose rig plays every move (castSet.ts ON): packed from their source rig, measured from it
const spine = spawnSync('/Applications/anaconda3/bin/python3', [path.join(root, 'design/build_cast_spine.py'), '--check'], { encoding: 'utf8' });
if (spine.status !== 0) fail(`static/assets/castSpine or castSpineMeasure.ts: ${(spine.stdout + spine.stderr).trim().split('\n').pop()}`);

if (problems.length) {
	for (const p of problems) console.log(`  !! ${p}`);
	console.log(`${problems.length} cast problem(s)`);
	process.exit(1);
}
console.log(`OK: cast rigs current - ${drawings} drawings framed, ${CLIPS.length} clips + throw/hat_off/hat_on per figure, castMeasure.ts fresh. Rendered review still required.`);
