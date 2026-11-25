// Probe: open the DEV server with the local stub RGS preloaded, screenshot what comes up.
import { open, sleep } from '/Users/stone/stake-engine/new-games/bounty-blade/qa/review-1117/tools/cdp_lib.mjs';
import { readFileSync } from 'node:fs';
const size = process.argv[2] || '1920x1080';
const preload = readFileSync('/Users/stone/stake-engine/dist/staticshift-reelstart1119/stub-data.js', 'utf8') + ';\n' + readFileSync('/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/playtest_stub.js', 'utf8');
const p = await open({ size, out: 'out/probe', preload, query: `rgs_url=stub.local&sessionID=playtest&currency=USD&device=desktop` });
await p.waitFor('!!window.__PIXI_APP__', 240);
for (const s of [6, 12]) { await sleep(6000); await p.css(`t${s}`); console.log(s, await p.evaluate(`document.body.innerText.slice(0,300)`)); }
console.log('problems', JSON.stringify([...new Set(p.problems)].slice(0, 12)));
p.cleanup(); process.exit(0);
