// What the materials named in the model files look like for real.

import type { Finish } from './surface';

const CAST = ['grains', 0.09, 0.00012] as const;
const LEATHER = ['cells', 0.075, 0.00016] as const;

// The first name that fits counts. Colours are given where the plain model has a grey for a metal.
const FINISHES: [RegExp, Finish][] = [
  // The body
  // Black with a red pearl: the flakes under the clear coat only show where a lamp lights them up.
  [/^paint$/, { color: 0x150506, roughness: 0.34, metalness: 1, coat: [1, 0.06], relief: ['grains', 0.06, 0.00004] }],
  [/^inner$/, { color: 0x111112, roughness: 0.55, wear: 0.3, dust: 0.05 }],
  [/^dark$/, { roughness: 0.95 }],
  [/^trim$/, { color: 0x333333, roughness: 0.62, relief: ['grains', 0.07, 0.00006], wear: 0.25 }],
  [/^glass$/, { roughness: 0.04 }],
  [/^clear$/, { roughness: 0.08 }],
  [/^mirror/, { color: 0xd5dadd, roughness: 0.03, metalness: 1 }],
  [/^orange$/, { color: 0xd6741a, roughness: 0.2, coat: [0.7, 0.08], glow: 0.1 }],
  [/^red$/, { color: 0x8f2027, roughness: 0.2, coat: [0.7, 0.08], glow: 0.08 }],
  [/^yellow$/, { color: 0xd4b440, roughness: 0.2, coat: [0.7, 0.08], glow: 0.08 }],
  [/^(blue|plate|plate-white)$/, { roughness: 0.35 }],
  [/^alloy-dark$/, { roughness: 0.6, metalness: 0.3, wear: 0.4 }],
  [/^alloy$/, { color: 0xb9b7b1, roughness: 0.46, metalness: 0.75, wear: 0.3, relief: ['grains', 0.08, 0.00004] }],
  [/tyre/, { color: 0x393837, roughness: 0.86, relief: ['grains', 0.1, 0.0001], wear: 0.5, dust: 0.1 }],

  // Metals
  [/chrome/, { color: 0xe4e5e8, roughness: 0.13, metalness: 1 }],
  [/rusty/, { roughness: 0.92, relief: ['grains', 0.08, 0.0002], wear: 1 }],
  [/cast iron/, { color: 0x5d5a55, roughness: 0.72, metalness: 0.5, relief: [...CAST], wear: 0.6, dust: 0.15 }],
  [/cast aluminium|zinc casting|rough aluminium/, { color: 0xaeada8, roughness: 0.55, metalness: 0.7, relief: [...CAST], wear: 0.45, dust: 0.15 }],
  [/aluminium/, { color: 0xbfbfbc, roughness: 0.42, metalness: 0.9, wear: 0.35, dust: 0.1 }],
  [/zinc.plated/, { color: 0xb5b19d, roughness: 0.4, metalness: 0.9, wear: 0.45 }],
  [/silver paint/, { color: 0xa9aaaa, roughness: 0.48, metalness: 0.5, wear: 0.35, dust: 0.1 }],
  [/white metal/, { color: 0xc2bba9, roughness: 0.35, metalness: 1 }],
  [/painted brass/, { roughness: 0.6, wear: 0.4 }],
  [/brass|bronze/, { color: 0xc9a65c, roughness: 0.36, metalness: 1, wear: 0.3 }],
  [/copper/, { color: 0xb87350, roughness: 0.4, metalness: 1, wear: 0.4 }],
  [/painted steel|steel, painted|steel tube/, { roughness: 0.48, wear: 0.4, dust: 0.18 }],
  [/spring steel, painted/, { roughness: 0.5, wear: 0.4, dust: 0.1 }],
  [/forged steel/, { color: 0x77736d, roughness: 0.6, metalness: 0.7, relief: [...CAST], wear: 0.5 }],
  [/dark steel|blackened steel|spring steel/, { color: 0x56565a, roughness: 0.45, metalness: 0.8, wear: 0.4 }],
  [/steel and asbestos|friction/, { roughness: 0.95, relief: ['grains', 0.06, 0.0002], wear: 0.4 }],
  [/rubber and steel/, { roughness: 0.7, wear: 0.4 }],
  [/ceramic/, { roughness: 0.18, coat: [0.7, 0.08] }],
  [/bearing steel|gear steel|hardened steel/, { color: 0xc3c2be, roughness: 0.27, metalness: 1 }],
  [/steel|metal/, { color: 0xb0afab, roughness: 0.4, metalness: 0.95, wear: 0.4 }],

  // The rest
  [/leather/, { color: 0x1a1a1b, roughness: 0.42, relief: [...LEATHER], wear: 0.2 }],
  [/vinyl/, { roughness: 0.5, relief: [...LEATHER], wear: 0.2 }],
  [/carpet|cloth|webbing/, { roughness: 1, relief: ['grains', 0.12, 0.0006], wear: 0.3 }],
  [/thread/, { color: 0x7d1d22, roughness: 0.8 }],
  [/wood/, { roughness: 0.5, coat: [1, 0.12], relief: ['fibres', 0.2, 0.00002], wear: 0.9 }],
  [/silicone/, { roughness: 0.42 }],
  [/rubber|hose/, { roughness: 0.68, relief: ['grains', 0.08, 0.00005], wear: 0.45, dust: 0.12 }],
  [/clear plastic/, { roughness: 0.12 }],
  [/wire|cable|sleeve/, { roughness: 0.42, wear: 0.2 }],
  [/plastic|tube|battery case/, { roughness: 0.5, relief: ['grains', 0.06, 0.00004], wear: 0.25, dust: 0.08 }],
  [/paper|cork|gasket|board|print/, { roughness: 0.95, wear: 0.4 }],
];

const OTHER: Finish = { roughness: 0.7, wear: 0.3 };

/** `material` is its name in the model file. */
export function finishOf(material: string): Finish {
  return FINISHES.find(([name]) => name.test(material))?.[1] ?? OTHER;
}
