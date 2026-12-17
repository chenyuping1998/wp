#!/usr/bin/env node
// check_load_weight.mjs — 讀取速度體檢（靜態分析，不開瀏覽器）
//
// 用法（在 E:\stake\wp 下）：
//   E:\stake\tools\node-v22.23.1-win-x64\node.exe .claude/skills/load-speed/scripts/check_load_weight.mjs apps/<款> [apps/<款2> ...] [--json out.json] [--list]
//
// 做的事：
//  1. 用 esbuild 實際執行 src/game/assets.ts，拿到 pixi 註冊表（key / type / src / preload）
//  2. 展開 json（spritesheet、spine atlas、sounds.json）連帶的圖片／音檔
//  3. 算出三段重量：
//       A. preload:true —— AssetsLoader 載完這批才渲染任何 pixi 畫面（pixi 讀取頁會黑屏等它）
//       B. 註冊表其餘 —— stateApp.loaded 要等它，讀取條跑完前必須下載
//       C. 其他 src 有寫到的檔案 —— 執行期才 fetch（音效、骨架、逐格 sheet），可能在讀取中搶頻寬
//  4. 找出 static 裡 src 完全沒提到的檔案（換皮殘留候選）
//  5. 格式警告：大 png、wav、超大尺寸圖、大 json、build 多出 static 沒有的檔
//
// 判定是啟發式：動態拼路徑（`${name}.wav`、`h${i}.png`）會被歸到「可能動態」而不是「未引用」。
// 刪檔前務必 grep 確認，並重 build。

import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL, fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';

const WP = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../../..');
const require = createRequire(path.join(WP, 'package.json'));

function findEsbuild() {
	const pnpm = path.join(WP, 'node_modules/.pnpm');
	const dirs = fs.readdirSync(pnpm).filter((d) => /^esbuild@\d/.test(d)).sort().reverse();
	for (const d of dirs) {
		const p = path.join(pnpm, d, 'node_modules/esbuild');
		if (fs.existsSync(p)) return require(p);
	}
	throw new Error('找不到 esbuild（wp/node_modules/.pnpm/esbuild@*）');
}
const esbuild = findEsbuild();

const ASSET_EXT = /\.(png|webp|jpe?g|gif|avif|ktx2|basis|json|atlas|skel|bin|wav|mp3|m4a|ogg|webm|mp4|ttf|otf|woff2?|svg|txt|css)$/i;
const AUDIO = /\.(wav|mp3|m4a|ogg|webm)$/i;
const IMG = /\.(png|webp|jpe?g|gif|avif)$/i;

const args = process.argv.slice(2);
const jsonOut = args.includes('--json') ? args[args.indexOf('--json') + 1] : null;
const listAll = args.includes('--list');
const apps = args.filter((a, i) => !a.startsWith('--') && args[i - 1] !== '--json');
if (!apps.length) {
	console.error('用法: check_load_weight.mjs apps/<款> [...] [--json out.json] [--list]');
	process.exit(1);
}

const mb = (n) => (n / 1048576).toFixed(2) + 'MB';
const kb = (n) => (n / 1024).toFixed(0) + 'KB';
const norm = (p) => p.split(path.sep).join('/');

function walk(dir, out = []) {
	if (!fs.existsSync(dir)) return out;
	for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
		const p = path.join(dir, e.name);
		if (e.isDirectory()) {
			if (e.name === 'node_modules' || e.name === '.svelte-kit') continue;
			walk(p, out);
		} else out.push(p);
	}
	return out;
}

