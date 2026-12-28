// Gives the app the language that it is built in, and the Spanish of its texts. Says which texts have none: the build
// fails then, and the development server only tells.

import { existsSync, readFileSync } from 'node:fs';
import { join, relative } from 'node:path';
import type { Plugin } from 'vite';

const MODULE = 'virtual:words';
/** t('...') with a text right in the code, which is the only way to use it. */
const TEXT = /(?<![\w.$])t\(\s*(?:'((?:[^'\\\n]|\\.)*)'|"((?:[^"\\\n]|\\.)*)"|`((?:[^`\\$]|\\.)*)`)/g;

export type Lang = 'es' | 'en';

const fileOf = (web: string) => join(web, '../lang/es/app.json');

export function readWords(web: string): Record<string, string> {
  const file = fileOf(web);
  return existsSync(file) ? JSON.parse(readFileSync(file, 'utf8')) : {};
}

/** The texts in a file of the app. */
export function textsIn(code: string): string[] {
  return [...code.matchAll(TEXT)].map(([, single, double, back]) => (single ?? double ?? back).replace(/\\(.)/g, '$1'));
}

export function words(lang: Lang): Plugin {
  let [web, building] = ['', false];
  let known: Record<string, string> = {};
  const missing = new Map<string, string>();
  return {
    name: 'taunus:words',
    enforce: 'pre',
    // English gets a folder within the Spanish website, and uses the same files from public.
    config: ({ base = '/', build = {} }, { command }) =>
      lang === 'en' && command === 'build' ? { base: `${base}en/`, build: { outDir: join(build.outDir ?? 'dist', 'en'), copyPublicDir: false } } : undefined,
    configResolved({ root, command }) {
      [web, building, known] = [root, command === 'build', readWords(root)];
    },
    resolveId: (id) => (id === MODULE ? `\0${MODULE}` : undefined),
    load(id) {
      if (id !== `\0${MODULE}`) return;
      this.addWatchFile(fileOf(web));
      known = readWords(web);
      return `export const LANG = '${lang}'; export const WORDS = ${JSON.stringify(lang === 'es' ? known : {})};`;
    },
    transform(code, id) {
      if (!id.startsWith(join(web, 'src')) || id.startsWith(join(web, 'src/lang')) || !/\.tsx?$/.test(id)) return;
      for (const text of textsIn(code)) if (!(text in known)) missing.set(text, relative(web, id));
      if (!building && lang === 'es') for (const [text, file] of missing) this.warn(`No Spanish for ${JSON.stringify(text)} in ${file}`);
      if (!building) missing.clear();
    },
    buildEnd(error) {
      if (error || !missing.size) return;
      const list = [...missing].map(([text, file]) => `  ${file}: ${JSON.stringify(text)}`).join('\n');
      const message = `${missing.size} texts have no Spanish in lang/es/app.json:\n${list}`;
      if (process.env.UNFINISHED) this.warn(message);
      else this.error(message);
    },
  };
}
