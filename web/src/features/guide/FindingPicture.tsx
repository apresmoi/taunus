import { fileOf, useCar } from '../../cars/car';
import type { Finding } from '../../data/guide';
import { Picture } from '../photos/Picture';

/** A close-up out of the owner's photos, or what was drawn from the recordings, which is there for everybody. */
export function FindingPicture({ finding: { from, picture, title } }: { finding: Finding }) {
  const car = useCar();
  const file = `guide/findings/${picture}`;
  return from === 'recordings' ? <img src={fileOf(car, file)} alt={title} /> : <Picture file={file} alt={title} />;
}
