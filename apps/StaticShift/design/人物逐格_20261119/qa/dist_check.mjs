// the PACKAGED build (dist/staticshift-playtest, its own stub): the sheets load, a mega win plays without errors;
// screenshots every 150 ms from the big win so the drawings show in the shipped renderer
import { open, sleep } from '/Users/stone/stake-engine/new-games/bounty-blade/qa/review-1117/tools/cdp_lib.mjs';
import { writeFileSync, mkdirSync } from 'node:fs';
import path from 'node:path';
const out = '/Users/stone/stake-engine/wp-banandit/apps/StaticShift/design/人物逐格_20261119/qa/out/dist_1920x1080_15855';
mkdirSync(out, { recursive: true });
const p = await open({ size: '1920x1080', out, query: 'rgs_url=stub.local&sessionID=playtest&currency=USD&device=desktop&forceBook=15855' });
const shot = async (name) => { const { data } = await p.send('Page.captureScreenshot', { format: 'jpeg', quality: 70 }, p.sessionId); writeFileSync(path.join(out, name), Buffer.from(data, 'base64')); };
await p.waitFor('!!window.__PIXI_APP__', 240);
await sleep(9000);
await p.click(960, 540);
await sleep(4000);
await p.space();
for (let i = 0; i < 70; i++) { await sleep(150); await shot(`t${String(i).padStart(2, '0')}.jpg`); }
const sheets = p.requests.filter((r) => /win_big/.test(r.url)).map((r) => `${r.status} ${r.url.split('/').slice(-2).join('/')}`);
console.log('sheets', JSON.stringify(sheets));
console.log('problems', JSON.stringify([...new Set(p.problems)].filter((x) => !/LoadingScreen|Anticipation/.test(x)).map((x) => x.slice(0, 200))));
p.cleanup(); process.exit(0);
