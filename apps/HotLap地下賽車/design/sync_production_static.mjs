import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const build = path.join(root, 'build');
if (!fs.existsSync(path.join(build, 'index.html'))) {
	throw new Error('Run the Vite build before publishing static files.');
}

// On Windows, Vite has finished with only a subset of public files, and
// fs.cpSync has exited with an access violation on this tree. Restore byte
// copies from the app's static folder without touching the generated bundle.
let restored = 0;
function restore(source, destination) {
	fs.mkdirSync(destination, { recursive: true });
	for (const entry of fs.readdirSync(source, { withFileTypes: true })) {
		const input = path.join(source, entry.name);
		const output = path.join(destination, entry.name);
		if (entry.isDirectory()) {
			restore(input, output);
		} else if (entry.isFile()) {
			const size = fs.statSync(input).size;
			if (size === fs.statSync(output, { throwIfNoEntry: false })?.size) continue;
			fs.writeFileSync(output, fs.readFileSync(input));
			restored++;
		}
	}
}

restore(path.join(root, 'static'), build);
console.log('Static upload files restored:', restored);
