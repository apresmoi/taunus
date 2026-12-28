import { figure, t } from '../../lang';
import { Fragment, type ReactNode } from 'react';
import { fileOf, useCar } from '../../cars/car';
import { OutLink } from '../../ui/OutLink';
import { BookLink } from './BookLink';

const KNOWN: Record<string, string> = {
  general: t('general workshop knowledge'),
  photos: t('your photos'),
  noises: t('your recordings'),
  reference: t('an unrestored GT SP of 1983'),
  symmetry: t('the other side, which has to match'),
  straightness: t('the parts it is bolted to, which have to line up'),
};

/** Drawings that stand beside the circuits: their files, and what they are. */
const DRAWINGS: Record<string, [file: string, name: string]> = {
  diagram: ['club-general-diagram', t("Ford's general diagram")],
  'german diagram': ['german-tc2-heater-wipers-heated-window', t('a German diagram')],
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
  if (book === 'manual') return <BookLink book="workshop" page={page}>{t('the manual, page {page}', { page: figure(page) })}</BookLink>;
  if (book === 'catalogue') return <BookLink book="parts" page={page}>{t('the parts book, page {page}', { page: figure(page) })}</BookLink>;
  if (book === "owner's manual") return <BookLink book="owner" page={page}>{t("the owner's manual, page {page}", { page: figure(page) })}</BookLink>;
  if (name in DRAWINGS) {
    const [file, words] = DRAWINGS[name];
    return car.has.photos ? <OutLink to={fileOf(car, `circuits/${file}.webp`)}>{words}</OutLink> : words;
  }
  if (name.startsWith('https://')) return <OutLink to={name}>{new URL(name).hostname.replace('www.', '')}</OutLink>;
  return KNOWN[name] ?? name;
}
