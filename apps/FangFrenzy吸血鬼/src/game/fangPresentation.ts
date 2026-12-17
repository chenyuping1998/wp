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
		const r = Math.min(radius, incoming * .4, outgoing * .4);
		// A growing line can momentarily end on the preceding contact.
		if (r < .01) continue;
		const start = { x: b.x + (a.x - b.x) * r / incoming, y: b.y + (a.y - b.y) * r / incoming };
		const end = { x: b.x + (c.x - b.x) * r / outgoing, y: b.y + (c.y - b.y) * r / outgoing };
		for (let j = 0; j <= 4; j++) {
			const t = j / 4, u = 1 - t;
			rounded.push({
				x: u * u * start.x + 2 * u * t * b.x + t * t * end.x,
				y: u * u * start.y + 2 * u * t * b.y + t * t * end.y,
			});
		}
	}
	rounded.push(points[points.length - 1]);
	return rounded;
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
