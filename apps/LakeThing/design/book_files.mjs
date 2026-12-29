/** Books for the checks: the picked ones the dev server plays, or with `--books <file or folder>...` whole published files. */
import { createReadStream, readFileSync, readdirSync, statSync } from 'node:fs';
import path from 'node:path';
import readline from 'node:readline';
import zlib from 'node:zlib';

export const ROOT = path.resolve(import.meta.dirname, '..');
export const configOf = () => JSON.parse(readFileSync(path.join(ROOT, 'src/game/config.ts'), 'utf8').match(/export default\s*(\{[\s\S]*\})\s*(?:as const)?\s*;/)[1]);
export const devBooks = () =>
	[...new Map(Object.entries(JSON.parse(readFileSync(path.join(ROOT, 'src/dev/devBooks.json'), 'utf8'))).filter(([key]) => key.includes('.')).map(([key, [book]]) => [key, book.state]))];

/** [name, events], one after the other: a published file is never whole in memory */
export async function* booksToCheck() {
	const at = process.argv.indexOf('--books');
	if (at < 0) return yield* devBooks();
	const files = process.argv.slice(at + 1).filter((arg) => !arg.startsWith('--')).flatMap((file) => (statSync(file).isDirectory() ? readdirSync(file).filter((name) => /^books_.*\.jsonl(\.zst)?$/.test(name)).map((name) => path.join(file, name)) : [file]));
	for (const file of files) {
		const raw = createReadStream(file);
		for await (const line of readline.createInterface({ input: file.endsWith('.zst') ? raw.pipe(zlib.createZstdDecompress()) : raw })) {
			const book = JSON.parse(line);
			yield [`${path.basename(file).replace(/^books_|\.jsonl.*$/g, '')}#${book.id}`, book.events];
		}
	}
}
