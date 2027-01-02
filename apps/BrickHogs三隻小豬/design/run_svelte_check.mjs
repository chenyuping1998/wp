// Runs svelte-check from wherever this workspace has it. A sparse worktree may not have the
// package installed in its own node_modules; a sibling worktree of the same repo does.
import { existsSync, readdirSync } from 'node:fs';
import { spawnSync } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const app = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const repo = path.resolve(app, '../..');
const roots = [repo, ...readdirSync(path.dirname(repo)).filter((d) => d.startsWith('wp')).map((d) => path.join(path.dirname(repo), d))];
let bin = null;
for (const root of roots) {
	const pnpm = path.join(root, 'node_modules/.pnpm');
	if (!existsSync(pnpm)) continue;
	const dir = readdirSync(pnpm).find((d) => d.startsWith('svelte-check@'));
	if (dir) { bin = path.join(pnpm, dir, 'node_modules/svelte-check/bin/svelte-check'); break; }
}
if (!bin) { console.error('svelte-check not found in this workspace or a sibling worktree'); process.exit(1); }
const run = spawnSync(process.execPath, [bin, '--threshold', 'error', '--output', 'human'], { cwd: app, stdio: 'inherit' });
process.exit(run.status ?? 1);
