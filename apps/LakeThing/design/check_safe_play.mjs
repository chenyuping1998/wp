#!/usr/bin/env node
/**
 * Gate on money: nothing is bet that the player did not ask for, and nothing the server owes fails in silence.
 *
 *   1. a key that went down is let go of when the page loses the keyboard, whoever gets the real release (the file itself is
 *      run here: packages/components-shared/src/keyboard.ts), and only a fresh press counts as one;
 *   2. while the cover is over the screen it takes every pointer and every key that goes down, and no key that comes up;
 *   3. a held key closes the opening card once;
 *   4. a control of the bar acts when it is let go of only if it was pressed there;
 *   5. with a panel or a notice up no shortcut changes the stake, buys, starts autoplay or takes the notice's place;
 *   6. a bet that is never answered fails and is never sent twice; the end of a round is asked for once more, and what then
 *      still fails stops autoplay and tells the player, without throwing (packages/utils-shared/wait.ts is run here);
 *   7. the probes on `window` are there with ?lakedebug=1 only, and only in dev.
 *
 *   node design/check_safe_play.mjs [--prove]
 */
import { mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';

const ROOT = path.resolve(import.meta.dirname, '..');
const read = (file) => readFileSync(path.join(ROOT, file), 'utf8');
const strip = (code) => code.replace(/<!--[\s\S]*?-->/g, '').replace(/\/\*[\s\S]*?\*\//g, '').replace(/^\s*\/\/.*$/gm, '');
const PACKAGES = '../../packages';
const FILES = {
	keyboard: `${PACKAGES}/components-shared/src/keyboard.ts`,
	enable: `${PACKAGES}/components-shared/src/components/EnableHotkey.svelte`,
	onkey: `${PACKAGES}/components-shared/src/components/OnHotkey.svelte`,
	wait: `${PACKAGES}/utils-shared/wait.ts`,
	machines: `${PACKAGES}/utils-xstate/src/createPrimaryMachines.ts`,
	shortcuts: `${PACKAGES}/components-ui-pixi/src/components/EnableShortcuts.svelte`,
	cover: 'src/components/SceneCover.svelte',
	intro: 'src/components/ui/IntroFeatures.svelte',
	bar: 'src/components/ui/MummyBar.svelte',
	debug: 'src/game/debug.ts',
};
/** the text from `from` to the first line that starts with `to` */
const part = (code, from, to) => {
	const at = code.indexOf(from);
	if (at < 0) throw new Error(`"${from}" is not where it was: this check has to follow it`);
	return code.slice(at, code.indexOf(to, at) + to.length);
};
const settled = (promise) => promise.then((value) => ['ok', value], () => ['failed']);
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

const check = async (code, others) => {
	const problems = [];
	const want = (what, ok) => ok || problems.push(what);
	const dir = mkdtempSync(path.join(tmpdir(), 'lake-play-'));
	const load = async (name) => {
		writeFileSync(path.join(dir, `${name}.ts`), code[name]);
		return import(path.join(dir, `${name}.ts`));
	};

	// 1
	const { listenToKeys } = await load('keyboard');
	const page = Object.assign(new EventTarget(), { document: Object.assign(new EventTarget(), { hidden: false }) });
	const heard = [];
	let field = false;
	const stop = listenToKeys({ accepts: () => !field, down: (key, { repeat }) => heard.push(`${key}${repeat ? ' again' : ''}`), up: (key) => heard.push(`${key} up`) }, page);
	const press = (type, key, keyCode, more = {}) => page.dispatchEvent(Object.assign(new Event(type), { key, code: keyCode, repeat: false, ...more }));
	const says = (what, list) => (want(`${what}: heard "${heard.join(', ')}", wanted "${list.join(', ')}"`, heard.join() === list.join()), (heard.length = 0));
	press('keydown', ' ', 'Space'); press('keyup', ' ', 'Space'); says('a press', ['Space', 'Space up']);
	press('keydown', ' ', 'Space'); page.dispatchEvent(new Event('blur')); says('Space held, the page round the game is clicked', ['Space', 'Space up']);
	press('keydown', ' ', 'Space', { repeat: true }); press('keyup', ' ', 'Space'); says('the keyboard back with Space still held', ['Space again']);
	press('keydown', ' ', 'Space'); page.document.hidden = true; page.document.dispatchEvent(new Event('visibilitychange')); page.document.hidden = false; says('Space held, the tab changed', ['Space', 'Space up']);
	press('keydown', ' ', 'Space'); field = true; press('keyup', ' ', 'Space'); field = false; says('Space let go over a text field', ['Space', 'Space up']);
	press('keydown', 'A', 'KeyA'); press('keyup', 'a', 'KeyA'); says('Shift let go before A', ['A', 'A up']);
	press('keydown', ' ', 'Space'); press('keydown', 'Meta', 'MetaLeft'); press('keyup', 'Meta', 'MetaLeft'); says('Command pressed over a held Space', ['Space', 'Space up', 'Meta', 'Meta up']);
	press('keydown', ' ', 'Space'); stop(); says('the game taken down', ['Space', 'Space up']);
	want('EnableHotkey has listeners of its own, or does not hand on the repeats', /listenToKeys\(/.test(code.enable) && !/addEventListener/.test(code.enable) && /repeat: e\.repeat/.test(code.enable));
	want('OnHotkey takes a repeat for a press', /if \(repeat\) return;/.test(code.onkey));

	// 2
	const cover = strip(code.cover);
	want('the cover takes no pointer', /root\.eventMode = 'static';/.test(cover) && /root\.hitArea = new Rectangle\(\)/.test(cover) && /root\.visible = shut > 0;/.test(cover));
	want('the pointer area of the cover is not the whole canvas', /\[reach\.width, reach\.height\] = \[width, height\];/.test(cover));
	const keep = part(cover, 'const keep = ', '\n	};');
	want('the cover lets keys through', /if \(!sceneCover\.shut \|\| stateModal\.modal\) return;\s*event\.stopImmediatePropagation\(\);/.test(keep) && /<svelte:window onkeydowncapture=\{keep\} \/>/.test(cover));
	want('the cover holds back the release of a key: what was held would never end', !/onkeyup/.test(cover + strip(code.intro)));

	// 3
	const onkey = part(strip(code.intro), 'const onkey = ', '\n	};');
	want('the opening card lets keys through, or closes on a repeat', /event\.stopImmediatePropagation\(\);/.test(onkey) && /event\.repeat/.test(onkey) && onkey.indexOf('event.repeat') < onkey.indexOf('close()') && /\[' ', 'Enter'\]/.test(onkey));

	// 4
	const bar = strip(code.bar);
	const handlers = [...bar.matchAll(/onpointerup=\{([\s\S]*?)\}\n\s*(?:>|on)/g)].map(([, handler]) => handler);
	for (const act of ['pressBuy()', 'pressMenu()', 'openBetMenu(e)', 'step(c.dir)', 'stateReplay.startRequested = true', 'press()', 'pressAuto()', 'pressTurbo()']) {
		const own = handlers.filter((handler) => handler.includes(act));
		want(`the bar: ${act} does not ask whether the press began there`, own.length === 1 && own[0].indexOf('letGo(') >= 0 && own[0].indexOf('letGo(') < own[0].indexOf(act));
	}

	// 5
	const keys = strip(code.shortcuts);
	want('a panel that is open does not count (modal, menu, autoplay)', /const panelOpen = stateModal\.modal != null \|\| stateUi\.menuOpen \|\| stateUi\.barPanelOpen;/.test(keys));
	want('stake, buy and autoplay keys are live over a panel', /const betKeysLive = isIdle && !panelOpen && !stateReplay\.enabled;/.test(keys) && (keys.match(/if \(betKeysLive\) stepBet\(/g) ?? []).length === 2 && /else if \(betKeysLive\) stateModal\.modal = \{ name: 'autoSpin' \}/.test(keys) && /else if \(betKeysLive && [^)]*\) stateModal\.modal = \{ name: 'buyBonus' \}/.test(keys));
	want('the rules and the pay table take the place of what is open', /else if \(!panelOpen\) stateModal\.modal = \{ name \};/.test(keys) && !/modal = [^;]*\{ name: '(gameRules|payTable)' \}/.test(keys));

	// 6
	const { answered, answeredInTwo } = await load('wait');
	const never = () => new Promise(() => undefined);
	const run = async (answers, how) => {
		let asked = 0;
		const request = () => (asked++, answers[Math.min(asked, answers.length) - 1]());
		const [end] = await Promise.race([settled(how(request)), sleep(400).then(() => ['still waiting'])]);
		return `${end}, asked ${asked}`;
	};
	const yes = async () => 1;
	const no = async () => { throw new Error('no'); };
	const once = (request) => answered(request(), 40);
	const twice = (request) => answeredInTwo(request, 80, 5);
	for (const [what, got, right] of [
		['a bet nobody answers', await run([never], once), 'failed, asked 1'],
		['a refused bet', await run([no], once), 'failed, asked 1'],
		['the end of a round, first time', await run([yes], twice), 'ok, asked 1'],
		['the end of a round, second time', await run([no, yes], twice), 'ok, asked 2'],
		['the end of a round, refused twice', await run([no, no, yes], twice), 'failed, asked 2'],
		['the end of a round nobody answers', await run([never, yes], twice), 'failed, asked 1'],
	]) want(`${what}: ${got}, wanted ${right}`, got === right);
	const machines = strip(code.machines);
	const bet = part(machines, 'const handleRequestBet = ', '\n};');
	want('the bet may be sent twice, or waits for good', /await answered\(\s*requestBet\(/.test(bet) && !/answeredInTwo/.test(bet) && (machines.match(/requestBet\(/g) ?? []).length === 1);
	const end = part(machines, 'const handleRequestEndRound = ', '\n};');
	const failed = end.slice(end.lastIndexOf('catch (error)'));
	want('the end of a round is not asked for within the time, twice', /await answeredInTwo\(endRound, ANSWER_MS\)/.test(end) && /const ANSWER_MS = 30_000;/.test(machines));
	want('a round that could not be closed: autoplay or the held Space goes on, or nobody is told', /autoSpinsCounter = 0;/.test(failed) && /isSpaceHold = false;/.test(failed) && /stateModal\.modal = \{ name: 'error', error \};/.test(failed));
	want('a round that could not be closed throws: the round machine stands still in "ending"', !/\bthrow\b/.test(failed));

	// 7
	want('the probes are in the build', /export const debugging = import\.meta\.env\.DEV && /.test(code.debug));
	for (const [file, text] of others) {
		want(`${file}: looks for lakedebug itself`, !/lakedebug=1\(/.test(text));
		// a probe is hung on the window under `if (debugging)`, or after `if (!debugging) return;`
		if (!file.startsWith('src/dev/')) want(`${file}: a probe that does not ask game/debug.ts`, !/\.__[A-Z_]+__ = /.test(text) || /if \(!?debugging\)/.test(text));
	}

	rmSync(dir, { recursive: true, force: true });
	return problems;
};

const source = Object.fromEntries(Object.entries(FILES).map(([name, file]) => [name, read(file)]));
const others = readdirSync(path.join(ROOT, 'src'), { recursive: true }).filter((file) => /\.(ts|svelte)$/.test(file) && file !== 'game/debug.ts').map((file) => [`src/${file}`, strip(read(`src/${file}`))]);

if (process.argv.includes('--prove')) {
	/** the fault, the file it is put back into, what it was, what it becomes */
	const FAULTS = [
		['the page does not let go when it loses the keyboard', 'keyboard', "page.addEventListener('blur', releaseAll);", ''],
		['nor when the tab is changed', 'keyboard', "page.document.addEventListener('visibilitychange', onHide);", ''],
		['a release over a text field is not heard', 'keyboard', 'else release(placeOf(event), event);', 'else if (accepts(event)) release(placeOf(event), event);'],
		['the cover lets the pointer through', 'cover', "root.eventMode = 'static';", "root.eventMode = 'none';"],
		['the cover lets keys through', 'cover', '<svelte:window onkeydowncapture={keep} />', ''],
		['the cover holds back the release', 'cover', '<svelte:window onkeydowncapture={keep} />', '<svelte:window onkeydowncapture={keep} onkeyupcapture={keep} />'],
		['the opening card closes on a repeat', 'intro', ' || event.repeat', ''],
		['Spin takes a press that began on the cover', 'bar', "if (letGo('spin') && !dis) press();", 'if (!dis) press();'],
		['the menu does not count as a panel', 'shortcuts', ' || stateUi.menuOpen', ''],
		['the rules take the place of a notice', 'shortcuts', 'else if (!panelOpen) stateModal.modal = { name };', 'else stateModal.modal = { name };'],
		['a bet waits for good', 'wait', 'return Promise.race([request, late])', 'return (late.catch(() => 0), request)'],
		['a bet is sent twice', 'machines', 'const data = await answered(\n			requestBet({', 'const data = await answeredInTwo(\n			() => requestBet({'],
		['the end of a round is asked for once', 'wait', 'request().catch(() => waitForTimeout(pause).then(request))', 'request()'],
		['a round that could not be closed is only written to the console', 'machines', "		stateModal.modal = { name: 'error', error };\n		console.error(error);\n	}\n};\n\nconst handleUpdateBalance", '		console.error(error);\n	}\n};\n\nconst handleUpdateBalance'],
		['the probes are in the build', 'debug', 'import.meta.env.DEV && ', ''],
		['a probe is there without lakedebug', 'src/game/handlers/features.ts', 'if (debugging) {', '{'],
	];
	let missed = 0;
	for (const [fault, name, was, becomes] of FAULTS) {
		const text = source[name] ?? Object.fromEntries(others)[name];
		if (!text?.includes(was)) throw new Error(`"${fault}": what it replaces is not in ${FILES[name] ?? name} any more`);
		const broken = text.replace(was, () => becomes);
		const [found] = await (source[name] ? check({ ...source, [name]: broken }, others) : check(source, others.map(([file, code]) => [file, file === name ? broken : code])));
		console.log(`${found ? 'caught' : 'MISSED'}  ${fault}${found ? `: ${found}` : ''}`);
		if (!found) missed++;
	}
	process.exit(missed ? 1 : 0);
}
const problems = await check(source, others);
if (problems.length) {
	console.error(`FAIL: ${problems.length}\n  ${problems.join('\n  ')}`);
	process.exit(1);
}
console.log('OK: every bet is asked for by a press on the table, and a server that does not answer is reported');
