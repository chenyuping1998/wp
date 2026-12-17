/**
 * One master bus for every sound of the game (2026-11-25). The cues were made louder
 * (design/source/<theme>_audio/build_engine_v3.py LOUDER) so they read over the music on a
 * phone; this compressor keeps a reel stop over a win jingle over the bed from summing past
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
