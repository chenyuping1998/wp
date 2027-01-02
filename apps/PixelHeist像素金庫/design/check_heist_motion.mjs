// Every drawn act a symbol can play has all its drawings, in order, at the counts the game was drawn with, and the
// idle schedule stays sparse and seamless. node design/check_heist_motion.mjs
import { readFileSync, readdirSync, realpathSync } from 'node:fs';
import { createRequire } from 'node:module';
import path from 'node:path';

const need = createRequire(realpathSync(path.resolve('node_modules/vite/package.json')));
const { buildSync } = need('esbuild');
const out = buildSync({
	stdin: { contents: "export * from './src/game/symbolFrameAct'; export * from './src/game/symbolIdleMotion'; export * from './src/game/sceneTiming'; export * from './src/game/crewSheets'; export * from './src/game/vaultLift'; export * from './src/game/transitionFlag'; export * from './src/game/diamondFlare'; export * from './src/game/heistFx'; export * from './src/game/crewTricks'; export * from './src/game/guardCels'; export * from './src/game/symbolBits'; export * from './src/game/symbolBlasts'; export * from './src/game/caperFx'; export * from './src/game/cellKick.svelte';", resolveDir: process.cwd(), loader: 'ts' },
	bundle: true, format: 'esm', write: false, logLevel: 'error',
});
const m = await import(`data:text/javascript;base64,${Buffer.from(out.outputFiles[0].text).toString('base64')}`);
const drawn = new Set();
for (const f of ['symbols/acts.json', 'symbols/motion.json', 'scene/caper.json', 'hold/parts.json'])
	Object.keys(JSON.parse(readFileSync(`static/assets/sprites/pixelHeist/${f}`, 'utf8')).frames).forEach((k) => drawn.add(k));
const bad = [];
for (const [name, act] of Object.entries(m.FRAME_ACTS)) {
	for (const [key, w, h, ax, ay, lift] of act.rows) {
		if (!drawn.has(key)) bad.push(`${name}: ${key} is not in the sheet`);
		if (![w, h, ax, ay, lift].every(Number.isFinite) || w <= 0 || h <= 0) bad.push(`${name}: bad row ${key}`);
	}
}
// every symbol has its win, stop, Turbo stop and idle; each is really drawn (few repeats) and over in time
for (const name of [...m.OBJECTS, 'W', ...m.VAULTS]) {
	for (const [id, least] of [[name, 24], [`${name}_land`, 24], [`${name}_land_fast`, 14], [`${name}_idle`, 14]]) {
		const act = m.FRAME_ACTS[id];
		if (!act) { bad.push(`${id}: missing`); continue; }
		const own = new Set(act.rows.map((row) => row[0])).size;
		if (own < least) bad.push(`${id}: ${own} drawings, at least ${least}`);
	}
	if (m.frameActMs(name) > m.HOLD_MS) bad.push(`${name}: clipped win`);
	// back on its card when the board says it is (LAND_DOWN_MS): no act still leaves the cell after that
	const land = m.FRAME_ACTS[`${name}_land`];
	land.rows.forEach((row, i) => {
		if (i * land.stepMs > m.LAND_DOWN_MS + 70 && row[5] > 6) bad.push(`${name}: ${row[5]} off its card at ${Math.round(i * land.stepMs)} ms`);
	});
	if (name.startsWith('V') && m.lockInPlace(name).some((key) => /k[123]$/.test(key))) bad.push(name + ': moving price plate');
	for (const phase of ['win', 'land']) {
		for (let t = 0; t < 1400; t += 16)
			for (const [x, y, color, alpha] of m.bitsAt(name, phase, t))
				if (!Number.isInteger(x) || !Number.isInteger(y) || !Number.isFinite(color) || !(alpha > 0)) bad.push(`${name} ${phase}: bad bit at ${t}`);
		for (const blast of m.blastsOf(name, phase)) if (!m.CAPER_FX[blast.name]) bad.push(`${name} ${phase}: no effect ${blast.name}`);
	}
}
for (const [name, { frames }] of Object.entries(m.CAPER_FX))
	for (let i = 0; i < frames; i++) if (!drawn.has(`phCf_${name}${i}`)) bad.push(`effect ${name}: drawing ${i} missing`);
