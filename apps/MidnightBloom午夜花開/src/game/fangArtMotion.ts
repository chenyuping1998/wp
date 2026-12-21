export type FangMeshKind = 'bat' | 'bell' | 'garlic' | 'goblet';
const smooth = (x: number) => { x = Math.max(0, Math.min(1, x)); return x * x * (3 - 2 * x); };
const turn = (u: number, v: number, x: number, y: number, a: number, w: number): [number, number] => {
 const dx=u-x,dy=v-y,c=Math.cos(a),s=Math.sin(a);
 return [u+(dx*c-dy*s-dx)*w,v+(dx*s+dy*c-dy)*w];
};
// Normalized atlas coordinates: parts act about their painted joints. This is
// shared by background bats and the matching pay symbol, never a whole-tile pulse.
export function fangArtVertex(kind: FangMeshKind,u: number,v: number,time: number,amount=1): [number,number] {
 let x=u,y=v;
 if(kind==='bat') {
  const wing=Math.sin(time*9)*.09*amount;
  const left=smooth((.43-u)/.18)*smooth((v-.30)/.16);
  const right=smooth((u-.57)/.18)*smooth((v-.36)/.055);
  const l=turn(u,v,.36,.505,wing,left),r=turn(u,v,.64,.505,-wing,right);
  x+=(l[0]-u)+(r[0]-u);y+=(l[1]-v)+(r[1]-v);
  const ears=smooth((.43-v)/.08)*smooth((u-.25)/.07)*smooth((.75-u)/.07);
  x+=Math.sin(time*5.3)*.007*ears*amount;
 } else if(kind==='bell') {
  const clapper=smooth((v-.77)/.07)*Math.exp(-(((u-.5)/.16)**2));
  [x,y]=turn(u,v,.5,.77,Math.sin(time*2.4-.55)*.12*amount,clapper);
 } else if(kind==='garlic') {
  const sprout=smooth((.42-v)/.22);
  [x,y]=turn(u,v,.5,.4,Math.sin(time*8-.5)*.13*amount,sprout);
  const cheek=Math.exp(-(((u-.5)/.28)**2+((v-.58)/.24)**2));
  x+=Math.sin(time*6)*.012*cheek*amount;
 } else if(kind==='goblet') {
  const umbrella=smooth((.31-v)/.16)*smooth((u-.49)/.20);
  [x,y]=turn(u,v,.65,.29,Math.sin(time*8-.6)*.11*amount,umbrella);
  const straw=smooth((.39-u)/.18)*smooth((.32-v)/.16);
  const s=turn(u,v,.33,.29,-Math.sin(time*8-.9)*.12*amount,straw);x+=s[0]-u;y+=s[1]-v;
  const liquid=Math.exp(-(((u-.49)/.23)**2+((v-.29)/.035)**2));
  y+=Math.sin(time*7+u*8)*.009*liquid*amount;
 }
 return [x,y];
}
