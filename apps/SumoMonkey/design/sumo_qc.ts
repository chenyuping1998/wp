/**
 * 相撲猴：動作修正器的修正檔 → 遊戲讀的骨架 → 重新烘焙驗收基準 → 跑驗收。一個指令做完。
 *
 * 遊戲（11-16 起）直接用 Spine 4.3 跑 design/sumo_cast/<mg|fg>/<mg|fg>_spine/<mg|fg>.json，
 * src/game/sumoMotion_<mg|fg>.json 是 check_sumo_motion.mjs 用來比對的烘焙基準，兩者要一起更新。
 *
 * 用法（在 apps/SumoMonkey 底下，Node ≥ 22.18）：
 *   node design/sumo_qc.ts 下載/mg.qc.json            放進修正檔並套用（mg、fg 可以一次給兩個）
 *   node design/sumo_qc.ts                            重新套用目前放著的修正檔（骨架重新產生後跑這個）
 *   node design/sumo_qc.ts --clear mg                 拿掉 mg 的修正，骨架逐 byte 回到原本
 *   node design/sumo_qc.ts 下載/mg.qc.json --dry-run  只把套好的骨架寫到 design/qa/qc_dryrun/，遊戲檔不動
 *   --no-check                                        套用＋烘焙，不跑驗收
 *
 * 修正檔存在 design/sumo_cast/<cast>/<cast>.qc.json（換新的時候舊的備份成 <cast>.qc.<時間>.json）。
 * 原始骨架存在 <cast>_spine/<cast>.base.json：每次都從它套用，所以重跑不會疊加；
 * <cast>.json 沒有 qcApplied 記號就表示被重新產生過，它會成為新的原始骨架（舊的備份）。
 */
