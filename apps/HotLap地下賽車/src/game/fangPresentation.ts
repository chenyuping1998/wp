const easeCape=(t:number)=>{const p=Math.max(0,Math.min(1,t));return p*p*p*(p*(p*6-15)+10);};
export type TrailPoint={x:number;y:number};
export type PayingCell={reel:number;row:number};
export const clampUnit=(v:number)=>Math.max(0,Math.min(1,v));
export function roundPayline(points: TrailPoint[], radius: number): TrailPoint[] {
	if (points.length < 3) return points;
	const rounded = [points[0]];
	for (let i = 1; i < points.length - 1; i++) {
		const a = points[i - 1], b = points[i], c = points[i + 1];
		const incoming = Math.hypot(b.x - a.x, b.y - a.y);
		const outgoing = Math.hypot(c.x - b.x, c.y - b.y);
		const r = Math.min(radius, incoming * .48, outgoing * .48);
		// At either end of the road morph preserve the vertex, even at
		// a zero radius. Dropping it cuts across entire paid rows.
		if (r < .01) {
			if (incoming > .001 && outgoing > .001) rounded.push(b);
			continue;
		}
		const start = { x: b.x + (a.x - b.x) * r / incoming, y: b.y + (a.y - b.y) * r / incoming };
		const end = { x: b.x + (c.x - b.x) * r / outgoing, y: b.y + (c.y - b.y) * r / outgoing };
		for (let j = 0; j <= 18; j++) {
			const t = j / 18, u = 1 - t;
			rounded.push({
				x: u * u * start.x + 2 * u * t * b.x + t * t * end.x,
				y: u * u * start.y + 2 * u * t * b.y + t * t * end.y,
			});
		}
	}
	rounded.push(points[points.length - 1]);
	return rounded;
}

// A time/distance table lets the car brake into a bend while the checkers
// remain spaced in physical distance. No per-frame integration or frame lag.
export const FLAG_SWEEP = .51;
export const FLAG_END = .715;
export function sprintDuration(points: TrailPoint[], cell: number) {
	let length = 0;
	for (let i=1; i<points.length; i++)
		length += Math.hypot(points[i].x-points[i-1].x,points[i].y-points[i-1].y);
	return Math.min(1.025,.46+.106*length/cell);
}
export function raceCourse(points: TrailPoint[], cell: number) {
	const path = roundPayline(points,cell*.61);
	const distance = path.slice(1).reduce((total,b,i) =>
		total+Math.hypot(b.x-path[i].x,b.y-path[i].y),0);
	const count = Math.max(2,Math.ceil(64*distance/cell));
	const step = distance/count;
	const samples = Array.from({length:count+1},(_,i) => pointOnTrail(path,i/count)!);
	const position = (d: number) => {
		const index = clampUnit(d/distance)*count;
		const i = Math.min(count-1,Math.floor(index)), t = index-i;
		const a = samples[i], b = samples[i+1];
		return {x:a.x+(b.x-a.x)*t, y:a.y+(b.y-a.y)*t};
	};
	const heading = (d:number, half:number) => {
		const a = position(d-half), b = position(d+half);
		return Math.atan2(b.y-a.y,b.x-a.x);
	};
	// Average steering across the wheelbase. A wider window controls the
	// amount of tyre slip, so it builds before the apex and releases after.
	const bend = (d:number) => {
		const before = heading(d-cell*.22,cell*.23);
		const after = heading(d+cell*.22,cell*.23);
		return Math.sin((after-before)*.84);
	};
	const times = [0];
	for (let i=1;i<=count;i++) {
		const d = (i-.5)*step;
		const brake = bend(d+cell*.06);
		times.push(times[i-1]+step*(1+.91*brake*brake+.76*Math.exp(-d/(cell*.49))));
	}
	function at(progress:number) {
		const time = times[count]*clampUnit(progress);
		let i=0, hi=count;
		while (hi-i>1) {
			const mid=(hi+i)>>1;
			if (times[mid]<time) i=mid;
			else hi=mid;
		}
		const d = step*(i+(time-times[i])/(times[i+1]-times[i]));
		const drift=bend(d), p=position(d);
		const yaw=heading(d,.29*cell);
		const slide=cell*.047*drift;
		return { d, drift, angle:yaw+.14*drift,
			x:p.x+Math.sin(yaw)*slide, y:p.y-Math.cos(yaw)*slide };
	}
	return {distance, position, heading, at};
}
// Only paid cells become a trail; never extend a three-of-a-kind into unpaid reels.
export function fangLinePoints(positions:PayingCell[],revealed:number,size:number,padding:number,rows:number):TrailPoint[]{
 const cells=new Map<number,PayingCell>();
 for(const p of positions)if(p.reel>=0&&p.reel<revealed&&p.row>=1&&p.row<=rows)cells.set(p.reel,p);
 return [...cells.values()].sort((a,b)=>a.reel-b.reel).map(p=>({x:size*(p.reel+padding),y:size*(p.row-.5+.28)}));
}
export function pointOnTrail(points:TrailPoint[],progress:number){
 if(!points.length)return null;if(points.length===1)return{...points[0],angle:0};
 const lengths=points.slice(1).map((p,i)=>Math.hypot(p.x-points[i].x,p.y-points[i].y));
 let remaining=lengths.reduce((a,b)=>a+b,0)*clampUnit(progress);
 for(let i=0;i<lengths.length;i++){
  if(remaining<=lengths[i]||i===lengths.length-1){const t=lengths[i]?Math.min(1,remaining/lengths[i]):0,a=points[i],b=points[i+1];return{x:a.x+(b.x-a.x)*t,y:a.y+(b.y-a.y)*t,angle:Math.atan2(b.y-a.y,b.x-a.x)};}
  remaining-=lengths[i];
 }
 return null;
}
export const fangWinHoldMs=(duration:number,speed:number,stagger:number)=>Math.max(220,duration/Math.max(1,speed)-stagger);
// Keep the whole viewport covered around the scene swap, including reduced motion.
export function fangTransitionPose(progress:number,width:number){
 const p=clampUnit(progress);
 return {
  edge:width*(p<.48?-.22+1.57*easeCape(p/.48):1.35),
  rear:width*(p<.56?-.35:-.35+1.7*easeCape((p-.56)/.44)),
  fade:Math.max(0,Math.min(1,p/.42,(1-p)/.42)),
 };
}