// the crew's strikes reach every cell of a group, soon
const board = Array.from({ length: 20 }, (_, i) => ({ x: 32 + 64 * (i % 5), y: 24 + 48 * Math.floor(i / 5) }));
for (const hero of ['hacker', 'locksmith', 'demolition'])
	for (const n of [2, 3, 7, 19]) {
		const legs = m.planLegs(hero, board[0], board.slice(1, n + 1));
		if (legs.length !== n || new Set(legs.map(({ to }) => `${to.x},${to.y}`)).size !== n) bad.push(`${hero}: cells missed in a group of ${n + 1}`);
		if (legs.some(({ leave, arrive }) => !(arrive > leave) || arrive > 560)) bad.push(`${hero}: a group of ${n + 1} takes too long`);
	}
const slots = Array.from({ length: 20 }, (_, i) => m.idleSlot(Math.floor(i/4), i%4 + 1));
if (new Set(slots).size !== 20) bad.push('idle slot collision');
for (let t = 0; t < 13000; t += 10) {
	const live = slots.filter(slot => m.symbolIdleFrame('W', t, slot).actT >= 0);
	if (live.length > 2 || !live.length) { bad.push('idle concurrency at ' + t); break; }
}
// the idles: at most a quarter of the time moving, still at the shared clock's wrap (520 s)
for (const n of [...m.OBJECTS, 'W', ...m.VAULTS]) {
	let moving = 0;
	for (let t = 0; t < 520000; t += 50) if (m.symbolIdleFrame(n, t, 0).actT >= 0) moving++;
	if (moving / 10400 > 0.25) bad.push(`${n}: idles ${((moving / 10400) * 100).toFixed(0)} % of the time`);
	if (m.symbolIdleFrame(n, 0, 1).actT !== m.symbolIdleFrame(n, 520000, 1).actT && Math.abs(m.symbolIdleFrame(n, 0, 1).actT - m.symbolIdleFrame(n, 520000, 1).actT) > 1) bad.push(`${n}: idle jumps at the clock's wrap`);
}
// the crew: at least 12 drawings in every act sheet
const dir = 'static/assets/sprites/pixelHeist/cast';
for (const f of readdirSync(dir).filter((f) => f.endsWith('.json') && !/_low|blink/.test(f))) {
	const n = Object.keys(JSON.parse(readFileSync(`${dir}/${f}`, 'utf8')).frames).length;
	if (n < 12) bad.push(`${f}: ${n} drawings`);
}
for (const [hero, code] of Object.entries({hacker:'hk', locksmith:'ls', demolition:'dm'})) {
	for (const {clip, table} of [...m.INSPECTIONS[hero], {clip:'watch', table:m.WATCH_LOOPS[hero]}]) {
		const count = Object.keys(JSON.parse(readFileSync(dir + '/' + code + '_' + clip + '.json', 'utf8')).frames).length;
		const { sequence, holds } = table;
		if (sequence.length !== holds.length || holds.some(n => !Number.isInteger(n) || n < 1)
			|| sequence.some((n,i) => n < 0 || n >= count || Math.abs(n - sequence[(i+1)%sequence.length]) > 1))
			bad.push(hero + ' ' + clip + ': broken hold or seam');
		if (table !== m.WATCH_LOOPS[hero] && (sequence[0] !== 0 || sequence.at(-1) !== 0))
			bad.push(hero + ' ' + clip + ': did not return to rest');
	}
}
// End a loop on every possible pose, including interrupted spin starts.
for (const start of m.CREW_WATCH.enter.sequence) {
	const {sequence,holds} = m.watchExit(start);
	if(sequence[0]!==start || sequence.at(-1)!==0 || holds.length!==sequence.length
		|| sequence.some((n,i)=>n!==start-i)) bad.push('watch exit jump at '+start);
}
for (const hero of Object.keys(m.WIND)) {
	const from={x:-62,y:84}, to={x:288,y:24};
	for (const speed of [1,2]) {
		const pen = (x,y,w,h,c,alpha=1) => {
			if(!Number.isFinite(x+y+w+h+c+alpha) || w<=0 || h<=0 || alpha<0 || alpha>1)
				bad.push(hero+' invalid pixel geometry');
		};
		for(let f=0; f<=24; f+=speed){
			m.sight(pen,hero,to,f/24,true);
			m.throwTool(pen, hero, from, to, f / 24);
			m.muzzle(pen, hero, from, to, f / 24);
			m.keyHome(pen, from, to, f / 24);
			for (const leg of m.planLegs(hero, board[7], board.slice(8, 14))) {
				m.link(pen, hero, leg, f * 40);
				m.mark(pen, hero, leg.to, f * 24, leg.seed);
			}
			m.banknote(pen,from,to,f/12,f%4);
		}
	}
}
const {in: shut, hold, out: opening} = m.TRANSITION_MS;
for (let ms = shut; ms <= shut + hold; ms++)
	if (m.liftFrame(ms).gap !== 0) { bad.push('lift gap at swap'); break; }
