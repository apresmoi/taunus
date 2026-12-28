// What a car is, as cars/<its id>/car.json describes it, and what the website can have about it.

/** Everything there can be to show of a car: each time the file without which it isn't there, in the car's public folder. */
export const CONTENTS = {
  models: 'models/models.json',
  plans: 'models/apart.json',
  guide: 'guide/guide.json',
  circuits: 'circuits/circuits.json',
  alignment: 'alignment/alignment.json',
  search: 'search/search.json',
  shop: 'shop/shop.json',
  tuning: 'tuning/program.json',
  // Only on the owner's computer, from here on
  ownModels: 'private/models/models.json',
  photos: 'private/photos/cameras.json',
  scan: 'private/scan/engine-bay.glb',
  noises: 'private/noise/noise.json',
  microphones: 'private/noise/mics.json',
  cabin: 'private/cabin/cabin.spz',
  partsBook: 'private/books/parts.json',
  workshopManual: 'private/books/workshop.json',
  ownersManual: 'private/books/owner.json',
} as const;

export type Content = keyof typeof CONTENTS;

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
  /** Whether it is the car that this website was made for. The others of the family only have their looks. */
  mine?: boolean;
  /** The car that another one shares its engine and so on with. */
  base?: string;
  /** How it left the factory: the ids of its version and of its paint in family.json. */
  factory?: { version: string; colour: string };
  has: Record<Content, boolean>;
}
