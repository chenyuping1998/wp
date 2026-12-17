# Spine runtime 4.3.13 (vendored for the Tunnel Teller cast)

- `index.js` = `@esotericsoftware/spine-core@4.3.13` `dist/esm/spine-core.mjs`; `*.d.ts` = its `dist/*.d.ts`; `LICENSE` = the Spine Runtimes License shipped with it.
- Why vendored: the cast rigs come out of spine-motion-kit as Spine 4.3 data; the rest of the game (pixi-svelte) stays on the shared 4.2 runtime. Tunnel Teller has no `node_modules` of its own (it links the shared tree), and installing 4.3 there would change the live games' dependency tree. Copied unchanged from apps/StaticShift/src/vendor (same files, same version).
- Used only by `src/game/castSpine43.ts` (and `design/measure_cast.mjs`, which measures the rigs offline). Do not edit; replace the whole folder to upgrade.
