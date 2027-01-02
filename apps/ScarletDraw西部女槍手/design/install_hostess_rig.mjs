// Copies the hostess Spine 4.2 rigs (built by design/build_hostess_rig.py into the proposal folder) into the app.
// usage: node design/install_hostess_rig.mjs
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const src = 'E:/stake/proposals/ScarletDraw西部女槍手/cels/rig';
for (const [who, name] of [['scarlett', 'scarlettHostess'], ['delilah', 'delilahHostess']]) {
	const out = path.join(root, 'static/assets/spines/hostess', name);
	fs.mkdirSync(out, { recursive: true });
	for (const f of fs.readdirSync(path.join(src, who))) {
		if (!f.startsWith(name)) continue;
		fs.copyFileSync(path.join(src, who, f), path.join(out, f));
		console.log(`${who}: ${f}`);
	}
}