function imageSize(file) {
	try {
		const fd = fs.openSync(file, 'r');
		const b = Buffer.alloc(64 * 1024);
		const n = fs.readSync(fd, b, 0, b.length, 0);
		fs.closeSync(fd);
		if (b.readUInt32BE(0) === 0x89504e47) return [b.readUInt32BE(16), b.readUInt32BE(20)];
		if (b.toString('ascii', 0, 4) === 'RIFF' && b.toString('ascii', 8, 12) === 'WEBP') {
			const t = b.toString('ascii', 12, 16);
			if (t === 'VP8X') return [1 + b.readUIntLE(24, 3), 1 + b.readUIntLE(27, 3)];
			if (t === 'VP8L') {
				const v = b.readUInt32LE(21);
				return [(v & 0x3fff) + 1, ((v >> 14) & 0x3fff) + 1];
			}
			if (t === 'VP8 ') return [b.readUInt16LE(26) & 0x3fff, b.readUInt16LE(28) & 0x3fff];
		}
		if (b[0] === 0xff && b[1] === 0xd8) {
			let i = 2;
			while (i < n - 9) {
				if (b[i] !== 0xff) { i++; continue; }
				const m = b[i + 1];
				if (m >= 0xc0 && m <= 0xcf && m !== 0xc4 && m !== 0xc8 && m !== 0xcc)
					return [b.readUInt16BE(i + 7), b.readUInt16BE(i + 5)];
				i += 2 + b.readUInt16BE(i + 2);
			}
		}
	} catch {}
	return null;
}

async function loadRegistry(appDir) {
	const entry = path.join(appDir, 'src/game/assets.ts');
	if (!fs.existsSync(entry)) return { error: '沒有 src/game/assets.ts' };
	const metaUrl = pathToFileURL(entry).href;
	const stub = {
		name: 'stubs',
		setup(b) {
			b.onResolve({ filter: /^\$app\/paths$/ }, () => ({ path: 'app-paths', namespace: 'stub' }));
			b.onResolve({ filter: /^\$app\/environment$/ }, () => ({ path: 'app-env', namespace: 'stub' }));
			b.onLoad({ filter: /^app-paths$/, namespace: 'stub' }, () => ({ contents: 'export const assets="";export const base="";', loader: 'js' }));
			b.onLoad({ filter: /^app-env$/, namespace: 'stub' }, () => ({ contents: 'export const browser=false;export const dev=false;export const building=false;', loader: 'js' }));
			// `import x from './a.png?url'` 之類
			b.onResolve({ filter: /\?(url|raw)$/ }, (a) => ({ path: path.resolve(a.resolveDir, a.path.replace(/\?.*$/, '')), namespace: 'urlimp' }));
			b.onLoad({ filter: /.*/, namespace: 'urlimp' }, (a) => ({ contents: 'export default ' + JSON.stringify(pathToFileURL(a.path).href), loader: 'js' }));
			b.onResolve({ filter: ASSET_EXT }, (a) => (a.path.startsWith('.') && !/\.json$/i.test(a.path) ? { path: path.resolve(a.resolveDir, a.path), namespace: 'urlimp' } : undefined));
		},
	};
	let code;
	try {
		const r = await esbuild.build({
			entryPoints: [entry],
			bundle: true,
			write: false,
			format: 'esm',
			platform: 'node',
			logLevel: 'silent',
			define: { 'import.meta.url': JSON.stringify(metaUrl), 'import.meta.env': '{}' },
			plugins: [stub],
			external: ['pixi.js', 'svelte', 'svelte/*'],
		});
		code = r.outputFiles[0].text;
	} catch (e) {
		return { error: 'esbuild 失敗：' + (e.errors?.[0]?.text ?? e.message) };
	}
	const tmp = path.join(appDir, '.svelte-kit', `__loadweight_${process.pid}.mjs`);
	fs.mkdirSync(path.dirname(tmp), { recursive: true });
	fs.writeFileSync(tmp, code);
	try {
		const mod = await import(pathToFileURL(tmp).href + '?t=' + Date.now());
		return { registry: mod.default };
	} catch (e) {
		return { error: '執行註冊表失敗：' + e.message };
	} finally {
		fs.rmSync(tmp, { force: true });
	}
}

