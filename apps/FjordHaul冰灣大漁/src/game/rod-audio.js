const rodSounds=['float-dip','line-pull','ice-crack'];
const files=[
  ...rodSounds,
  'bobber-plop-a','bobber-plop-b','water-slap','tail-return','reel-catch-a','reel-catch-b',
  'reel-stop-a','reel-stop-b','fish-credit-a','fish-credit-b','catch-post','ice-settle','harbor-laps',
  'tally-a','tally-b','award-big','award-mega','award-max','award-lock',
  'ui-press','dock-enter','ui-credit',
  'award-launch','award-post',
];
const shortTails={'float-dip':.23,'line-pull':.24};
const attackOffsets={'float-dip':.001,'line-pull':.015};
const quickTails={
  'bobber-plop-a':.085,'bobber-plop-b':.095,'water-slap':.126,'tail-return':.093,
  'reel-stop-a':.043,'reel-stop-b':.043,'fish-credit-a':.064,'fish-credit-b':.064,'catch-post':.15,'ice-settle':.107,
  'award-big':.22,'award-mega':.35,'award-max':.62,'award-lock':.23,
  'ui-credit':.078,
  'award-launch':.132,'award-post':.265,
};
const harborLevel=.112;
const foreground=new Set(['ice-crack','ice-settle','catch-post','water-slap','award-big','award-mega','award-max','award-post']);

export function createGameAudio(directory) {
  const assets=files.map(async name=>{
    try {
      const response=await fetch(`${directory}/${name}.wav`);
      if (response.ok) return [name,await response.arrayBuffer()];
    } catch { /* The game can run without sound. */ }
    return null;
  });
  const buffers=new Map();
  const decoding=new Map();
  let context, master, harbor, seaGain, muted=false, closed=false, dockVisible=true;

  function unlock(need=[]) {
    if (muted || closed || !globalThis.AudioContext) return;
    if (!context) {
      context=new AudioContext();
      master=context.createGain();
      master.gain.value=.82;
      master.connect(context.destination);
      for (const [index,asset] of assets.entries()) decoding.set(files[index],asset.then(async entry=>{
        if (entry && !closed) {
          const [name,bytes]=entry;
          buffers.set(name,await context.decodeAudioData(bytes));
        }
      }).catch(()=>{}));
    }
    return Promise.all([context.resume().catch(()=>{}),...need.map(name=>decoding.get(name))]);
  }

  async function startHarbor() {
    await decoding.get('harbor-laps');
    const buffer=buffers.get('harbor-laps');
    if (!buffer || harbor || closed) return;
    harbor=context.createBufferSource();
    harbor.buffer=buffer;
    harbor.loop=true;
    seaGain=context.createGain();
    seaGain.gain.value=0;
    harbor.connect(seaGain);
    seaGain.connect(master);
    harbor.start();
    seaGain.gain.setTargetAtTime(dockVisible?harborLevel:0,context.currentTime,.42);
  }

  function play(name, volume=1, speed=1, pitch=1, color) {
    const buffer=buffers.get(name);
    if (muted || !buffer || context?.state!=='running') return;
    const source=context.createBufferSource();
    const gain=context.createGain();
    const now=context.currentTime;
    if (seaGain && dockVisible && foreground.has(name)) {
      seaGain.gain.cancelScheduledValues(now);
      seaGain.gain.setTargetAtTime(harborLevel*.52,now,.032);
      seaGain.gain.setTargetAtTime(harborLevel,now+.15,.24);
    }
    source.buffer=buffer;
    source.playbackRate.value=pitch*(speed>1 && rodSounds.includes(name)?1.16:1);
    gain.gain.value=volume*(speed>1?.72:1);
    const filter=color?context.createBiquadFilter():null;
    if (filter) {
      filter.type=color.type;
      filter.frequency.value=color.hz;
      source.connect(filter);
      filter.connect(gain);
    } else source.connect(gain);
    gain.connect(master);
    const attack=attackOffsets[name] ?? 0;
    source.start(now,attack);
    const standardTail=speed>1?(quickTails[name] ?? .17):shortTails[name];
    const cutoff=color?.tail ? Math.min(standardTail ?? Infinity,color.tail) : standardTail;
    if (cutoff && cutoff<(buffer.duration-attack)/source.playbackRate.value) {
      const tail=cutoff;
      gain.gain.setValueAtTime(gain.gain.value,now+tail*.55);
      gain.gain.linearRampToValueAtTime(0,now+tail);
      source.stop(now+tail);
    }
    source.onended=()=>{source.disconnect();filter?.disconnect();gain.disconnect();};
  }

  return {
    unlock,play,startHarbor,
    setDockVisible(value) {
      dockVisible=value;
      if (!seaGain) return;
      const now=context.currentTime;
      seaGain.gain.cancelScheduledValues(now);
      seaGain.gain.setTargetAtTime(value?harborLevel:0,now,.18);
    },
    setMuted(value) {
      muted=value;
      if (master) master.gain.setTargetAtTime(muted?0:.82,context.currentTime,.02);
      if (!muted) unlock();
    },
    close() {
      closed=true;
      harbor?.stop();
      if (context) void context.close().catch(()=>{});
    },
  };
}
