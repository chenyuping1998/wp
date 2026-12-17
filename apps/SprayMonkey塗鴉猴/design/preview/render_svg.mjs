// Render every *.svg in <dir> to a PNG beside it (resvg from E:/stake/tools/gen).
// usage: node render_svg.mjs <dir>
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
const { Resvg } = createRequire('E:/stake/tools/gen/noop.js')('@resvg/resvg-js');
const dir = process.argv[2];
for (const f of fs.readdirSync(dir).filter((f) => f.endsWith('.svg'))) {
	const svg = fs.readFileSync(path.join(dir, f), 'utf8');
	const png = new Resvg(svg, { font: { loadSystemFonts: true } }).render().asPng();
	fs.writeFileSync(path.join(dir, f.replace(/\.svg$/, '.png')), png);
}
console.log('rendered', dir);
