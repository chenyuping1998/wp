# Spine runtime 4.3.13 (vendored for the cast rigs)

- `index.js` = `@esotericsoftware/spine-core@4.3.13` `dist/esm/spine-core.mjs`; `*.d.ts` = its `dist/*.d.ts`; `LICENSE` = the Spine Runtimes License shipped with it.
- Why vendored: the cast's rigs are Spine 4.3 data; the rest of the workspace stays on the shared 4.2 runtime.
- Used only by `src/game/castSpine43.ts` (and by `design/cast_rig.mjs`, which plays the same rigs without a browser). Do not edit; replace the whole folder to upgrade.
