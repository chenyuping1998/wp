#!/usr/bin/env node
/**
 * Gate: the cast as the game moves it (design/cast_rig.mjs plays the real rigs with the game's own code, no browser).
 *
 *   1. design/cast_reach.json, which the page's layout is built on, is what the figures do now: all of it, a lead's clips by
 *      sort (still, often, rare), a beast that only breathes; no clip is cut sooner than it is measured for (CUT_FROM);
 *   2. every cue cut short by every other cue, every 1/30 s of it: in every frame the scribe has one quill, one near arm, one
 *      far arm and one head, and at the end of each arm the hand that was drawn for it; the knight two arms, one head, and a forearm exactly where his arm is drawn without one;
 *      an arm that is up does not drop for a moment before the next clip lifts it again; and a title that comes while the
 *      arms are up sends the figure off the ground with them up;
 *   3. what the knight is about to throw stays within what he reaches himself, is out of his hand when it flies, and is put
 *      in his hand after the figure has moved: what hangs on a bone is where the bone is drawn;
 *   4. a beast wears what its health says once its clip is over, however the clips came one on the other; what a boss does after
 *      it has lost its crown waits until that is down (beastActs.ts CROWN_DOWN);
 *   5. every atlas has at least as many pixels as the screen shows of it, in the margins, at every window the game is made
 *      for, two device pixels to one.
 *
 *   node design/check_cast.mjs [--report | --prove]
 */
import { readFileSync } from 'node:fs';
import path from 'node:path';

import { BEASTS, CUT_FROM, figure, LEAD_CUES, LEADS, lengthOf, measure, outline, REACH_FILE, rigOf, STEP } from './cast_rig.mjs';

const ROOT = path.resolve(import.meta.dirname, '..');
const { CROWN_DOWN } = await import(path.join(ROOT, 'src/game/beastActs.ts'));
const { HELD, HOP_AT } = await import(path.join(ROOT, 'src/game/castActs.ts'));
const { pageLayout } = await import(path.join(ROOT, 'src/game/marginLayout.ts'));
const { THROW_AT } = await import(path.join(ROOT, 'src/game/castActs.ts'));
const { CLEAR, KILL, MULT, REWARD, STRIKE } = await import(path.join(ROOT, 'src/game/showTiming.ts'));
const { barBoost } = await import(path.join(ROOT, 'src/components/ui/mummyBarGeometry.ts'));

let problems = [];
const wrong = (text) => problems.length < 400 && problems.push(text);

// ── 1 ────────────────────────────────────────────────────────────────────────────────────────────────────────────
const reachIsCurrent = (measured = measure) => {
	const kept = JSON.parse(readFileSync(REACH_FILE, 'utf8'));
	for (const who of [...LEADS, ...BEASTS]) {
		const now = measured(who);
		for (const what of LEADS.includes(who) ? ['reach', 'page', 'still', 'often', 'rare'] : ['reach', 'idle', 'down']) if (now[what].some((value, i) => Math.abs(value - kept[who][what][i]) > 1)) wrong(`${who} (${what}) reaches ${now[what].join(' ')}, design/cast_reach.json says ${kept[who][what].join(' ')}: run node design/cast_rig.mjs, then design/build_game_cast.py --registry`);
	}
};
/** seconds of a clip of a round's own work until the next cue can come, in every column */
const soonest = () => [0, 1, 2].flatMap((tier) => [
	// the volley lands: from the swing (it is let go at THROW_AT of the clip) to a beast that falls, or to the next group
	['a throw', THROW_AT + CLEAR.fly[tier]],
	['a throw in a long chain', THROW_AT + Math.min(...CLEAR.fly)],
	// the freeze, the fall and what the fallen one owes come before the next of them, or the next throw
	['a beast that falls', KILL.freeze[tier] + KILL.fall[tier]],
	['the quill', STRIKE.hush[tier] + STRIKE.hold[tier] + STRIKE.stroke[tier] + STRIKE.read[tier]],
	// the quill has gone: the board falls and is read before the next volley; the stamp: what the fallen one pays comes first
	['a dud', CLEAR.fall[tier] + CLEAR.bounce[tier] + CLEAR.reread[tier] + CLEAR.light[tier]],
	['a stamp', MULT.stamp[tier] + Math.min(...[REWARD.prizeRead, REWARD.symJump, REWARD.wildJump, REWARD.bigRise, REWARD.addRead].map((beat) => beat[tier]))],
]);
const cutsAreLate = (beats = soonest()) => beats.forEach(([what, seconds]) => seconds < CUT_FROM - 0.001 && wrong(`${what} is cut after ${seconds.toFixed(3)} s, design/cast_rig.mjs measures it from ${CUT_FROM} on: lower CUT_FROM`));

