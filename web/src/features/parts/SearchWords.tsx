import { useState } from 'react';
import type { SearchEntry, Size, Sizes } from '../../data/search';
import { CopyButton } from '../../ui/CopyButton';
import { OutLink } from '../../ui/OutLink';
import { SearchField } from '../../ui/SearchField';
import styles from './SearchWords.module.css';

/** Where to look, and the address of a search there. */
const PLACES: [name: string, address: string][] = [
  ['MercadoLibre', 'https://www.mercadolibre.com.ar/jm/search?as_word='],
  ['Google', 'https://www.google.com/search?q='],
  ['Pictures', 'https://www.google.com/search?udm=2&q='],
];
/** What stands before a size, by how surely it is known. */
const SURE: Record<Size['sure'], string> = { measured: '', book: '', usual: 'usually ', guess: 'perhaps ' };

/** Looks for a part in shops and on the web: with which words, where, and what to compare before buying. */
export function SearchWords({ entry: { shops, web = [], numbers = [], compare, size } }: { entry: SearchEntry }) {
  const [first, ...others] = [...shops, ...web, ...numbers.map(({ number }) => number)];
  const [words, setWords] = useState(first);
  const addressIn = (place: string) => place + encodeURIComponent(words.trim());
  return (
    <>
      <h4>Search for it</h4>
      <SearchField
        label="Words to search with"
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
          <span className="quiet">Or with </span>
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
  const lines = ([['Inside', sizes.inside], ['Outside', sizes.outside], ['Length', sizes.length]] as const).flatMap(([name, size]) => (size ? [{ name, ...size }] : []));
  return (
    <>
      <h4>What to buy</h4>
      <p>{carries ? `${what}, for ${carries}` : what}</p>
      {lines.length > 0 && (
        <ul>
          {lines.map(({ name, mm, sure, how }) => (
            <li key={name}>
              {name}: <b>{`${SURE[sure]}${mm} mm`}</b> <span className="quiet">{how}</span>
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
