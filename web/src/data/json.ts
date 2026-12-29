import { LANG, speak } from '../lang';
import { fetchFile } from './files';

export async function loadJson<T>(url: string): Promise<T> {
  const response = await fetchFile(url);
  if (!response.ok) throw new Error(`${url}: ${response.status}`);
  return response.json();
}

/** Data that has a name in both languages for everything, and no other texts. */
export async function loadNamed<T>(url: string): Promise<T> {
  return speak(await loadJson(url)) as T;
}

/** Data with texts, which has a file for each language: guide.json and guide.es.json. tools/lang.py writes them. */
export function loadTexts<T>(url: string): Promise<T> {
  return loadNamed(LANG === 'es' ? url.replace(/\.json$/, '.es.json') : url);
}
