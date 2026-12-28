// The names of all parts of the 3D car, and which assembly each belongs to, for pages that don't show the car itself.

import { cars } from 'virtual:cars';
import { fileOf, perCar } from '../cars/car';
import type { Car } from '../cars/types';
import { keyOf } from '../viewer/car/apart';
import { groupEqual } from '../viewer/car/kinds';
import { FILES, type Named } from '../lang';
import { loadNamed } from './json';

export interface NamedPart {
  node: string;
  group: string;
  id: string;
  name: string;
  /** In the other language. */
  other: string;
  /** A simple version of what another group has in full. */
  standIn?: true;
}

/** Which parts a car has from another one, as patterns for "group/node". */
export interface Borrowed {
  car: string;
  fits: string[];
  not?: string[];
}

interface Listed {
  parts: NamedPart[];
  base?: Borrowed;
}

interface Layout {
  units: Unit[];
  parts: Record<string, { unit: string }>;
}

interface Unit extends Named {
  id: string;
  plan: string;
}

export interface PartsList {
  /** Equal parts, such as the four pistons, are listed once. `unit` is their assembly. */
  kinds: { key: string; name: string; other: string; id: string; unit?: Unit }[];
  units: Unit[];
  /** The id of the car whose diagrams these are, if there are any. */
  laidOut?: string;
}

/** The owner's car has some other parts than the public one. */
export function modelsOf({ has }: Car): string {
  return has.ownModels ? 'private/models' : 'models';
}

/** Tells whether a car has a part from the other one. */
export function borrows({ fits, not = [] }: Borrowed): (group: string, node: string) => boolean {
  const [some, others] = [fits, not].map((patterns) => patterns.map((pattern) => new RegExp(pattern)));
  return (group, node) => some.some((one) => one.test(`${group}/${node}`)) && !others.some((one) => one.test(`${group}/${node}`));
}

export const loadParts = perCar(async (car): Promise<PartsList> => {
  const laidOut = car.has.plans ? car : cars.find(({ id }) => id === car.base);
  const [{ parts, base }, layout] = await Promise.all([
    loadNamed<Listed>(fileOf(car, `${modelsOf(car)}/models.json`)),
    laidOut ? loadNamed<Layout>(fileOf(laidOut, `${modelsOf(laidOut)}/apart.json`)) : { units: [], parts: {} as Layout['parts'] },
  ]);
  const lent = base ? (await loadNamed<Listed>(`${FILES}cars/${base.car}/models/models.json`)).parts.filter(({ group, node }) => borrows(base)(group, node)) : [];
  const byId = new Map(layout.units.map((unit) => [unit.id, unit]));
  const kinds = groupEqual([...parts, ...lent].filter(({ standIn }) => !standIn)).map(({ name, parts: [first] }) => {
    const key = keyOf(first);
    return { key, name, other: first.other, id: first.id, unit: byId.get(layout.parts[key]?.unit) };
  });
  return { kinds, units: layout.units, laidOut: laidOut?.id };
});
