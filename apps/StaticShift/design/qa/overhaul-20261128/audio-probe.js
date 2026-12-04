(() => {
 const NativeAudio=window.Audio;
 const ctx=new AudioContext();const analyser=ctx.createAnalyser();analyser.fftSize=2048;analyser.connect(ctx.destination);
 const q=window.__audioProbe={ctx,analyser,elements:[],samples:[]};
 function AudioProbe(...args) {const a=new NativeAudio(...args);q.elements.push(a);ctx.createMediaElementSource(a).connect(analyser);return a;}
 AudioProbe.prototype=NativeAudio.prototype;Object.setPrototypeOf(AudioProbe,NativeAudio);window.Audio=AudioProbe;
 const bytes=new Float32Array(analyser.fftSize);
 setInterval(()=>{analyser.getFloatTimeDomainData(bytes);q.samples.push({t:performance.now(),rms:Math.sqrt(bytes.reduce((sum,x)=>sum+x*x,0)/bytes.length)});if(q.samples.length>2000)q.samples.shift();},50);
 addEventListener('pointerdown',()=>ctx.resume(),{once:true});
})();
