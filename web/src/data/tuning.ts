// The engine tuning program and tool catalogue, as cars/<id>/tuning/FORMAT.md describes them.

import { fileOf, perCar } from '../cars/car';
import { loadJson } from './json';

export interface Limit {
  label: string;
  source: string;
  min?: number;
  max?: number;
  target?: number;
}

export interface ReadingOption {
  id: string;
  label: string;
}

export interface Reading {
  id: string;
  name: string;
  type: 'number' | 'choice';
  unit: string;
  scope: 'single' | 'barrel' | 'cylinder';
  limits: Limit[];
  options?: ReadingOption[];
}

export interface Outcome {
  id: string;
  when: string;
  means: string;
  next: string;
  parts: string[];
  problems: string[];
  stop: boolean;
}

export interface Step {
  id: string;
  title: string;
  why: string;
  /** What the photos or recordings already show about it: the id of a finding in the guide. */
  finding?: string;
  engineState: string;
  tools: string[];
  optional: boolean;
  requires: string[];
  instructions: string[];
  care: string;
  readings: Reading[];
  outcomes: Outcome[];
  sources: string[];
}

export interface Stage {
  id: string;
  title: string;
  steps: Step[];
}

export interface MixtureRow {
  id: string;
  speed: string;
  load: string;
  circuit: string;
  limits: Limit[];
  check: string;
}

export interface Mixture {
  title: string;
  notes: { text: string; sources: string[] }[];
  table: MixtureRow[];
  jetSizing: { title: string; instructions: string[]; source: string };
}

export interface Program {
  title: string;
  intro: string[];
  stages: Stage[];
  mixture: Mixture;
}

export interface Offer {
  shop: string;
  name: string;
  url: string;
  priceArs: number | null;
  transferArs: number | null;
  stock: string;
  note: string;
}

export interface Tool {
  id: string;
  name: string;
  es: string;
  spec: string;
  value: string;
  avoid: string;
  priority: string;
  offers: Offer[];
  unlocks: string[];
}

export interface Catalogue {
  checkedOn: string;
  tools: Tool[];
  notes: string[];
}

export interface Tuning {
  program: Program;
  catalogue: Catalogue;
  steps: Step[];
}

export const loadTuning = perCar(async (car): Promise<Tuning> => {
  const [program, catalogue] = await Promise.all([
    loadJson<Program>(fileOf(car, 'tuning/program.json')),
    loadJson<Catalogue>(fileOf(car, 'tuning/tools.json')),
  ]);
  return {
    program,
    catalogue,
    steps: program.stages.flatMap((stage) => stage.steps),
  };
});
