import { useState } from 'react';
import type { SearchEntry, Size, Sizes } from '../../data/search';
import { figure, t } from '../../lang';
import { CopyButton } from '../../ui/CopyButton';
import { OutLink } from '../../ui/OutLink';
import { SearchField } from '../../ui/SearchField';
import styles from './SearchWords.module.css';

/** Where to look, and the address of a search there. */
const PLACES: [name: string, address: string][] = [
  ['MercadoLibre', 'https://www.mercadolibre.com.ar/jm/search?as_word='],
  ['Google', 'https://www.google.com/search?q='],
  [t('Pictures'), 'https://www.google.com/search?udm=2&q='],
];

/** A size, and how surely it is known. */
export function inWords({ mm, sure }: Size): string {
  const size = `${figure(mm, Number.isInteger(mm) ? 0 : 1)} mm`;
  return sure === 'usual' ? t('usually {size}', { size }) : sure === 'guess' ? t('about {size}', { size }) : size;
}

/** Looks for a part in shops and on the web: with which words, where, and what to compare before buying. */
export function SearchWords({ entry: { shops, web = [], numbers = [], compare, size } }: { entry: SearchEntry }) {
  const [first, ...others] = [...shops, ...web, ...numbers.map(({ number }) => number)];
  const [words, setWords] = useState(first);
  const addressIn = (place: string) => place + encodeURIComponent(words.trim());
  return (
    <>
      <h4>{t('Search for it')}</h4>
      <SearchField
        label={t('Words to search with')}
        value={words}
        onChange={(event) => setWords(event.target.value)}
        onKeyDown={(event) => {
          if (event.key === 'Enter') window.open(addressIn(PLACES[0][1]), '_blank', 'noreferrer');
        }}
      />
      <p className={styles.places}>
        {PLACES.map(([name, address]) => (
          <OutLink key={name} to={addressIn(address)}>
            {name}
          </OutLink>
        ))}
      </p>
      {others.length > 0 && (
        <p className={styles.others}>
          <span className="quiet">{t('Or with')} </span>
          {others.map((other) => (
            <button key={other} type="button" aria-pressed={other === words} onClick={() => setWords(other)}>
              {other}
            </button>
          ))}
        </p>
      )}
      {compare && <p className={styles.compare}>{compare}</p>}
      {size && <WhatToBuy size={size} />}
    </>
  );
}

/** For what is sold by its size, such as a hose. */
function WhatToBuy({ size: { what, carries, ends, ask, compare, ...sizes } }: { size: Sizes }) {
  const lines = ([[t('Inside'), sizes.inside], [t('Outside'), sizes.outside], [t('Length'), sizes.length]] as const).flatMap(([name, size]) => (size ? [{ name, ...size }] : []));
  return (
    <>
      <h4>{t('What to buy')}</h4>
      <p>{carries ? t('{what}, for {contents}', { what, contents: carries }) : what}</p>
      {lines.length > 0 && (
        <ul>
          {lines.map(({ name, ...size }) => (
            <li key={name}>
              {name}: <b>{inWords(size)}</b> <span className="quiet">{size.how}</span>
            </li>
          ))}
        </ul>
      )}
      {ends && <p>{ends}</p>}
      {ask && (
        <p>
          «{ask}» <CopyButton text={ask} className={styles.copy} />
        </p>
      )}
      {compare && <p>{compare}</p>}
    </>
  );
}
