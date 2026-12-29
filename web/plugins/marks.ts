// Gives each file of the website a mark for what is in it, which then stands behind its address. A browser may keep such
// a file for good, as another one has another address: GitHub Pages would have it ask for everything anew after ten minutes.

import { createHash } from 'node:crypto';
import { readdirSync, readFileSync } from 'node:fs';
import { join, relative } from 'node:path';
import type { Plugin } from 'vite';

const MODULE = 'virtual:marks';
const LOCAL = /(^|\/)(private|books)\//; // on the owner's computer nobody waits for these

export function marks(): Plugin {
  let [files, building] = ['', false];
  return {
    name: 'taunus:marks',
    configResolved({ publicDir, command }) {
      [files, building] = [publicDir, command === 'build'];
    },
    resolveId: (id) => (id === MODULE ? `\0${MODULE}` : undefined),
    load(id) {
      if (id !== `\0${MODULE}`) return;
      return `export const MARKS = ${JSON.stringify(building ? marksOf(files) : {})};`;
    },
  };
}

/** The marks of all files in a folder, by their names in it. */
export function marksOf(folder: string): Record<string, string> {
  const files = readdirSync(folder, { recursive: true, withFileTypes: true })
    .filter((entry) => entry.isFile())
    .map((entry) => relative(folder, join(entry.parentPath, entry.name)))
    .filter((file) => !LOCAL.test(file))
    .sort();
  return Object.fromEntries(files.map((file) => [file, createHash('sha256').update(readFileSync(join(folder, file))).digest('hex').slice(0, 8)]));
}
