// Isolated art review; no authentication or game state is required.
import { defineConfig } from 'vite';
import { svelte } from '@sveltejs/vite-plugin-svelte';
import { createRequire } from 'node:module';
const require = createRequire(new URL('../../../packages/pixi-svelte/package.json', import.meta.url));
export default defineConfig({ plugins: [svelte({ configFile: false })], resolve: { alias: { '@review/spine': require.resolve('@esotericsoftware/spine-pixi-v8') }, dedupe: ['pixi.js'] }, publicDir: 'static', server: { host: '127.0.0.1', port: 3041 } });
