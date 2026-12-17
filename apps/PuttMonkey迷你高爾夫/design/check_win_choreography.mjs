import assert from 'node:assert/strict';
import fs from 'node:fs';
import { register } from 'node:module';
register('data:text/javascript,'+encodeURIComponent(`export async function resolve(s,c,next){try{return await next(s,c)}catch(e){if(s.startsWith('.')&&!s.endsWith('.ts'))return next(s+'.ts',c);throw e}}`));
const { createWinPlan, runWinPlan, winViewAt, cellKey } = await import('../src/game/winChoreography.ts');
const { wayConnections } = await import('../src/game/drawWayPerformance.ts');
const { MESH_WINS } = await import('../src/game/meshWin/index.ts');
const { buildRig } = await import('../src/game/meshWin/meshRig.ts');
const options = {reels:5,rows:4};
const sample=JSON.parse(fs.readFileSync(new URL('./win-performance-sample.json',import.meta.url)));
for(const award of sample.wins){
	const rows=new Map();
	for(const p of award.positions){assert.ok([award.symbol,'W'].includes(sample.board[p.reel][p.row-1]));rows.set(p.reel,(rows.get(p.reel)??0)+1);}
	assert.equal([...rows.values()].reduce((a,b)=>a*b,1),award.ways);
}
assert.equal(createWinPlan(sample.wins,options).total,sample.amount);
const cell = (reel,row=1)=>({reel,row});
const award=(symbol,win,positions)=>({symbol,win,positions,kind:5,ways:2,symbolCount:positions.length});
const wins=[award('H2',800,[cell(0),cell(1),cell(1,2),cell(2),cell(3),cell(4)]),award('H1',1200,[cell(0,2),cell(1),cell(2,2),cell(3,2),cell(4,2)]),award('L1',240,[cell(0,3),cell(1),cell(2,3),cell(3,3),cell(4,3)])];
assert.equal(createWinPlan([],options).duration,0);
assert.equal(createWinPlan([award('H1',100,[cell(-1),cell(5),cell(0,0)])],options).groups.length,0);
// A Wild and a regular symbol can have different lead-ins on a paying reel.
const mixed = createWinPlan(wins, {
	...options, actor: (cell, symbol) => ({ symbol, durationMs: 1500, hitMs: cell.row === 2 ? 740 : 333 }),
});
for (const group of mixed.groups) {
	for (const act of group.acts) {
		assert.ok(act.start >= group.focus);
		assert.equal(act.hit, group.acts.find(first => first.cell.reel === act.cell.reel).hit);
	}
	assert.equal(group.score, Math.max(...group.acts.map(act => act.hit)));
}
let checked=0;
for(const pace of [{speed:1},{speed:1.6,fast:true},{speed:3,turbo:true}]){
	const plan=createWinPlan(wins,{...options,...pace});
	assert.deepEqual(plan.groups.map(g=>g.award.symbol),['H1','H2','L1']);
	assert.equal(plan.total,2240);
	for(const [i,g]of plan.groups.entries()){
		assert.equal(new Set(g.acts.map(a=>cellKey(a.cell))).size,g.acts.length);
		for(const a of g.acts){assert.ok(a.start<a.hit&&a.hit<a.end&&a.end<g.release);assert.ok(Math.abs((a.end-a.start)*g.rate-1720)<1e-6);}
		const subdivision=125/(pace.fast||pace.turbo?2:1);
		for(const a of g.acts)assert.ok(Math.abs(a.hit/subdivision-Math.round(a.hit/subdivision))<1e-7,'primary action must land on the music grid');
		assert.equal(g.score,Math.max(...g.acts.map(a=>a.hit)));
		assert.equal(winViewAt(plan,g.score).amount,g.award.win);
		assert.ok(g.counted<g.release&&g.release<g.end);
		if(i)assert.ok(g.focus>plan.groups[i-1].end);
		if(i)assert.equal(winViewAt(plan,(g.focus+plan.groups[i-1].end)/2).alpha,0,'handoff must not flash an unrelated score plate');
		assert.equal(winViewAt(plan,g.score-1).amount,0);
		assert.equal(winViewAt(plan,g.counted+1).amount,g.award.win);
		for(const edge of wayConnections(g)){assert.ok(g.acts.includes(edge.from)&&g.acts.includes(edge.to));assert.equal(edge.to.cell.reel,edge.from.cell.reel+1);}
	}
	assert.equal(winViewAt(plan,plan.summary+1).amount,2240);
	let clock=0;const dispatched=[];
	assert.equal(await runWinPlan(plan,{now:()=>clock,wait:async ms=>{clock+=ms},active:()=>true,emit:cue=>dispatched.push(cue)}),true);
	assert.equal(dispatched.length,plan.cues.length);
	assert.ok(Math.abs(clock-plan.duration)<1e-6);
	clock=0;const cancelled=[];const stopAt=plan.groups[0].trace;
	assert.equal(await runWinPlan(plan,{now:()=>clock,wait:async ms=>{clock+=ms},active:()=>clock<stopAt,emit:cue=>cancelled.push(cue)}),false);
	assert.ok(cancelled.every(c=>c.at<stopAt));
	clock=0;let waits=0,shifted=0;const late=[];
	await runWinPlan(plan,{now:()=>clock,wait:async ms=>{clock+=ms+(++waits===4?1500:0)},shift:ms=>shifted+=ms,active:()=>true,emit:cue=>late.push({cue,time:clock})});
	assert.equal(shifted,1500);assert.ok(Math.abs(clock-plan.duration-1500)<1e-6);
	for(const g of plan.groups){const lastStart=Math.max(...late.filter(x=>x.cue.type==='act'&&x.cue.group===g.index).map(x=>x.time));const next=late.find(x=>x.cue.type==='focus'&&x.cue.group===g.index+1)?.time??clock;assert.ok(next-lastStart>=1720/g.rate);}
	checked++;
}
const primary={H1:650,H2:460,H3:410,H4:350,W:510,S:450,L1:680,L2:680,L3:680,L4:680,L5:680};
for(const [name,spec]of Object.entries(MESH_WINS)){
	assert.ok(Math.abs(spec.effectTime(spec.hitMs)-primary[name])<1e-6,`${name}: primary synchronization`);
	let previous=-1;
	for(let t=0;t<=spec.durationMs;t++){const source=spec.effectTime(t);assert.ok(source>=previous-1e-8);previous=source;}
	for(const knot of [180,660,1180]){
		const v0=(spec.effectTime(knot)-spec.effectTime(knot-.01))/.01;
		const v1=(spec.effectTime(knot+.01)-spec.effectTime(knot))/.01;
		assert.ok(Math.abs(v1-v0)<.001,`${name}: continuous phase velocity`);
	}
	const rig=buildRig(spec.rig),end=spec.pose(rig,spec.durationMs);
	assert.ok(Math.abs(end.rigid.dx)<1e-6&&Math.abs(end.rigid.dy)<1e-6&&Math.abs(end.rigid.rot)<1e-6);
}
// The real checked-in books must preserve every award and all participating cells.
const books=JSON.parse(fs.readFileSync(new URL('./qa_replay_books.json',import.meta.url)));
let bookWins=0;
for(const pool of Object.values(books))for(const book of pool)for(const event of book.events)if(event.type==='winInfo'){
	const input=event.wins.map(w=>({symbol:w.symbol,kind:w.kind,ways:w.meta.ways,win:w.win,positions:w.positions,symbolCount:w.positions.length}));
	const plan=createWinPlan(input,options);
	assert.equal(plan.total,input.reduce((s,w)=>s+w.win,0));assert.equal(plan.groups.length,input.length);bookWins++;
}
console.log(`PASS: ${checked} pace modes; sequential awards/shared Wild; score timing; complete recovery; cancellation; throttled timers; ${Object.keys(primary).length} retimed actors; ${bookWins} real book win events`);
