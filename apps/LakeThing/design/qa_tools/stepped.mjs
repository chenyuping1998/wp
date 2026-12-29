/**
 * The game on a clock that only goes when it is told to: 1/60 s, everything that falls due in it, one picture. What is seen in the pictures
 * is what the game's own renderer drew; only the time between two of them is made up. For tools that look at a move picture by picture
 * (acts_film.mjs). Not together with ?headless=1, which has a clock of its own.
 */
export const STEP_MS = 1000 / 60;

/** goes into the page before anything of it runs. `__STEP__.hold()` stops the time, `.on(n)` lets n sixtieths of a second go by, `.free()` gives it back */
const inPage = () => {
	const real = { now: performance.now.bind(performance), frame: window.requestAnimationFrame.bind(window), later: window.setTimeout.bind(window) };
	const epoch = Date.now() - real.now();
	const frames = new Map();
	const timers = new Map();
	let [lost, held, id, asked] = [0, null, 1, false];
	const now = () => held ?? real.now() - lost;
	const report = (error) => real.later(() => { throw error; }, 0);
	performance.now = now;
	Date.now = () => Math.round(epoch + now());
	const ask = () => {
		if (asked || held !== null) return;
		asked = true;
		real.frame(() => {
			asked = false;
			if (held !== null) return;
			for (const [key, act] of [...frames]) if (frames.delete(key)) try { act(now()); } catch (error) { report(error); }
			if (frames.size) ask();
		});
	};
	window.requestAnimationFrame = (act) => (frames.set(++id, act), ask(), id);
	window.cancelAnimationFrame = (key) => void frames.delete(key);
	const fire = (key) => {
		const timer = timers.get(key);
		if (!timer) return;
		if (timer.every === null) timers.delete(key);
		else timer.due = Math.max(timer.due + timer.every, now());
		try { timer.act(...timer.with); } catch (error) { report(error); }
	};
	const arm = (key) => {
		const timer = timers.get(key);
		if (timer && held === null) real.later(() => {
			if (held !== null || timers.get(key) !== timer) return;
			if (timer.due > now() + 0.5) return arm(key);
			fire(key);
			arm(key);
		}, Math.max(0, timer.due - now()));
	};
	const start = (every) => (act, ms = 0, ...rest) => {
		if (typeof act !== 'function') return 0;
		timers.set(++id, { act, due: now() + Number(ms), every: every ? Math.max(1, Number(ms)) : null, with: rest });
		arm(id);
		return id;
	};
	window.setTimeout = start(false);
	window.setInterval = start(true);
	window.clearTimeout = window.clearInterval = (key) => void timers.delete(key);
	/** what has been promised comes before what is due next, as in a page that runs by itself */
	const breathe = () => new Promise((resolve) => {
		const { port1, port2 } = new MessageChannel();
		port1.onmessage = () => (port1.close(), resolve());
		port2.postMessage(0);
	});
	const step = async (ms) => {
		const end = held + ms;
		for (let n = 0; n < 500; n++) {
			const next = [...timers].filter(([, { due }]) => due <= end).sort(([a, one], [b, other]) => one.due - other.due || a - b)[0];
			if (!next) break;
			held = Math.max(held, next[1].due);
			fire(next[0]);
			await breathe();
		}
		held = end;
		for (const key of [...frames.keys()]) {
			const act = frames.get(key);
			if (!frames.delete(key)) continue;
			try { act(held); } catch (error) { report(error); }
			await breathe();
		}
	};
	window.__STEP__ = {
		hold: () => (held = now()),
		free: () => {
			lost = real.now() - held;
			held = null;
			ask();
			[...timers.keys()].forEach(arm);
		},
		on: async (n = 1, after) => {
			for (let i = 0; i < n; i++) {
				await step(1000 / 60);
				if ((await after?.()) === false) return i + 1;
			}
			return n;
		},
	};
};
export const stepped = (page) => page.cdp('Page.addScriptToEvaluateOnNewDocument', { source: `(${inPage})()` });
