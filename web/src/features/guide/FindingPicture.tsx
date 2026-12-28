import { fileOf, useCar } from '../../cars/car';
import type { Finding } from '../../data/mine';

/** A close-up out of the owner's photos, or what was drawn from the recordings. */
export function FindingPicture({ finding: { picture, title } }: { finding: Finding }) {
  return <img src={fileOf(useCar(), `private/guide/findings/${picture}`)} alt={title} />;
}
