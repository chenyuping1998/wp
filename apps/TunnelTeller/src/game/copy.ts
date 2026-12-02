import { stateUrlDerived } from 'state-shared';
import en from './locales/en.json';

const modules = import.meta.glob('./locales/*.json', { eager: true, import: 'default' }) as Record<string, Record<string, string>>;
export type CopyKey = keyof typeof en;

export function copy(key: CopyKey, vars: Record<string, string | number> = {}): string {
	const locale = stateUrlDerived.lang();
	const table = modules[`./locales/${locale}.json`] ?? en;
	return (table[key] ?? en[key]).replace(/\{(\w+)\}/g, (token, name) => name in vars ? String(vars[name]) : token);
}
