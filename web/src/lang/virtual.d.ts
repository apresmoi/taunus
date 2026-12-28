declare module 'virtual:words' {
  /** Put together by plugins/words.ts: the language of this build, and the Spanish of every text in the code. */
  export const LANG: 'es' | 'en';
  export const WORDS: Record<string, string>;
}