// ── 2 ────────────────────────────────────────────────────────────────────────────────────────────────────────────
const limbs = (who, rig) => {
	const names = rig.drawn().filter(({ alpha }) => alpha > 0.05).map(({ slot, name }) => ({ slot, name }));
	const count = (...slots) => names.filter(({ slot }) => slots.includes(slot)).length;
	const bad = [];
	const one = (what, n, want = 1) => n !== want && bad.push(`${n} ${what}`);
	one('heads', count('head'));
	const at = (slot) => names.find((drawing) => drawing.slot === slot)?.name;
	if (who === 'scribe') {
		// a hand is drawn for one arm: the two change in the same frame, or there is a forearm missing between them
		const [near, over, far, book] = ['arm_near_over', 'hand_over', 'arm_far_over', 'hand_far'].map(at);
		if (near ? count('fist') || (over && over !== `hand_${near.slice(4)}`) : count('fist', 'hand_over') !== 1 || (over && over !== 'fist')) bad.push(`${over ?? at('fist') ?? 'no hand'} at the end of ${near ?? at('arm_near')}`);
		if (far ? book !== `hand_far_${far.slice(8)}` || !count('book') : count('hand_far', 'book')) bad.push(`${book ?? 'no hand'} at the end of ${far ?? at('arm_far')}`);
		one('quills', count('quill_back', 'quill', 'quill_over'));
		one('near arms', count('arm_near', 'arm_near_over'));
		one('far arms', count('arm_far', 'arm_far_over'));
	} else {
		one('near arms', count('arm_near'));
		one('far arms', count('arm_far'));
		one('forearms', count('fore_near', 'fore_near_over'), names.some(({ name }) => name === 'arm_near_bend') ? 1 : 0);
	}
	return bad;
};
/** the arms hang: none of the drawings of a raised one */
const hanging = (rig) => !rig.drawn().some(({ slot, name, alpha }) => alpha > 0.05 && ((/^(arm_near|fore_near)/.test(slot) && name !== 'arm_near') || slot === 'arm_far_over'));
/** seconds the arms may hang between two poses in which they are up; longer is a rest */
const FLASH = 0.15;
const cutShort = (spoil = () => {}) => {
	let frames = 0;
	for (const who of LEADS) for (const where of ['show', 'page']) {
		const cues = [...new Set([...LEAD_CUES[who][where], 'settle'])];
		for (const cue of cues) {
			const length = 1.6;
			for (let at = STEP; at < length; at += 1 / 30) for (const other of cues) {
				const own = figure(who);
				spoil(own.rig);
				const step = (seconds) => {
					own.acts.tick(seconds);
					own.rig.update(seconds);
				};
				own.acts.cue(cue);
				step(at);
				const up = !hanging(own.rig);
				let dropped = null;
				own.acts.cue(other);
				for (let t = 0; t < 0.2; t += STEP) {
					step(STEP);
					frames++;
					if (hanging(own.rig)) dropped ??= t;
					else {
						if (up && dropped !== null && t - dropped < FLASH) wrong(`${who}: ${cue} cut at ${at.toFixed(2)} by ${other}: the arms drop for ${(t - dropped).toFixed(2)} s before they go up again (${own.acts.now()})`);
						dropped = null;
					}
					const bad = limbs(who, own.rig);
					if (bad.length) wrong(`${who}: ${cue} cut at ${at.toFixed(2)} by ${other}, ${t.toFixed(2)} s later (${own.acts.now()}): ${bad.join(', ')}`);
				}
			}
		}
	}
	return frames;
};
// ... and the titles of a big win, one on the other
const climbs = () => {
	for (const who of LEADS) for (const gap of [0.84, 1, 1.4, 1.9]) {
		const own = figure(who);
		const step = () => {
			own.acts.tick(STEP);
			own.rig.update(STEP);
		};
		own.acts.cue('cheer');
		for (let t = 0; t < 1.4; t += STEP) step();
		for (let title = 2; title < 5; title++) {
			const stood = outline(own).box;
			own.acts.cue('cheer');
			let high = Infinity;
			for (let t = 0; t < gap; t += STEP) {
				step();
				high = Math.min(high, outline(own).box[3]);
				if (hanging(own.rig)) wrong(`${who}: title ${title}, ${t.toFixed(2)} s after it came (${gap} s apart): the arms hang (${own.acts.now()})`);
			}
			if (high > stood[3] - 30) wrong(`${who}: title ${title} (${gap} s apart): it does not leave the ground`);
		}
	}
};
// ... and every clip by itself from end to end
const throughout = () => {
	for (const who of LEADS) for (const { name, duration } of rigOf(who).data.animations) {
		const own = figure(who);
		own.rig.state.setAnimation(0, name, false);
		for (let t = 0; t <= duration; t += STEP) {
			own.rig.update(t ? STEP : 0);
			const bad = limbs(who, own.rig);
			if (bad.length) wrong(`${who}: ${name} at ${t.toFixed(2)}: ${bad.join(', ')}`);
		}
	}
};

