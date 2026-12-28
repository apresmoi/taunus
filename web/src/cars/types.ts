// What a car is, as cars/<its id>/car.json describes it, and what the website can have about it.

/** Everything there can be to show of a car: each time the file without which it isn't there, in the car's public folder. */
export const CONTENTS = {
  models: 'models/models.json',
  plans: 'models/apart.json',
  guide: 'guide/guide.json',
  circuits: 'circuits/circuits.json',
  search: 'search/search.json',
  shop: 'shop/shop.json',
  tuning: 'tuning/program.json',
  // The same for every car
  answers: '../../specs.json',
  // Only on the owner's computer, from here on
  partsBook: 'private/books/parts.json',
  workshopManual: 'private/books/workshop.json',
  ownersManual: 'private/books/owner.json',
  // And this is about the owner's own car
  ownModels: 'private/models/models.json',
  mine: 'private/guide/mine.json',
  alignment: 'private/alignment/alignment.json',
  photos: 'private/photos/cameras.json',
  scan: 'private/scan/engine-bay.glb',
  noises: 'private/noise/noise.json',
  microphones: 'private/noise/mics.json',
  cabin: 'private/cabin/cabin.spz',
} as const;

export type Content = keyof typeof CONTENTS;

/** What a car without these files of its own has from the one that it shares its engine and so on with. */
export const LENT: Content[] = ['guide', 'circuits', 'search', 'shop', 'tuning', 'partsBook', 'workshopManual', 'ownersManual'];

export interface Car {
  /** The name of its folder, and its part of the address. */
  id: string;
  name: string;
  maker: string;
  year: number;
  /** Litres, as "2.3". */
  engine: string;
  trim: string;
  gears: number;
  /** Whether it is the one that greets people. */
  first?: boolean;
  /** The car that another one shares its engine and so on with. */
  base?: string;
  /** How the owner's own car left the factory: the ids of its version and of its paint in family.json. */
  factory?: { version: string; colour: string };
  has: Record<Content, boolean>;
}
