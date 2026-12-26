import { Fragment, type ReactNode } from 'react';
import { fileOf, useCar } from '../../cars/car';
import { OutLink } from '../../ui/OutLink';
import { BookLink } from './BookLink';

const KNOWN: Record<string, string> = {
  general: 'general workshop knowledge',
  photos: 'your photos',
  noises: 'your recordings',
  reference: 'an unrestored GT SP of 1983',
  symmetry: 'the other side, which has to match',
  straightness: 'the parts it is bolted to, which have to line up',
};

/** Drawings that stand beside the circuits: their files, and what they are. */
const DRAWINGS: Record<string, [file: string, name: string]> = {
  diagram: ['club-general-diagram', "Ford's general diagram"],
  'german diagram': ['german-tc2-heater-wipers-heated-window', 'a German diagram'],
};

/** Where something is written or was seen, in words and with links to the pages. */
export function Sources({ of }: { of: string[] }) {
  return of.map((source, index) => (
    <Fragment key={source}>
      {index > 0 && ', '}
      <Source name={source} />
    </Fragment>
  ));
}

function Source({ name }: { name: string }): ReactNode {
  const car = useCar();
  const [, book, number] = name.match(/^(.+) (\d+)$/) ?? [];
  const page = Number(number);
  if (book === 'manual') return <BookLink book="workshop" page={page}>the manual, page {page}</BookLink>;
  if (book === 'catalogue') return <BookLink book="parts" page={page}>the parts book, page {page}</BookLink>;
  if (book === "owner's manual") return <BookLink book="owner" page={page}>the owner's manual, page {page}</BookLink>;
  if (name in DRAWINGS) {
    const [file, words] = DRAWINGS[name];
    return car.has.photos ? <OutLink to={fileOf(car, `circuits/${file}.webp`)}>{words}</OutLink> : words;
  }
  if (name.startsWith('https://')) return <OutLink to={name}>{new URL(name).hostname.replace('www.', '')}</OutLink>;
  return KNOWN[name] ?? name;
}
