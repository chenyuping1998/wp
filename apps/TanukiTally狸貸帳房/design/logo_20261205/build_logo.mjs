// Tanuki Tally interim logo (2026-12-05, Stone: 「右上的logo還是tunnel的」): a hanging shop sign (看板) in the bar's
// palette — indigo board, cream rim, cream TANUKI over ochre TALLY, the vermilion seal with the fox's head (buyIcon.ts).
// Replaces ttLogo (1280 x 480, same key and 0.375 aspect) and the sign's chain (ttSignChain 43 x 300) with a straw cord.
//   node build_logo.mjs   (resvg from E:/stake/tools/gen)
import fs from 'node:fs';
import { createRequire } from 'node:module';
const require = createRequire('E:/stake/tools/gen/');
const { Resvg } = require('@resvg/resvg-js');
const APP = 'E:/stake/wp/apps/TanukiTally狸貸帳房';
const src = fs.readFileSync(`${APP}/src/game/buyIcon.ts`, 'utf8');
const BUY = eval(src.slice(src.indexOf('= [') + 2, src.lastIndexOf(';')));
const INDIGO = '#1b2a47', DEEP = '#0f1a30', LIFT = '#2b3d63', OCHRE = '#e8b64a', PAPER = '#f4ead2', INK = '#1a1410', RED = '#c9472c';
const sv = (sh, ink, tile) => sh.c ? `<circle cx="${sh.c[0]}" cy="${sh.c[1]}" r="${sh.c[2]}" fill="${sh.fill === 'ink' ? ink : tile}"/>`
	: sh.s ? `<path d="${sh.s}" fill="none" stroke="${sh.fill === 'ink' ? ink : tile}" stroke-width="${sh.w}" stroke-linecap="round"/>`
	: `<path d="${sh.d}" fill="${sh.fill === 'ink' ? ink : tile}"/>`;
const fonts = { fontFiles: [`${APP}/static/fonts/interim/Anton-Regular.ttf`, `${APP}/static/fonts/interim/Archivo-variable.ttf`], loadSystemFonts: false, defaultFontFamily: 'Anton' };
const W = 1280, H = 480;
// board: a slab with eased corners and two cord eyes at 0.2 / 0.8 of the width (Background.svelte hangs it at ±0.3: eyes drawn there)
const logo = `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">
 <rect x="40" y="52" width="${W - 80}" height="${H - 76}" rx="34" fill="${INK}" opacity="0.35" transform="translate(10 14)"/>
 <rect x="40" y="40" width="${W - 80}" height="${H - 80}" rx="34" fill="${INDIGO}" stroke="${DEEP}" stroke-width="10"/>
 <rect x="66" y="66" width="${W - 132}" height="${H - 132}" rx="22" fill="none" stroke="${PAPER}" stroke-width="7"/>
 <rect x="84" y="84" width="${W - 168}" height="${H - 168}" rx="14" fill="none" stroke="${OCHRE}" stroke-width="3" opacity="0.7"/>
 ${[0.2, 0.8].map((u) => `<circle cx="${W * u}" cy="40" r="15" fill="${DEEP}" stroke="${OCHRE}" stroke-width="5"/>`).join('')}
 <g font-family="Anton" text-anchor="middle">
  <text x="${W / 2 + 70}" y="262" font-size="188" letter-spacing="14" fill="${DEEP}" transform="translate(6 7)">TANUKI</text>
  <text x="${W / 2 + 70}" y="262" font-size="188" letter-spacing="14" fill="${PAPER}">TANUKI</text>
  <text x="${W / 2 + 70}" y="372" font-size="96" letter-spacing="40" fill="${OCHRE}">TALLY</text>
 </g>
 <g transform="translate(232 ${H / 2}) rotate(-6)">
  <rect x="-108" y="-108" width="216" height="216" rx="26" fill="${RED}" stroke="${INK}" stroke-width="9"/>
  <rect x="-90" y="-90" width="180" height="180" rx="14" fill="none" stroke="${PAPER}" stroke-width="4" opacity="0.85"/>
  <g transform="translate(0 6) scale(1.5)">${BUY.map((s) => sv(s, PAPER, RED)).join('')}</g>
 </g>
</svg>`;
fs.writeFileSync(`${APP}/static/assets/tunnel/ttLogo.png`, new Resvg(logo, { font: fonts }).render().asPng());
// a twisted straw cord, 43 x 300, tiles end to end
const cw = 43, ch = 300, n = 10, seg = ch / n;
let twists = '';
for (let i = 0; i < n; i++) {
	const y = i * seg;
	twists += `<path d="M6 ${y + seg * 0.15} Q${cw / 2} ${y - seg * 0.2} ${cw - 6} ${y + seg * 0.55} L${cw - 6} ${y + seg * 0.95} Q${cw / 2} ${y + seg * 0.6} 6 ${y + seg * 1.15} Z" fill="#c99a52" stroke="${INK}" stroke-width="3" stroke-linejoin="round"/>`;
	twists += `<path d="M12 ${y + seg * 0.35} Q${cw / 2} ${y + seg * 0.15} ${cw - 12} ${y + seg * 0.62}" fill="none" stroke="#f0d08c" stroke-width="3" stroke-linecap="round"/>`;
}
const cord = `<svg xmlns="http://www.w3.org/2000/svg" width="${cw}" height="${ch}"><defs><clipPath id="c"><rect x="4" width="${cw - 8}" height="${ch}"/></clipPath></defs><g clip-path="url(#c)"><rect x="6" width="${cw - 12}" height="${ch}" fill="#a87a3c"/>${twists}</g></svg>`;
fs.writeFileSync(`${APP}/design/logo_20261205/cord.png`, new Resvg(cord).render().asPng());
console.log('ok');