if (!m.liftFrame(shut + hold).unlocked || m.liftFrame(shut + hold + opening).gap !== 1) bad.push('lift never opened');
const react = m.makeGuardReaction();
const watch = {kind:'watch',seq:1};
const stages = [react(0,5,false,watch), react(.51,2,false,watch), react(.6,1,true,watch), react(1.32,0,false,watch), react(2,0,false,watch)];
if(stages[0]!==20 || !(stages[1]>=28 && stages[1]<=31) || stages[2]!==32 || stages[3]!==37 || stages[4]!==undefined) bad.push('guard reaction timing');
{
	// every expression is seen: the pastimes when left alone, the moods on their cues, and the reels always take him back
	const alone = m.makeGuardReaction(), seen = new Set();
	for (let t = 0; t < 45; t += 0.05) { const n = alone(t, 0, false, watch); if (n !== undefined) seen.add(n); }
	for (const [cue, act] of [['collect', 'angry'], ['key', 'panic'], ['winBig', 'panic'], ['sigh', 'relief']]) {
		const r = m.makeGuardReaction(), mine = new Set();
		for (let t = 0; t < 3; t += 0.05) { const n = r(t, 0, false, { kind: cue, seq: 1 }); mine.add(n); seen.add(n); }
		if (![...m.GUARD_ACTS[act].holds.keys()].every((i) => mine.has(m.GUARD_ACTS[act].first + i))) bad.push(`guard: ${cue} does not play ${act} through`);
		const back = r(3.05, 5, false, { kind: cue, seq: 1 });
		if (!(back >= 20 && back < 32)) bad.push(`guard: ${cue} keeps him from the reels`);
	}
	for (let n = m.GUARD_FIRST; n < m.GUARD_COUNT; n++) if (!seen.has(n)) bad.push('guard expression never shown: ' + n);
}
const attack = {kind:'collect',seq:2};
if (react(3,0,false,attack,3.45)!==20 || react(3.4,0,false,attack,3.45)>31
	|| react(3.45,0,false,attack,3.45)!==32) bad.push('guard missed the launch');
