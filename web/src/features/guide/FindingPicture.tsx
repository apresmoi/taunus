import { fileOf, useCar } from '../../cars/car';
import type { Finding } from '../../data/mine';
import { LANG } from '../../lang';

/** A close-up out of the owner's photos, or what was drawn from the recordings. */
export function FindingPicture({ finding: { picture, title } }: { finding: Finding }) {
  const file = LANG === 'es' ? picture.replace(/\.svg$/, '.es.svg') : picture;
  return <img src={fileOf(useCar(), `private/guide/findings/${file}`)} alt={title} />;
}