// ... and nothing in the export that the game never plays
const played = () => {
	for (const who of LEADS) {
		const seen = new Set();
		for (const cue of [...LEAD_CUES[who].show, ...LEAD_CUES[who].page, 'settle', 'idle']) for (const first of [null, 'ready', 'throw', 'winBig']) {
			const own = figure(who);
			if (first) own.acts.cue(first);
			own.acts.cue(cue);
			for (let t = 0; t < 15; t += 0.1) {
				own.acts.tick(0.1);
				own.rig.update(0.1);
				seen.add(own.acts.now());
			}
		}
		for (const { name } of rigOf(who).data.animations) if (!seen.has(name)) wrong(`${who}: no cue plays ${name}`);
	}
};

// ── 3 ────────────────────────────────────────────────────────────────────────────────────────────────────────────
const inHand = (early = false) => {
	const { reach } = JSON.parse(readFileSync(REACH_FILE, 'utf8')).knight;
	// the component hangs it up where the player says that the figure stands: nowhere else, and not before
	const cast = readFileSync(path.join(ROOT, 'src/components/CastRig.svelte'), 'utf8');
	const posed = cast.slice(cast.indexOf('rig.onPosed = '), cast.indexOf('\n\t\t};', cast.indexOf('rig.onPosed = ')));
	if (!posed.includes('rig.bone(') || cast.replace(posed, '').includes('rig.bone(')) wrong('CastRig.svelte reads where the hand is before the figure has moved');
	const own = figure('knight');
	let hangs = { x: 0, y: 0 };
	own.rig[early ? 'onEarly' : 'onPosed'] = () => (hangs = own.rig.bone(HELD.bone));
	const r = HELD.size / 2;
	for (const n of [0, 1]) {
		own.acts.cue('throw', { thing: 'something' });
		let out = null;
		for (let t = STEP; t < 0.7; t += STEP) {
			own.acts.tick(STEP);
			own.rig.onEarly?.();
			own.rig.update(STEP);
			const at = own.rig.bone(HELD.bone);
			if (own.acts.held() && Math.hypot(hangs.x - at.x, hangs.y - at.y) > 1) wrong(`the knight's ${own.acts.now()} at ${t.toFixed(2)}: what he holds is ${Math.hypot(hangs.x - at.x, hangs.y - at.y).toFixed(0)} units off his hand`);
			if (own.said.splice(0).includes('throw_off')) own.acts.heard('throw_off');
			if (!own.acts.held()) out ??= t;
			else {
				const { x, y } = own.rig.bone(HELD.bone);
				if (x - r < reach[0] || x + r > reach[2] || y - r < reach[1]) wrong(`the knight's ${own.acts.now()} at ${t.toFixed(2)}: what he holds is at ${x.toFixed(0)} ${y.toFixed(0)}, he reaches ${reach.map((v) => v.toFixed(0)).join(' ')}`);
			}
		}
		if (out === null || Math.abs(out - 0.24) > 0.03) wrong(`throw ${n + 1}: it leaves the hand at ${out?.toFixed(2)}, the throw is timed for 0.24`);
	}
};

