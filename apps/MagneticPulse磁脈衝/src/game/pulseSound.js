const cueGain = Object.freeze({
 tension:.52, castCheer:.66,
 ignite:.82, open:.61, switch:.45, uiTap:.47, stakeTick:.50, spinEngage:.65, land:.43, charge:.64, coilCharge:.62, beamWarm:.64, beamCold:.66,
 hit:.56, double:.78, fly:.41, add:.67, multiply:.70,
 reelStop:.62, reelStopEnd:.71,
 clearWind:.46, clearFoley:.87, clearFoleyHeavy:.89, clearCrackEcho:.58, clearFoleyTail:.46,
 clearSeat:.70, clearSeatHeavy:.74, refill:.45,
 refillFoley:.63, refillFoleyAlt:.64, refillFoleySeat:.72, score:.75, transition:.65,
 winCountBed:.31, winCountLock:.71, irisLock:.55, startupDoorOpen:.62,
 winCore:.69, winLever:.59, winGyro:.64, winRotor:.61,
 winFuse:.58, winGear:.59, winClamp:.62, winCell:.60, winLeverLatch:.49, winCellArc:.49,
 awardRead:.65, awardTotal:.72,
 stinger_fg_intro:.78, stinger_fg_outro:.75,
 win_big:.80, win_super:.81, win_mega:.84, win_epic:.84, win_max:.88,
});

const tracks = ['bgm_main', 'bgm_freespin'];
// Measured pre-delay through the master DynamicsCompressorNode.
const compressorDelay = .006;
// Cues that repeat many times per spin get a small random detune so a column of landings
// or a row of hits does not sound like one sample machine-gunned.
const varied = new Set(['land', 'hit', 'fly']);

export class PulseSound {
 constructor(url) {
  this.url = url;
  this.buffers = new Map();
  this.ctx = null;
  this.music = null;
  this.requested = null;
  this.started = false;
  this.volume = { music: 0, effects: 0, duck: 1 };
 }

 prepare() {
  if (this.ctx) return;
  const AudioEngine = window.AudioContext || window.webkitAudioContext;
  if (!AudioEngine) return;
  const ctx = new AudioEngine({latencyHint:'interactive'});
  this.ctx = ctx;
  this.musicBus = ctx.createGain();
  this.effectsBus = ctx.createGain();
  this.compressor = ctx.createDynamicsCompressor();
  this.compressor.threshold.value = -13;
  this.compressor.ratio.value = 3.5;
  this.compressor.attack.value = .003;
  this.compressor.release.value = .10;
  this.compressor.connect(ctx.destination);
  this.musicBus.connect(this.compressor);
  this.effectsBus.connect(this.compressor);
  this.musicBus.gain.value = this.volume.music * this.volume.duck * .65;
  this.effectsBus.gain.value = this.volume.effects * .88;
  for (const name of [...Object.keys(cueGain), ...tracks]) this.buffer(name);
 }

 buffer(name) {
  const ctx = this.ctx;
  if (!this.buffers.has(name)) {
   const request = fetch(this.url + name + '.wav')
    .then(response => {
     if (!response.ok) throw new Error('HTTP ' + response.status);
     return response.arrayBuffer();
    })
    .then(data => this.ctx === ctx ? ctx.decodeAudioData(data) : null)
    .catch(error => {
     if (this.ctx === ctx) console.warn('Magnetic Pulse audio unavailable', name, error);
     return null;
    });
   this.buffers.set(name, request);
  }
  return this.buffers.get(name);
 }

 unlock() {
  this.prepare();
  const ctx = this.ctx;
  if (!ctx) return;
  this.started = true;
  if (ctx.state === 'suspended') void ctx.resume().catch(() => {});
  if (this.requested) void this.setTrack(this.requested);
 }

 setVolumes(music, effects, duck) {
  const attack = duck < this.volume.duck ? .045 : .16;
  this.volume = {music, effects, duck};
  if (!this.ctx) return;
  const time = this.ctx.currentTime;
  this.musicBus.gain.setTargetAtTime(music * duck * .65, time, attack);
  this.effectsBus.gain.setTargetAtTime(effects * .88, time, .025);
 }

