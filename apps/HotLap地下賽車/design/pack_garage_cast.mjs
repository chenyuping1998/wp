// Repack the two painted game atlases onto the approved Spine UVs and silhouettes.
// Run from the game folder with FFMPEG set to an ffmpeg binary with libwebp.
import fs from 'node:fs';
import {execFileSync} from 'node:child_process';
const root = '../../../proposals/HotLap地下賽車/cels';
const width=1024, height=2048, total=width*height;
const run = (args,input) => execFileSync(process.env.FFMPEG || 'ffmpeg',
	['-v','error','-y',...args],{input,maxBuffer:16*1024*1024});
const read = file => run(['-i',file,'-vf','scale=1024:2048:flags=lanczos','-pix_fmt','rgba','-f','rawvideo','-']);
for(const id of ['roxy','jade']) {
	const base='static/assets/spines/hostess/'+id+'Hostess/'+id+'Hostess';
	const original=root+'/HL-'+id+'-ink-atlas.png';
	if (!fs.existsSync(original)) fs.copyFileSync(base+'.png',original);
	const ink=read(original), paint=read(root+'/HL-'+id+'-garage-atlas.png');
	const output=Buffer.alloc(total*4);
	const owner=new Int32Array(total).fill(-1), queue=new Int32Array(total);
	// Bleed colour from inside each UV island only. The skeleton still uses its
	// old coverage at joints, including the overlaps under the sleeves and hair.
	for (const m of fs.readFileSync(base+'.atlas','utf8').matchAll(/bounds:(\d+),(\d+),(\d+),(\d+)/g)) {
		const [x,y,w,h]=m.slice(1).map(Number);
		let tail=0;
		for(let j=y;j<y+h;j++) for(let i=x;i<x+w;i++){
			const k=j*width+i;
			if(paint[k*4+3]>185 && ink[k*4+3]>16) queue[tail++]=owner[k]=k;
		}
		if(!tail) throw Error('Missing region '+m[0]);
		for(let q=0;q<tail;q++){
			const k=queue[q], i=k%width,j=Math.floor(k/width);
			for(const next of [i>x?k-1:-1,i<x+w-1?k+1:-1,j>y?k-width:-1,j<y+h-1?k+width:-1]){
				if(next<0 || owner[next]!==-1)continue;
				owner[next]=owner[k];queue[tail++]=next;
			}
			const a=ink[k*4+3];
			if(a) {
				paint.copy(output,4*k,4*owner[k],4*owner[k]+3);
				output[4*k+3]=a;
			}
		}
	}
	const raw=['-f','rawvideo','-pixel_format','rgba','-video_size','1024x2048','-i','-','-frames:v','1'];
	run([...raw,base+'.png'],output);
	run([...raw,'-vf','scale=512:1024:flags=lanczos','-c:v','libwebp','-quality','93',base+'@0.5x.webp'],output);
}