// ── 4 ────────────────────────────────────────────────────────────────────────────────────────────────────────────
const wardrobe = () => {
	const last = (look) => (look === 's4' ? 's3' : look);
	for (const who of BEASTS) {
		const boss = who === 'lion' || who === 'owl';
		const looks = boss ? ['whole', 's1', 's2', 's3', 's4'] : ['whole', 'cracked', 'worn'];
		for (const [i, from] of looks.entries()) for (const to of looks.slice(i)) for (const cut of [0.02, 0.1, 0.3, 2]) {
			const own = figure(who);
			const play = (clip, look, seconds, strength = 1) => {
				const act = { clip, at: 0, seconds: lengthOf(who, clip) || 0.5, strength };
				for (let t = 0; t < seconds; t += STEP) {
					own.acts.follow({ act, begun: true, look, lying: look === 's4' });
					own.rig.update(STEP);
				}
			};
			own.acts.follow({ act: null, begun: false, look: from, lying: false });
			own.rig.update(0);
			if (own.acts.worn() !== last(from)) wrong(`${who} put down as ${from} wears ${own.acts.worn()}`);
			play(to === 's4' ? 'ko' : boss && to !== from ? 'stage_up' : 'hit', to, cut, Number(to[1]) || 1);
			if (to !== 's4') play('hit', to, 0.6);
			else play('ko_yield', to, 0.6);
			if (own.acts.worn() !== last(to)) wrong(`${who}: from ${from} to ${to}, cut at ${cut}: it wears ${own.acts.worn()}`);
			// and back to health
			play('shake_off', 'whole', 0.4);
			if (own.acts.worn() !== 'whole') wrong(`${who}: healthy again after ${to}, it wears ${own.acts.worn()}`);
		}
	}
};

/** the crown a boss loses at its third mark is out of the air by the time something else may follow, and not long before */
const crowns = (down = CROWN_DOWN) => {
	for (const who of ['lion', 'owl']) {
		const own = figure(who);
		const seconds = lengthOf(who, 'stage_up3');
		own.acts.follow({ act: null, begun: false, look: 's2', lying: false });
		own.rig.update(0);
		const act = { clip: 'stage_up', at: 0, seconds, strength: 3 };
		let last = 0;
		for (let t = STEP; t < seconds; t += STEP) {
			own.acts.follow({ act, begun: true, look: 's3', lying: false });
			own.rig.update(STEP);
			if (own.rig.drawn().some(({ slot, alpha }) => slot === 'crown_loose' && alpha > 0.05)) last = t / seconds;
		}
		if (process.argv.includes('--report')) console.log(`the ${who}'s crown is in the air until ${last.toFixed(2)} of the clip`);
		if (last > down || last < down - 0.1) wrong(`the ${who}'s crown is in the air until ${last.toFixed(2)} of the clip, what comes next waits until ${down} (CROWN_DOWN)`);
	}
};

// ── 5 ────────────────────────────────────────────────────────────────────────────────────────────────────────────
const SIZES = [[1920, 1080], [1440, 900], [1280, 720], [1024, 768], [1000, 452], [844, 390], [800, 450], [400, 225], [390, 844], [425, 812], [390, 745], [375, 667], [320, 568], [768, 1024]];
const largest = () => {
	const most = {};
	for (const [width, height] of SIZES) for (const scene of ['mg', 'headcount']) {
		const page = pageLayout({ width, height }, scene, barBoost({ width, height }));
		const put = (who, k) => (most[who] = Math.max(most[who] ?? 0, k * 2));
		page.bodies.forEach(({ k }, slot) => put(BEASTS[slot], k));
		if (page.lead) {
			const who = scene === 'mg' ? 'knight' : 'scribe';
			put(who, page.lead.height / -rigOf(who).file.box[1]);
		}
	}
	return most;
};
const sharp = (scaleOf = (who) => rigOf(who).file.atlasScale) => {
	const most = largest();
	for (const [who, need] of Object.entries(most)) {
		if (process.argv.includes('--report')) console.log(`${who.padEnd(7)} atlas ${scaleOf(who)} px to the unit, drawn at up to ${need.toFixed(3)}`);
		if (need > scaleOf(who)) wrong(`${who} is drawn at ${need.toFixed(3)} device px to the unit, its atlas has ${scaleOf(who)}`);
	}
};

