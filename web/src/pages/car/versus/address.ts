import { cars } from 'virtual:cars';
import type { Sold } from '../../../data/family';

/** Where a version stands beside the car that greets people. */
export function versusAddress({ version, colour }: Sold): string {
  const { id } = cars.find(({ first }) => first)!;
  return `/${id}/versus?${new URLSearchParams({ with: version.id, paint: colour })}`;
}