 presentationLead() {
  const ctx = this.ctx;
  if (!this.started || ctx?.state !== 'running' || this.volume.effects <= 0) return 0;
  const stamp = ctx.getOutputTimestamp?.();
  const buffered = stamp?.performanceTime > 0
   ? stamp.performanceTime + (ctx.currentTime - stamp.contextTime) * 1000 - performance.now()
   : this.deviceLatency() * 1000;
  return Math.min(130, Math.max(0, buffered) + compressorDelay * 1000 + 12);
 }

 deviceLatency() {
  return (this.ctx.baseLatency ?? 0) + (this.ctx.outputLatency ?? 0);
 }

 /** @param {{at:number,signal?:AbortSignal,loopFor?:number}=} timing */
 async cue(name, pan = 0, rate = 1, level = 1, timing) {
  const ctx = this.ctx;
  if (!ctx || !this.started || !Object.hasOwn(cueGain, name) || this.volume.effects <= 0) return;
  const called = performance.now();
  const buffer = await this.buffer(name);
  if (!buffer || this.ctx !== ctx || timing?.signal?.aborted || performance.now() - (timing?.at ?? called) > 240) return;
  const source = ctx.createBufferSource();
  const gain = ctx.createGain();
  const position = ctx.createStereoPanner();
  source.buffer = buffer;
  source.playbackRate.value = varied.has(name) ? rate * (1 + (Math.random() - .5) * .05) : rate;
  gain.gain.value = cueGain[name] * level;
  position.pan.value = Math.max(-1, Math.min(1, pan));
  source.connect(gain).connect(position).connect(this.effectsBus);
  const cancel = () => {
   const now = ctx.currentTime;
   if (timing?.loopFor && now >= start) {
    gain.gain.cancelAndHoldAtTime(now);
    gain.gain.linearRampToValueAtTime(0, now + .035);
    source.stop(now + .035);
   } else source.stop();
  };
  source.onended = () => {
   timing?.signal?.removeEventListener('abort', cancel);
   source.disconnect();gain.disconnect();position.disconnect();
  };
  const stamp = timing && ctx.getOutputTimestamp?.();
  let at = ctx.currentTime;
  if (timing) {
   at = stamp?.performanceTime > 0
    ? stamp.contextTime + (timing.at - stamp.performanceTime) / 1000 - compressorDelay
    : ctx.currentTime + (timing.at - performance.now()) / 1000 - this.deviceLatency() - compressorDelay;
  }
  const start = Math.max(ctx.currentTime, at);
  if (timing?.loopFor) {
   const volume = gain.gain.value;
   const end = start + timing.loopFor / 1000;
   source.loop = true;
   gain.gain.setValueAtTime(0, start);
   gain.gain.linearRampToValueAtTime(volume, start + .08);
   gain.gain.setValueAtTime(volume, end - .08);
   gain.gain.linearRampToValueAtTime(0, end);
  }
  source.start(start);
  if (timing?.loopFor) source.stop(start + timing.loopFor / 1000);
  timing?.signal?.addEventListener('abort', cancel, {once:true});
 }

 async setTrack(name) {
  this.requested = name;
  const ctx = this.ctx;
  if (!ctx || !this.started || !name || this.music?.name === name || this.pending === name) return;
  this.pending = name;
  const buffer = await this.buffer(name);
  if (this.pending === name) this.pending = null;
  if (!buffer || this.ctx !== ctx || this.requested !== name || this.music?.name === name) return;
  const time = ctx.currentTime;
  const duration = .52;
  if (this.music) {
   const {source, gain} = this.music;
   gain.gain.cancelScheduledValues(time);
   gain.gain.setTargetAtTime(0, time, .11);
   source.stop(time + duration);
  }
  const source = ctx.createBufferSource();
  const gain = ctx.createGain();
  source.buffer = buffer;
  source.loop = true;
  source.connect(gain).connect(this.musicBus);
  source.onended = () => {source.disconnect();gain.disconnect();};
  gain.gain.setValueAtTime(0, time);
  gain.gain.linearRampToValueAtTime(1, time + duration);
  source.start(time);
  this.music = {name, source, gain};
 }

 dispose() {
  const ctx = this.ctx;
  this.ctx = null;
  this.music = null;
  this.pending = null;
  this.requested = null;
  this.started = false;
  this.buffers.clear();
  if (ctx) void ctx.close().catch(() => {});
 }
}