if (process.argv.includes('--prove')) {
	/** `who`'s part `name` drawn longer from its own middle, as if the source had been changed and nobody had measured it */
	const longer = (who, slot, by) => () => {
		const { data } = rigOf(who);
		const parts = data.defaultSkin.getAttachments().filter(({ slotIndex }) => data.slots[slotIndex].name === slot).map(({ attachment }) => attachment);
		const was = parts.map(({ scaleX, scaleY }) => [scaleX, scaleY]);
		const size = (i, sx, sy) => {
			Object.assign(parts[i], { scaleX: sx, scaleY: sy });
			parts[i].updateSequence?.();
		};
		parts.forEach((_, i) => size(i, was[i][0] * by, was[i][1] * by));
		reachIsCurrent((name) => (name === who ? measure(name) : JSON.parse(readFileSync(REACH_FILE, 'utf8'))[name]));
		parts.forEach((_, i) => size(i, ...was[i]));
	};
	const CASES = {
		"the knight's far arm a tenth longer": longer('knight', 'arm_far', 1.1),
		"the scribe's quill a tenth longer": longer('scribe', 'quill', 1.1),
		'a throw that is cut a tenth of a second sooner': () => cutsAreLate(soonest().map(([what, seconds]) => [what, seconds - 0.1])),
		'an atlas at half the size': () => sharp((who) => rigOf(who).file.atlasScale / 2),
		'a thing twice as large in the hand': () => {
			const was = HELD.size;
			HELD.size = was * 2.4;
			inHand();
			HELD.size = was;
		},
		// what the game did: the hand was read first, the figure moved after it
		'a thing that is put where the hand was a frame ago': () => inHand(true),
		'a boss that is called on while its crown is in the air': () => crowns(0.7),
		'every clip begins at its beginning, with the arms down': () =>
			cutShort(({ state }) => {
				const begin = state.setAnimation.bind(state);
				state.setAnimation = (...clip) => {
					const entry = begin(...clip);
					let time = 0;
					let told = false;
					Object.defineProperty(entry, 'trackTime', { get: () => time, set: (at) => (told ? (time = at) : (told = true)) });
					return entry;
				};
			}),
		'every title begins the cheer from the start': () => {
			const was = { ...HOP_AT };
			Object.assign(HOP_AT, { knight: 0, scribe: 0 });
			climbs();
			Object.assign(HOP_AT, was);
		},
		'a hand that is drawn for the next arm two frames too soon': () => {
			const { data } = rigOf('scribe');
			const { index } = data.slots.find(({ name }) => name === 'hand_over');
			const line = data.findAnimation('slash').timelines.find((timeline) => timeline.slotIndex === index && timeline.attachmentNames);
			const was = [...line.frames];
			for (let i = 1; i < line.frames.length; i++) if (line.attachmentNames[i]?.endsWith('chest')) line.frames[i] -= 0.034;
			throughout();
			line.frames.forEach((_, i) => (line.frames[i] = was[i]));
		},
		// last: it takes a line out of the rig itself
		'a clip that says nothing about the quill in front, and slots that keep what the clip before left in them': () => {
			const { data } = rigOf('scribe');
			const { index } = data.slots.find(({ name }) => name === 'quill_over');
			for (const animation of data.animations) if (animation.name !== 'flick') animation.timelines = animation.timelines.filter((timeline) => timeline.slotIndex !== index);
			cutShort((rig) => (rig.skeleton.setupPose = () => {}));
		},
	};
	let missed = 0;
	for (const [name, run] of Object.entries(CASES)) {
		problems = [];
		run();
		console.log(`${problems.length ? 'noticed' : 'MISSED '}  ${name}: ${problems[0] ?? ''}`);
		if (!problems.length) missed++;
	}
	process.exit(missed ? 1 : 0);
}
reachIsCurrent();
cutsAreLate();
const frames = cutShort();
climbs();
throughout();
played();
inHand();
wardrobe();
crowns();
sharp();
if (problems.length) {
	console.error(`check_cast: ${problems.length} problem(s)\n  ${problems.slice(0, 30).join('\n  ')}`);
	process.exit(1);
}
console.log(`OK: the cast reaches as far as the page thinks; ${frames} frames of one cue cut short by another: one quill, two arms, one head, no arm that drops on its way up; the wounds are right; the atlases are large enough`);
