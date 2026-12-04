/** Painted low-symbol accessory performances, sampled by the build guard too. */
export const LOW_PARTS: Record<string, readonly string[]> = {
 l1_a:['body','bottle','extrusion'],l2_k:['body','bottle','extrusion'],
 l3_q:['body','spear'],l4_j:['body','fork'],l5_10:['body','one'],
};
export const accessoryPose=(name:string,part:string,t:number,w:number,h:number)=>{
 const clamp=(v:number)=>Math.max(0,Math.min(1,v));
 const pulse=(a:number,b:number)=>Math.sin(clamp((t-a)/(b-a))*Math.PI);
 let dx=0,dy=0,rotation=0,sx=1,sy=1;
 if(t<=0||t>=1200)return {dx,dy,rotation,sx,sy};
 if(name==='l1_a'&&part==='bottle'){dy=-h*.075*pulse(140,940);rotation=-.22*pulse(180,980);}
 if(name==='l1_a'&&part==='extrusion')sx=1+.09*pulse(250,1000);
 if(name==='l2_k'&&part==='bottle'){dx=w*.045*pulse(160,960);rotation=.17*Math.sin(clamp((t-160)/800)*Math.PI*4)*pulse(160,960);}
 if(name==='l2_k'&&part==='extrusion')dy=h*.025*pulse(200,1000);
 if(name==='l3_q'&&part==='spear'){dx=w*.065*pulse(160,1020);dy=-h*.05*pulse(160,1020);rotation=-.16*pulse(210,1070);}
 if(name==='l4_j'&&part==='fork'){dy=-h*.08*pulse(140,1000);rotation=.2*Math.sin(clamp((t-200)/800)*Math.PI*2)*pulse(200,1000);}
 if(name==='l5_10'&&part==='one'){dx=-w*.065*pulse(170,1030);rotation=-.1*pulse(170,1030);sy=1+.08*pulse(250,1000);}
 return {dx,dy,rotation,sx,sy};
};
