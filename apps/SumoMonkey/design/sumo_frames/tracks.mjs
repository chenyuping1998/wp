// dump the drawn moves exactly as CastFrames plays them: names + holds (retimed), per cast and move
import { cheerTrack, holdsFor, pumpTrack, retime } from '../../src/game/sumoFrameTimeline.ts';
import { readFileSync, writeFileSync } from 'node:fs';
const meta = JSON.parse(readFileSync(new URL('../../src/game/sumoFramesMeta.json', import.meta.url)));
const out = {};
for (const cast of ['mg', 'fg']) for (const move of ['shiko', 'salt', 'pump', 'cheer']) {
  const m = meta[`${cast}_${move}`]; if (!m) continue;
  if (move === 'shiko' || move === 'salt') out[`${cast}_${move}`] = { names: m.order, holds: retime(m.order, holdsFor(move, m.order), m.lean) };
  else {
    let t = move === 'cheer' ? cheerTrack(m.segments, 2) : pumpTrack(m.segments);
    out[`${cast}_${move}`] = { names: t.names, holds: retime(t.names, t.holds, m.lean) };
  }
}
writeFileSync(new URL('./_tracks.json', import.meta.url), JSON.stringify(out));
for (const [k, v] of Object.entries(out)) console.log(k, v.names.length, 'frames', v.holds.reduce((a, b) => a + b, 0), 'holds', v.holds.join(','));
