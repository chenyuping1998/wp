// @ts-nocheck -- Node-only build configuration; frontend tsconfig omits Node types.
import config from 'config-vite';
import { mergeConfig } from 'vite';
import { fileURLToPath } from 'node:url';
/**
 * @param {string} source
 * @param {string | undefined} importer
 */
function resolvePrivateUi(source, importer) {
 if (!importer?.includes('components-ui-pixi/src/')) return;
 const name = source.split('/').pop() ?? '';
 if (['ButtonBet.svelte','UiButton.svelte','UiBarStrip.svelte'].includes(name)) return fileURLToPath(new URL('./src/components/gameUi/'+name,import.meta.url));
}
const privateUi = {name:'game-private-ui',enforce:/** @type {'pre'} */('pre'),resolveId:resolvePrivateUi};
/** Stake Engine requires relative base paths in production uploads. */
export default mergeConfig(config(), { base: './', plugins: [privateUi], server: { fs: { allow: ['static'] } } });