import { copyFileSync, existsSync, mkdirSync, readFileSync, renameSync, writeFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { spawnSync } from 'node:child_process';
import { basename, dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { applyQc } from '/Users/stone/tools/spine-generator/src/qc/apply.ts';
import { assertQc, type QcFile } from '/Users/stone/tools/spine-generator/src/qc/format.ts';

const APP = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const CASTS = ['mg', 'fg'] as const;
type Cast = (typeof CASTS)[number];
const castDir = (c: Cast) => join(APP, 'design/sumo_cast', c);
const rigPath = (c: Cast) => join(castDir(c), `${c}_spine`, `${c}.json`);
const basePath = (c: Cast) => join(castDir(c), `${c}_spine`, `${c}.base.json`);
const qcPath = (c: Cast) => join(castDir(c), `${c}.qc.json`);
const stamp = () => new Date().toISOString().replace(/[-:]/g, '').replace(/\..*/, '');
const sha = (s: string) => createHash('sha256').update(s).digest('hex').slice(0, 16);

const args = process.argv.slice(2);
const dryRun = args.includes('--dry-run');
const noCheck = args.includes('--no-check');
const clear = new Set<string>();
const files: string[] = [];
for (let i = 0; i < args.length; i++) {
  if (args[i] === '--clear') clear.add(args[++i]);
  else if (!args[i].startsWith('--')) files.push(args[i]);
}
for (const c of clear) if (!CASTS.includes(c as Cast)) throw new Error(`--clear 後面要接 mg 或 fg，收到「${c}」`);

// 1. 認出每個修正檔是 MG 還是 FG
const incoming = new Map<Cast, string>();
for (const f of files) {
  const text = readFileSync(f, 'utf8');
  const q = JSON.parse(text) as QcFile;
  assertQc(q, f);
  const cast = CASTS.find((c) => q.skeleton?.hash === c || q.skeleton?.name === c) ?? CASTS.find((c) => new RegExp(`(^|[^a-z])${c}([^a-z]|$)`, 'i').test(basename(f)));
  if (!cast) throw new Error(`${f}：認不出是 MG 還是 FG（修正檔的 skeleton.name 或檔名要有 mg／fg）`);
  if (incoming.has(cast)) throw new Error(`同時給了兩個 ${cast} 的修正檔`);
  incoming.set(cast, text);
}

const changed: Cast[] = [];
const notes: string[] = [];
for (const cast of CASTS) {
  const rigText = readFileSync(rigPath(cast), 'utf8');
  const rig = JSON.parse(rigText);
  const marker = rig.qcApplied as { base: string; qc: string; file: string; at: string } | undefined;
  // 2. 原始骨架
  let baseText: string;
  if (marker) {
    if (!existsSync(basePath(cast))) throw new Error(`${cast}：骨架有修正記號但找不到原始骨架 ${basePath(cast)}，不能安全重套。請從版本紀錄或 upload 找回原始骨架。`);
    baseText = readFileSync(basePath(cast), 'utf8');
    if (sha(baseText) !== marker.base) throw new Error(`${cast}：原始骨架 ${basename(basePath(cast))} 和骨架裡記的不一樣（有人改過），先確認哪一份才是原始的。`);
  } else {
    baseText = rigText;
    if (!dryRun) {
      if (existsSync(basePath(cast)) && readFileSync(basePath(cast), 'utf8') !== rigText) {
        const old = basePath(cast).replace(/\.json$/, `.${stamp()}.json`);
        renameSync(basePath(cast), old);
        console.log(`${cast}：骨架重新產生過，舊的原始骨架備份成 ${basename(old)}`);
      }
      if (!existsSync(basePath(cast))) writeFileSync(basePath(cast), rigText, 'utf8');
    }
  }
  // 3. 這次要套的修正檔
  if (clear.has(cast) && !dryRun && existsSync(qcPath(cast))) {
    const removed = qcPath(cast).replace(/\.qc\.json$/, `.qc.removed.${stamp()}.json`);
    renameSync(qcPath(cast), removed);
    console.log(`${cast}：修正檔移到 ${basename(removed)}`);
  }
  let qcText = clear.has(cast) ? null : (incoming.get(cast) ?? (existsSync(qcPath(cast)) ? readFileSync(qcPath(cast), 'utf8') : null));
  if (incoming.has(cast) && !dryRun) {
    if (existsSync(qcPath(cast)) && readFileSync(qcPath(cast), 'utf8') !== qcText) {
      const old = qcPath(cast).replace(/\.qc\.json$/, `.qc.${stamp()}.json`);
      copyFileSync(qcPath(cast), old);
      console.log(`${cast}：舊的修正檔備份成 ${basename(old)}`);
    }
    writeFileSync(qcPath(cast), qcText!, 'utf8');
  }
  let outText: string | null = null; // null = 骨架應該等於原始骨架
  if (qcText) {
    const qc = JSON.parse(qcText) as QcFile;
    const r = applyQc(JSON.parse(baseText), qc);
    for (const w of r.warnings) console.log(`${cast} 注意：${w}`);
    for (const a of r.animations) {
      console.log(`${cast}  ${a.name.padEnd(12)} ${a.retimed ? `${a.oldDuration.toFixed(2)}s → ${a.newDuration.toFixed(2)}s` : `${a.oldDuration.toFixed(2)}s`}  ${a.edits} 筆姿勢修改${a.bones.length ? `（${a.bones.join('、')}）` : ''}${a.retimed ? '  改了節奏' : ''}`);
      for (const w of a.warnings) console.log(`      注意：${w}`);
    }
    for (const n of qc.notes ?? []) notes.push(`[${cast} ${n.animation ? `${n.animation} 第 ${Math.round(n.time * (qc.skeleton.fps || 30))} 幀` : '綁定檢查'}${n.bone ? ` · ${n.bone}` : ''}] ${n.text || '（沒寫字）'}`);
    if (r.animations.length) {
      if (marker && marker.base === sha(baseText) && marker.qc === sha(qcText)) {
        console.log(`${cast}：這份修正已經套過，骨架不用改`);
        continue;
      }
      outText = JSON.stringify({ ...r.json, qcApplied: { base: sha(baseText), qc: sha(qcText), file: basename(qcPath(cast)), at: new Date().toISOString() } }, null, 2);
    } else console.log(`${cast}：修正檔裡沒有動作修改（只有標註）`);
  }
  if (dryRun) {
    const dir = join(APP, 'design/qa/qc_dryrun');
    mkdirSync(dir, { recursive: true });
    writeFileSync(join(dir, `${cast}.json`), outText ?? baseText, 'utf8');
    console.log(`${cast}：試跑，套好的骨架寫到 design/qa/qc_dryrun/${cast}.json`);
    continue;
  }
  if (outText === null) {
    if (!marker) continue; // 本來就是原始骨架
    writeFileSync(rigPath(cast), baseText, 'utf8');
    console.log(`${cast}：骨架回到原始骨架`);
  } else {
    writeFileSync(rigPath(cast), outText, 'utf8');
    console.log(`${cast}：已套用到 ${rigPath(cast).replace(APP + '/', '')}`);
  }
  changed.push(cast);
}

if (notes.length) {
  console.log(`\n美術標的問題 ${notes.length} 個（要逐一處理）：`);
  for (const n of notes) console.log(`  • ${n}`);
}
if (dryRun || !changed.length) {
  console.log(dryRun ? '\n試跑結束，遊戲檔沒有動。' : '\n骨架沒有變，不用重新烘焙。');
  process.exit(0);
}

// 4. 重新烘焙驗收基準，再跑驗收（Spine 4.3 實際播放＝烘焙基準、肩膀網格幾何）
console.log('\n重新烘焙 src/game/sumoMotion_*.json …');
const bake = spawnSync(process.execPath, [join(APP, 'design/sumo_export_motion.ts')], { cwd: APP, stdio: 'inherit' });
if (bake.status !== 0) throw new Error('烘焙失敗');
if (noCheck) {
  console.log('\n略過驗收（--no-check）。');
  process.exit(0);
}
const out = join(APP, 'design/qa', `qc_check_${stamp()}`);
console.log(`\n驗收中（結果存在 ${out.replace(APP + '/', '')}）…`);
const check = spawnSync(process.execPath, [join(APP, 'design/check_sumo_motion.mjs'), out], { cwd: APP, stdio: 'inherit' });
if (check.status !== 0) {
  console.log('\n驗收沒過：看上面的錯誤。要退回就跑 node design/sumo_qc.ts --clear mg（或 fg）。');
  process.exit(1);
}
console.log(`\n骨架更新＋烘焙＋驗收都過了（${changed.join('、')}）。
上傳前還要做（house rules）：dev 版逐格看改過的動作與最大彎曲那幾格、跟上一版跑 silhouette_diff.py、桌機與直式各看一次，再用 design/ship.sh 打包。`);
