import fs from 'node:fs';
import path from 'node:path';
const dir = new URL('../src/game/locales/', import.meta.url);
const source = JSON.parse(fs.readFileSync(new URL('en.json', dir), 'utf8'));
const variables = (s) => [...s.matchAll(/\{\w+\}/g)].map((m) => m[0]).sort().join(',');
for (const locale of ['en','ar','de','es','fi','fr','hi','id','ja','ko','pl','pt','ru','tr','vi','zh']) {
	const file = new URL(`${locale}.json`, dir);
	if (!fs.existsSync(file)) throw Error(`${locale}: missing locale`);
	const data = JSON.parse(fs.readFileSync(file, 'utf8'));
	if (Object.keys(data).sort().join(',') !== Object.keys(source).sort().join(',')) throw Error(`${locale}: missing or extra copy keys`);
	for (const [key, text] of Object.entries(data)) {
		if (typeof text !== 'string' || !text.trim()) throw Error(`${locale}/${key}: empty translation`);
		if (variables(text) !== variables(source[key])) throw Error(`${locale}/${key}: changed maths placeholders`);
	}
}
console.log(`OK: 16 locales, ${Object.keys(source).length} copy keys each, all maths placeholders preserved`);
