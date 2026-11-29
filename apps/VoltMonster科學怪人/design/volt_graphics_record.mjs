/** Records the real Pixi drawing commands for offline visual QA. */
export function graphicsRecorder(){return{
 commands:[],shape:null,
 clear(){this.commands=[];this.shape=null;return this;},
 poly(points,closed=true){this.shape={kind:'poly',points,closed};return this;},
 rect(x,y,w,h){this.shape={kind:'rect',x,y,w,h};return this;},
 roundRect(x,y,w,h,r){this.shape={kind:'roundRect',x,y,w,h,r};return this;},
 circle(x,y,r){this.shape={kind:'circle',x,y,r};return this;},
 fill(style){this.commands.push({...this.shape,...style,paint:'fill'});return this;},
 stroke(style){this.commands.push({...this.shape,...style,paint:'stroke'});return this;},
};}