// Include the mount and all pan poses when checking the cropped lobby.
const camera = JSON.parse(readFileSync('static/assets/sprites/pixelHeist/scene/camera.json','utf8'));
for (const [width,height,left,logoWidth] of [[1024,768,256,128],[1280,600,336,128],[1280,720,345,128],
	[1680,720,422,128],[1920,820,499,256],[1920,1080,518,256],[1600,450,540,128]]) {
	const f=m.sceneFit({width,height},{right:width-left+80,top:0});
	const logo={x:8+logoWidth/2,y:36+logoWidth*17/64,width:logoWidth,height:logoWidth*17/32};
	const mount=m.lobbyCameraPlacement(f,left,logo);
	const x=f.x+mount.x*f.sx, y=f.y+mount.y*f.sy;
	for(const {sourceSize} of Object.values(camera.frames)) {
		if (y < 9*f.sy || mount.scale<=0 || x+sourceSize.w*f.sx*mount.scale>left ||
			(x < logoWidth+8 && y < 36+logo.height)) bad.push('camera clipped at '+width+'x'+height);
	}
}
// The guard must reach the floor before the door moves even in Turbo.
const guard = JSON.parse(readFileSync('static/assets/sprites/pixelHeist/scene/guard.json','utf8'));
const drawings = guard.animations.guard;
if (new Set(drawings.map(k=>JSON.stringify(guard.frames[k]?.frame))).size !== m.GUARD_COUNT) bad.push('overlapping guard cels');
if (drawings.length !== m.GUARD_COUNT || m.GUARD_BEAM.length !== m.GUARD_COUNT - m.GUARD_FIRST || drawings.some(key=>!guard.frames[key])) bad.push('guard sheet incomplete');
for (const speed of [1, m.BREACH.turbo]) {
	const seen = new Set();
	for (let t=0;t<m.BREACH.open;t+=speed*1000/60) seen.add(m.guardFrame(0,t));
	for (let i=5;i<20;i++) if(!seen.has(i)) bad.push('guard skipped drawing '+i+' at '+speed);
	if (m.guardFrame(0,m.BREACH.open)!==19 || m.BREACH.thud>=m.BREACH.open) bad.push('door before fall');
}
for (const [width,height,right,top] of [[1280,720,1037,126],[1440,900,1124,254],[1024,768,850,276],[390,844,368,281],[360,640,353,168]]) {
	const f=m.sceneFit({width,height},{right,top});
	// The inner light alone has to cover every corner before the swap.
	const radius=m.flareRadius(0.95,Math.hypot(width,height));
	for (const y of [0,height]) {
		const dy=y-f.y-(f.shift+(f.door.y+f.door.bottom)/2)*f.sy;
		const cx=f.x+f.door.x*f.sx;
		if(m.facetSpan(dy/radius)*radius < Math.max(cx,width-cx)) bad.push('diamond gap '+width);
	}
	const left=f.x+(f.guardX-40)*f.sx, end=f.x+(f.guardX+36)*f.sx;
	const feet=f.y+(f.shift+f.foot+2)*f.sy;
	if (left<(f.portrait?0:right) || end>width || feet>(f.portrait?top:height)) bad.push('guard clipped at '+width);
}
for(const [hero,tools] of Object.entries(m.WIND)) for(const [clip,path] of Object.entries(tools)) {
	const frame=m.crewRelease(hero,clip);
	const table=m.actionTable(hero,clip), base=m.CREW_ONCE[clip];
	if(m.framesTo(table,frame)!==m.framesTo(base,frame) || m.tableFrames(table)!==m.tableFrames(base)
		|| table.holds[frame]<8) bad.push(hero+' '+clip+' changed the launch beat or lost the hold');
	if(!m.CREW_ONCE[clip].holds[frame] || path.length < 4 || path.length>frame+1 || path.some(([x,y])=>!Number.isFinite(x+y)||Math.abs(x)>75||y>0||y< -160)) bad.push(hero+' '+clip+' invalid release');
}
if (bad.length) {
	console.error('FAIL:\n  - ' + bad.join('\n  - '));
	process.exit(1);
}
console.log(`OK: ${Object.keys(m.FRAME_ACTS).length} symbol acts, idle slots, crew poses and releases, skill geometry, ${m.GUARD_COUNT} guard cels, diamond and lift timing`);
