// 2026-12-05 (user: the head shows a picture cut while acting): the focus head is a different drawing
// (face turned further, glasses and features elsewhere), so every idle <-> focus swap reads as a cut
// even with the 0.1 s cross-fade. The clips keep their bone acting; the face stays on the open head
// and only blinks (the blink heads are aligned to it, fix_blink_heads.py).
//   node design/qa_cast/drop_focus_head.mjs static/assets/castSpine43/*/cast-motion-v9.json
// Run again after any refine_cast_v* rebuild or a save from the rig editor.
import fs from 'node:fs';
for (const file of process.argv.slice(2)) {
  const j = JSON.parse(fs.readFileSync(file, 'utf8'));
  let n = 0;
  for (const anim of Object.values(j.animations)) {
    for (const [slot, tl] of Object.entries(anim.slots ?? {})) {
      if (!tl.attachment) continue;
      const keys = tl.attachment.map((k) => {
        if (k.name && k.name.includes('focus')) { n++; return { ...k, name: k.name.replace('focus', 'idle') }; }
        return k;
      }).filter((k, i, a) => i === 0 || k.name !== a[i - 1].name);
      tl.attachment = keys;
    }
  }
  fs.writeFileSync(file, JSON.stringify(j));
  console.log(file, 'focus keys replaced', n);
}
