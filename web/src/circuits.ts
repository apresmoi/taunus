// The electrical circuits: the way of the current from the battery to what it works, as docs/circuits
// describes it. Shown with the problems that they explain.

import { make, makeButton } from './dom';
import { sources } from './sources';

/** The letters that Ford's drawings use for the colours of wires, and what they look like. */
const COLOURS: Record<string, [name: string, colour: string]> = {
  A: ['blue', '#3f7fd6'],
  B: ['white', '#f2f2ee'],
  G: ['grey', '#8f959b'],
  K: ['pink', '#ef9fb4'],
  M: ['brown', '#8a5a33'],
  N: ['black', '#111214'],
  O: ['orange', '#ef8a2b'],
  P: ['violet', '#8b5fbf'],
  R: ['red', '#d63a32'],
  V: ['green', '#3f9d57'],
  Y: ['yellow', '#f0cf3c'],
};

const FUSES = 'fuse-box';

/** Something that the current passes: a part, a wire, or the car's metal. */
export interface Step {
  /** A part of the guide. */
  part?: string;
  /** Something that the guide does not have, and its node in the 3D model if there is one. */
  name?: string;
  node?: string;
  /** Where on it: a terminal, or the number of a fuse. */
  at?: string;
  /** The colour of a wire in Ford's letters, the base colour first. Empty if it is not known. */
  wire?: string;
  /** The colour that Ford's older cars had, for a wire whose own is not known. */
  book?: string;
  /** What a wire runs in, as nodes of the 3D models: looms, and cables of their own. */
  loom?: string[];
  nodes?: string[];
  sure?: 'certain' | 'likely' | 'unknown';
  source?: string;
  note?: string;
  earth?: string;
}

export interface Circuit {
  id: string;
  name: string;
  es: string;
  /** The problems of the guide that it explains. */
  problems: string[];
  live: string;
  ways: { name: string; steps: Step[] }[];
  /** Where to put the multimeter first. */
  measure: string;
  notes: string;
  sources: string[];
}

/** What shows a circuit where its parts and wires are. */
export interface Places {
  /** The name of a part of the guide. */
  nameOf(part: string): string;
  /** The nodes of the 3D models that a step is about, if it has any. */
  show(step: Step): void;
}

export async function loadCircuits(folder: string): Promise<Circuit[]> {
  const response = await fetch(`${folder}circuits.json`);
  if (response.status === 404) return [];
  if (!response.ok) throw new Error(`${folder}circuits.json: ${response.status}`);
  return (await response.json()).circuits;
}

/** The nodes of the 3D models that a step names itself. */
export function nodesOf({ node, loom = [], nodes = [] }: Step): string[] {
  return node ? [node] : [...loom, ...nodes];
}

/** A circuit to read, whose steps can be chosen. */
export function circuitView(circuit: Circuit, places: Places): HTMLElement {
  const list = (steps: Step[]) => make('ol', '', ...steps.map((step) => make('li', '', stepView(step, places))));
  const view = make('details', 'circuit', make('summary', '', make('b', '', 'Its circuit'), make('span', 'quiet', ` ${circuit.name}`)));
  view.append(make('p', '', make('b', '', 'Measure here first. '), circuit.measure));
  for (const { name, steps } of circuit.ways) {
    view.append(make('h4', '', name));
    // The way to the fuses is much the same for every circuit, and a good fuse proves it.
    const fuse = steps.findIndex(({ part }) => part === FUSES);
    const before = fuse > 1 && fuse < steps.length - 1 ? fuse : 0;
    if (before) view.append(make('details', 'before', make('summary', 'quiet', `From the battery to ${steps[fuse].at ?? 'the fuse box'}`), list(steps.slice(0, before))));
    view.append(list(steps.slice(before)));
  }
  if (circuit.notes) view.append(make('p', 'quiet', circuit.notes));
  view.append(make('p', 'sources', 'From ', ...sources(circuit.sources)));
  return view;
}

function stepView(step: Step, places: Places): HTMLElement {
  if (step.earth !== undefined) return make('p', 'earth', make('b', '', 'Earth. '), step.earth);
  const isWire = step.wire !== undefined;
  const button = makeButton(isWire ? 'wire' : 'row', () => places.show(step));
  button.disabled = !step.part && !nodesOf(step).length;
  if (isWire) {
    button.append(swatch(step.wire!), make('span', '', wireText(step)));
    if (step.sure === 'likely') button.append(make('small', '', 'likely'));
  } else {
    button.append(make('span', '', step.part ? places.nameOf(step.part) : (step.name ?? '')));
    if (step.at) button.append(make('small', '', step.at));
  }
  return step.note ? make('div', '', button, make('p', 'aside', step.note)) : button;
}

function wireText({ wire, book }: Step): string {
  if (wire) return inWords(wire);
  return book ? `colour not known, ${inWords(book)} on Ford's older cars` : 'colour not known';
}

/** "N-R" as black with a red stripe. */
function inWords(wire: string): string {
  const [base, ...stripes] = wire.split('-').map((letter) => COLOURS[letter][0]);
  return stripes.length ? `${base} with ${stripes.join(' and ')}` : base;
}

function swatch(wire: string): HTMLElement {
  const piece = make('i');
  if (!wire) return piece;
  const [base, ...stripes] = wire.split('-').map((letter) => COLOURS[letter][1]);
  const bands = stripes.map((colour, index) => `linear-gradient(${colour}, ${colour}) 0 ${40 + index * 40}% / 100% 3px no-repeat`);
  piece.style.background = [...bands, base].join(', ');
  return piece;
}
