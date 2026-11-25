// rig extents (CastFigure43.loadCast) vs the drawings' reach, in skeleton units: the placement must not change
import { open, sleep } from '/Users/stone/stake-engine/new-games/bounty-blade/qa/review-1117/tools/cdp_lib.mjs';
const p = await open({ size: '1280x720', out: '/tmp/ssmeasure', query: 'rgs_url=stub.local&sessionID=playtest&device=desktop' });
await p.waitFor('!!window.__PIXI_APP__', 240);
await sleep(6000);
const r = await p.evaluate(`(async () => { const m = await import('/src/components/CastFigure43.svelte'); const out = {};
	for (const w of ['dj', 'host']) { const c = await m.loadCast(w); const frames = null;
		out[w] = { rig: c.measure, framesFound: Array.isArray(frames) ? frames.length : typeof frames }; }
	return JSON.stringify(out); })()`);
console.log(r);
p.cleanup(); process.exit(0);
