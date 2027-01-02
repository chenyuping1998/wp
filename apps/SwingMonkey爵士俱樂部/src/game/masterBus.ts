/**
 * One master bus for every sound of the game (2026-12-26). The hits were made louder
 * (design/generate_swing_audio_v2.py CUES) so they read over the band on a phone; this compressor keeps a reel stop over a win jingle over the bed from summing past
 * the ceiling. Gentle above -12 dBFS, a near-limiter at the top. One per audio context.
 */
const buses = new WeakMap<BaseAudioContext, AudioNode>();
export function masterBus(ctx: BaseAudioContext): AudioNode {
	let bus = buses.get(ctx);
	if (!bus) {
		const comp = ctx.createDynamicsCompressor();
		comp.threshold.value = -12;
		comp.knee.value = 8;
		comp.ratio.value = 8;
		comp.attack.value = 0.003;
		comp.release.value = 0.18;
		const makeup = ctx.createGain();
		makeup.gain.value = 1.12;
		comp.connect(makeup);
		makeup.connect(ctx.destination);
		bus = comp;
		buses.set(ctx, bus);
	}
	return bus;
}
