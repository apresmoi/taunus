// Compares words that were typed with those in the books.

import { plain } from '../../ui/words';

export { plain };

/** Words that people use for the same thing, where the books have only one of them. */
const SAME = [
  ['bonnet', 'hood', 'capot'],
  ['boot', 'trunk'],
  ['windscreen', 'windshield'],
  ['wing', 'fender', 'quarter'],
  ['arch', 'wheelhouse'],
  ['sill', 'rocker'],
  ['lock', 'latch'],
  ['gearbox', 'transmission'],
  ['silencer', 'muffler'],
  ['aerial', 'antenna'],
  ['petrol', 'gasoline', 'gas', 'fuel', 'nafta', 'combustible'],
  ['headlamp', 'headlight', 'optica'],
  ['indicator', 'blinker', 'guiño'],
  ['tyre', 'tire'],
  ['propshaft', 'driveshaft', 'cardan'],
  ['layshaft', 'countershaft'],
  ['track', 'tie'],
  ['stub', 'knuckle', 'spindle'],
  ['inlet', 'intake'],
  ['earth', 'ground'],
  ['bush', 'bushing'],
  ['damper', 'absorber'],
  ['servo', 'booster'],
  ['pad', 'lining'],
  ['spanner', 'wrench'],
  ['instruments', 'cluster', 'dashboard'],
  ['demister', 'defroster'],
  ['oil', 'lubricant'],
  ['torque', 'tightening', 'tighten'],
  ['clearance', 'gap', 'play', 'backlash'],
  ['minimum', 'least', 'min', 'smallest', 'thinnest'],
  ['maximum', 'most', 'max', 'limit', 'largest'],
  ['capacity', 'quantity', 'litres'],
  ['mounting', 'mount'],
  ['gudgeon', 'wrist'],
  ['handbrake', 'parking'],
  ['burro', 'arranque', 'arrancador', 'starter'],
  ['ruleman', 'rodamiento', 'cojinete', 'bearing'],
  ['cubierta', 'neumatico', 'goma', 'tyre', 'tire'],
  ['faro', 'optica', 'farol'],
  ['giro', 'guiño', 'intermitente'],
  ['capot', 'capo', 'bonnet', 'hood'],
  ['caliper', 'mordaza', 'calibre'],
  ['surtidor', 'chicler', 'gicleur', 'gicler', 'jet'],
  ['botador', 'taque', 'taques'],
  ['espiral', 'resorte', 'muelle'],
  ['paragolpes', 'paragolpe', 'parachoques'],
  ['rele', 'relay'],
  ['fusiblera', 'fusibles'],
  ['tester', 'multimetro'],
  ['torque', 'apriete', 'par'],
  ['taco', 'pata', 'soporte'],
  ['crapodina', 'collarin'],
  ['palier', 'semieje'],
  ['cardan', 'transmision'],
  ['luz', 'juego', 'holgura'],
  ['tapa', 'culata'],
  ['block', 'bloque'],
  ['bomba', 'pump'],
].map((group) => group.map(plain));

/** Words that say little about what a thing is, so a name is not worse for having them. */
export const FILLERS = new Set(['assembly', 'set', 'kit', 'conjunto', 'conj', 'juego', 'and', 'y', 'de', 'the', 'with', 'of', 'for', 'to', 'in', 'del', 'la', 'el', 'but', 'a', 'is', 'it', 'my', 'does', 'how', 'what', 'which', 'when', 'se', 'los', 'las', 'un', 'una', 'mi', 'que']);

export function wordsOf(text: string): string[] {
  // "won't" is also typed as "wont".
  return plain(text).replace(/['’]/g, '').split(/[^\da-z]+/).filter(Boolean);
}

/** How well one of the words fits what was typed, from 0 to 1. */
export function match(words: string[], typed: string): number {
  const group = SAME.find((same) => same.includes(typed) || same.includes(typed.replace(/s$/, '')));
  let best = 0;
  for (const word of words) best = Math.max(best, likeness(word, typed), group?.includes(word) ? 0.9 : 0);
  return best;
}

function likeness(word: string, typed: string): number {
  if (word === typed) return 1;
  if (word.startsWith(typed)) return 0.8;
  // Plurals: pads for pad, amortiguadores for amortiguador
  if (word.length > 2 && typed.startsWith(word) && /^e?s$/.test(typed.slice(word.length))) return 0.95;
  return typed.length > 3 && word.includes(typed) ? 0.5 : 0;
}

/** What scored anything, the best first. */
export function ranked<Item>(scored: { item: Item; score: number }[]): Item[] {
  return scored
    .filter(({ score }) => score > 0)
    .sort((a, b) => b.score - a.score)
    .map(({ item }) => item);
}

export function sum(values: number[]): number {
  return values.reduce((total, value) => total + value, 0);
}
