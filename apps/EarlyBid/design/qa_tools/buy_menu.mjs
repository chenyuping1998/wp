// node design/qa_tools/buy_menu.mjs <寬x高,…> <語言,…>（需要 pnpm dev，3070）
// 每個尺寸 × 語言量購買選單：BUY 的底邊有沒有露出、標題有沒有超出卡片
import { spawnSync } from 'node:child_process';
const [sizes, langs] = [process.argv[2].split(','), process.argv[3].split(',')];
const M = `(async()=>{window.__SWAN_PANEL__({name:'buyBonus'});await new Promise(r=>setTimeout(r,900));const p=document.querySelector('.swan-buy');const r=p.getBoundingClientRect();const lim=Math.min(innerHeight,r.top+p.clientTop+p.clientHeight);const b=[...p.querySelectorAll('.ticket button')].map(x=>Math.round(x.getBoundingClientRect().bottom));const f=[...p.querySelectorAll('.ticket .foot')].map(x=>Math.round(x.getBoundingClientRect().bottom));const h=[...p.querySelectorAll('.ticket h3,.ticket button,.ticket .price,.ticket .stub,header h2')].filter(x=>{const c=(x.closest('.ticket')||p).getBoundingClientRect(),q=document.createRange();q.selectNodeContents(x);const z=q.getBoundingClientRect();return z.left<c.left+2||z.right>c.right-2}).map(x=>x.textContent.trim().slice(0,24));return JSON.stringify({limit:Math.round(lim),buy:Math.max(...b),foot:Math.max(...f),wide:h,panel:[Math.round(r.top),Math.round(r.bottom),innerHeight,Math.round(r.left),Math.round(r.right),innerWidth]})})()`;
for (const z of sizes) for (const l of langs) {
	const a = ['design/qa_tools/play.mjs', '--size', z, '--do', `buy=${M}`, '--out', `design/qa/after/buy-${z}-${l}`]; if (l !== 'en') a.push('--lang', l);
	const r = spawnSync('node', a, { encoding: 'utf8' }); const o = (r.stdout + r.stderr).split('\n').find((x) => x.includes('limit')) ?? (r.stdout + r.stderr).slice(-200);
	const j = /\{.*\}/.exec(o)?.[0].replaceAll('\\"', '"'); let v; try { v = JSON.parse(j); } catch { console.log(z, l, o); continue; }
	console.log(z, l, v.buy <= v.limit + 1 ? 'ok ' : 'HIDDEN', `buy ${v.buy} foot ${v.foot} limit ${v.limit}`, v.wide.length ? 'WIDE ' + v.wide.join('|') : '', 'panel', v.panel.join('/'));
}
