import { use } from 'react';
import { useCar } from '../../cars/car';
import { loadShop } from '../../data/shop';
import { loadCatalogue } from './book';
import { Catalogue } from './Catalogue';
import { manuals } from './manual';
import { ManualView } from './ManualView';
import type { BookName, Place } from './places';

export interface BookViewProps {
  book: BookName;
  /** What to show. Null is the contents. */
  place: Place | null;
  onMove: (place: Place | null) => void;
}

export default function BookView({ book, place, onMove }: BookViewProps) {
  const car = useCar();
  if (book === 'parts') {
    const catalogue = loadCatalogue(car);
    const shop = loadShop(car);
    return <Catalogue book={use(catalogue)} shop={use(shop)} place={place} onMove={onMove} />;
  }
  return <ManualView manual={use(manuals[book](car))} place={place} onMove={onMove} />;
}