// 註冊表裡的 src → static 下的實體檔
function toStatic(appDir, src) {
	if (typeof src !== 'string') return null;
	let p = src;
	if (p.startsWith('file:')) {
		p = norm(fileURLToPath(p));
		const root = norm(appDir) + '/';
		if (p.startsWith(root)) p = p.slice(root.length);
		const cands = [path.join(appDir, p), path.join(appDir, 'static', p), path.join(appDir, 'static', p.replace(/^src\//, ''))];
		return cands.find((c) => fs.existsSync(c)) ?? null;
	}
	p = p.replace(/^\.?\//, '').replace(/[?#].*$/, '');
	const c = path.join(appDir, 'static', decodeURIComponent(p));
	return fs.existsSync(c) ? c : null;
}

// json / atlas 連帶的檔（相對於該檔資料夾）
function expandDeps(file, seen) {
	const out = [];
	const ext = path.extname(file).toLowerCase();
	if (ext !== '.json' && ext !== '.atlas') return out;
	let text;
	try { text = fs.readFileSync(file, 'utf8'); } catch { return out; }
	const dir = path.dirname(file);
	const names = new Set();
	if (ext === '.atlas') {
		for (const line of text.split(/\r?\n/)) if (IMG.test(line.trim())) names.add(line.trim());
	} else {
		// 只看短字串值，避免把 spine 大 json 全掃
		for (const m of text.matchAll(/"([^"\\]{1,200}\.(?:png|webp|jpe?g|wav|mp3|m4a|ogg|webm|atlas|json))"/gi)) names.add(m[1]);
	}
	for (const n of names) {
		const c = path.resolve(dir, n);
		if (fs.existsSync(c) && !seen.has(c)) { seen.add(c); out.push(c, ...expandDeps(c, seen)); }
	}
	return out;
}

async function analyze(appArg) {
	const appDir = path.resolve(WP, appArg);
	const name = path.basename(appDir);
	const staticDir = path.join(appDir, 'static');
	const staticFiles = walk(staticDir);
	const size = new Map(staticFiles.map((f) => [f, fs.statSync(f).size]));
	const sz = (f) => size.get(f) ?? (fs.existsSync(f) ? fs.statSync(f).size : 0);
	const total = staticFiles.reduce((s, f) => s + sz(f), 0);

	const { registry, error } = await loadRegistry(appDir);
	const pre = new Set(), post = new Set(), missing = [];
	const preKeys = [], postKeys = [];
	if (registry) {
		for (const [key, a] of Object.entries(registry)) {
			if (!a || typeof a !== 'object') continue;
			const srcs = typeof a.src === 'string' ? [a.src] : Object.values(a.src ?? {}).filter((s) => typeof s === 'string');
			const bucket = a.preload ? pre : post;
			(a.preload ? preKeys : postKeys).push(key);
			for (const s of srcs) {
				const f = toStatic(appDir, s);
				if (!f) { missing.push(`${key}: ${s}`); continue; }
				const seen = new Set([f]);
				for (const d of [f, ...expandDeps(f, seen)]) bucket.add(d);
			}
		}
		for (const f of pre) post.delete(f);
	}

	// src 全文（含 .svelte/.ts/.js/.json），排除 dev 路由
	const srcFiles = walk(path.join(appDir, 'src')).filter((f) => /\.(svelte|ts|js|mjs|json|css|html)$/.test(f));
	const srcText = srcFiles.map((f) => fs.readFileSync(f, 'utf8')).join('\n');
	const devText = srcFiles.filter((f) => /[\\/](dev|routes[\\/][^\\/]*(review|dev|lab|test)[^\\/]*)[\\/]/i.test(f)).map((f) => fs.readFileSync(f, 'utf8')).join('\n');
	const quoted = new Set();
	for (const m of srcText.matchAll(/["'`]([^"'`\n]{1,300})["'`]/g)) quoted.add(m[1]);
	const quotedArr = [...quoted];

	const inReg = (f) => pre.has(f) || post.has(f);
	const runtime = new Set(), maybe = [], dead = [];
	for (const f of staticFiles) {
		if (inReg(f)) continue;
		const rel = norm(path.relative(staticDir, f));
		const base = path.basename(rel);
		const stem = base.replace(/\.[^.]+$/, '');
		const relNoExt = rel.replace(/\.[^.]+$/, '');
		if (/^(favicon|robots)/i.test(base) || /licen[sc]e|credits/i.test(rel)) { runtime.add(f); continue; }
		if (srcText.includes(rel) || srcText.includes(base) || srcText.includes(relNoExt)) { runtime.add(f); continue; }
		if (quoted.has(stem) || quotedArr.some((q) => q.includes('${') && q.includes(path.dirname(rel).split('/').pop()) && new RegExp(q.replace(/[.*+?^()|[\]\\]/g, '\\$&').replace(/\$\\?\{[^}]*\}/g, '.+') + '$').test(rel)))
			maybe.push(f);
		else dead.push(f);
	}
	// json 連帶
	for (const f of [...runtime]) { const seen = new Set([f]); for (const d of expandDeps(f, seen)) { runtime.add(d); const i = dead.indexOf(d); if (i >= 0) dead.splice(i, 1); const j = maybe.indexOf(d); if (j >= 0) maybe.splice(j, 1); } }
	for (const f of [...maybe]) { const seen = new Set([f]); for (const d of expandDeps(f, seen)) { const i = dead.indexOf(d); if (i >= 0) { dead.splice(i, 1); maybe.push(d); } } }
	const devOnly = [...runtime].filter((f) => { const b = path.basename(f); return devText.includes(b) && !srcText.replace(devText, '').includes(b); });

	const sum = (s) => [...s].reduce((a, f) => a + sz(f), 0);
	const byType = (s) => {
		const t = {};
		for (const f of s) { const e = path.extname(f).slice(1).toLowerCase(); t[e] = (t[e] ?? 0) + sz(f); }
		return Object.entries(t).sort((a, b) => b[1] - a[1]).map(([e, n]) => `${e} ${mb(n)}`).join(', ');
	};

	// 警告
	const warn = [];
	const gate = [...pre, ...post];
	for (const f of gate) {
		const rel = norm(path.relative(appDir, f)), s = sz(f);
		if (/\.png$/i.test(f) && s > 300 * 1024) warn.push(`[大PNG] ${rel} ${kb(s)} → 轉 webp（q90 / 有透明用 -alpha_q 100）`);
		if (AUDIO.test(f) && /\.wav$/i.test(f)) warn.push(`[WAV進讀取] ${rel} ${kb(s)} → 轉 m4a/mp3，或移出註冊表改執行期載`);
		if (/\.json$/i.test(f) && s > 1024 * 1024) warn.push(`[大JSON] ${rel} ${mb(s)} → minify（wp/tools/minify_spine_json.mjs）或改 .skel`);
		if (IMG.test(f)) { const d = imageSize(f); if (d && Math.max(...d) > 2048) warn.push(`[超大圖] ${rel} ${d[0]}×${d[1]} → 實際顯示多大？縮到 ≤2048`); }
	}
	for (const f of runtime) if (/\.wav$/i.test(f) && sz(f) > 200 * 1024) warn.push(`[大WAV] ${norm(path.relative(appDir, f))} ${kb(sz(f))} → 轉 m4a（add_lumina_sfx.py 的做法）`);
	const dup = new Map();
	for (const f of staticFiles) { const k = path.basename(f) + ':' + sz(f); dup.set(k, [...(dup.get(k) ?? []), f]); }
	for (const [, fs_] of dup) if (fs_.length > 1 && sz(fs_[0]) > 50 * 1024) warn.push(`[重複檔] ${fs_.map((f) => norm(path.relative(staticDir, f))).join(' = ')} ${kb(sz(fs_[0]))}`);

	// build 與 static 對照
	const buildDir = path.join(appDir, 'build');
	const buildExtra = [];
	if (fs.existsSync(buildDir)) {
		for (const f of walk(buildDir)) {
			const rel = norm(path.relative(buildDir, f));
			if (rel.startsWith('_app/') || /^(index\.html|build-version\.txt)$/.test(rel)) continue;
			if (!fs.existsSync(path.join(staticDir, rel))) buildExtra.push(rel);
		}
	}
	const bundle = walk(path.join(buildDir, '_app')).filter((f) => /\.js$/.test(f)).reduce((a, f) => a + fs.statSync(f).size, 0);
	const sideDirs = fs.readdirSync(appDir).filter((d) => /^build[-_]/.test(d) && fs.statSync(path.join(appDir, d)).isDirectory());

	return {
		name, error, total, files: staticFiles.length, bundle,
		pre: { keys: preKeys.length, bytes: sum(pre), files: pre.size, types: byType(pre) },
		post: { keys: postKeys.length, bytes: sum(post), files: post.size, types: byType(post) },
		runtime: { bytes: sum(runtime), files: runtime.size, types: byType(runtime) },
		maybe: maybe.map((f) => [norm(path.relative(staticDir, f)), sz(f)]),
		dead: dead.map((f) => [norm(path.relative(staticDir, f)), sz(f)]).sort((a, b) => b[1] - a[1]),
		devOnly: devOnly.map((f) => norm(path.relative(staticDir, f))),
		missing, warn, buildExtra, sideDirs,
		topGate: gate.map((f) => [norm(path.relative(staticDir, f)), sz(f)]).sort((a, b) => b[1] - a[1]).slice(0, 12),
	};
}

const results = [];
for (const a of apps) results.push(await analyze(a));

// 總表
console.log('\n=== 讀取重量總表 ===');
console.log('款'.padEnd(26) + 'A.preload'.padStart(11) + 'B.讀取條'.padStart(10) + 'A+B'.padStart(10) + 'C.執行期'.padStart(10) + '未引用'.padStart(10) + 'static'.padStart(10) + 'JS'.padStart(9));
for (const r of results) {
	const deadB = r.dead.reduce((a, [, s]) => a + s, 0);
	console.log(r.name.padEnd(26 - [...r.name].filter((c) => c.charCodeAt(0) > 255).length) + mb(r.pre.bytes).padStart(11) + mb(r.post.bytes).padStart(10) + mb(r.pre.bytes + r.post.bytes).padStart(10) + mb(r.runtime.bytes).padStart(10) + mb(deadB).padStart(10) + mb(r.total).padStart(10) + mb(r.bundle).padStart(9));
}

for (const r of results) {
	console.log(`\n=== ${r.name} ===`);
	if (r.error) console.log('  !! ' + r.error);
	console.log(`  A preload  ${r.pre.keys} 鍵 / ${r.pre.files} 檔 ${mb(r.pre.bytes)}  (${r.pre.types})`);
	console.log(`  B 讀取條   ${r.post.keys} 鍵 / ${r.post.files} 檔 ${mb(r.post.bytes)}  (${r.post.types})`);
	console.log(`  C 執行期   ${r.runtime.files} 檔 ${mb(r.runtime.bytes)}  (${r.runtime.types})`);
	console.log('  讀取期最重：' + r.topGate.slice(0, 8).map(([f, s]) => `${f} ${kb(s)}`).join(' | '));
	if (r.missing.length) console.log(`  註冊表指到不存在的檔 ${r.missing.length}：` + r.missing.slice(0, 5).join(' ; '));
	const deadB = r.dead.reduce((a, [, s]) => a + s, 0);
	console.log(`  未引用（換皮殘留候選）${r.dead.length} 檔 ${mb(deadB)}`);
	for (const [f, s] of r.dead.slice(0, listAll ? 9999 : 15)) console.log(`    - ${f} ${kb(s)}`);
	if (!listAll && r.dead.length > 15) console.log(`    …另 ${r.dead.length - 15} 檔（--list 全列）`);
	if (r.maybe.length) console.log(`  可能動態引用（別直接刪）${r.maybe.length} 檔 ${mb(r.maybe.reduce((a, [, s]) => a + s, 0))}`);
	if (r.devOnly.length) console.log(`  只有 dev/審圖頁用到 ${r.devOnly.length} 檔：` + r.devOnly.slice(0, 6).join(', '));
	if (r.buildExtra.length) console.log(`  build/ 有、static 沒有（舊 build 殘留，重 build 前先清 build/）${r.buildExtra.length} 檔：` + r.buildExtra.slice(0, 5).join(', '));
	if (r.sideDirs.length) console.log(`  app 根目錄的側邊 build 資料夾（不會上傳，但佔空間）：${r.sideDirs.join(', ')}`);
	console.log(`  警告 ${r.warn.length}：`);
	for (const w of r.warn.slice(0, listAll ? 9999 : 20)) console.log('    ' + w);
	if (!listAll && r.warn.length > 20) console.log(`    …另 ${r.warn.length - 20} 條`);
}
if (jsonOut) fs.writeFileSync(jsonOut, JSON.stringify(results, null, 1));
