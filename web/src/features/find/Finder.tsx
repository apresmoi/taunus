import { useEffect, useMemo, useRef, useState } from 'react';
import { useLocation, useNavigate } from 'react-router';
import { useCar } from '../../cars/car';
import { asShown } from '../../cars/shown';
import type { Car } from '../../cars/types';
import { classes } from '../../ui/classes';
import { t } from '../../lang';
import { useCover } from '../../ui/covers';
import { isNarrow } from '../../ui/narrow';
import { SearchField } from '../../ui/SearchField';
import { find, type Hit, type Kind, loadHits } from './hits';
import styles from './Finder.module.css';

const SHOWN = { first: 5, others: 3 }; // hits of a kind, before one asks for the rest

/** The one search: it finds figures, symptoms, parts, models and pages, by English and Spanish words. */
export function Finder() {
  const car = useCar();
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const onPlans = pathname.split('/')[2] === 'plans';
  const place = useRef<HTMLDivElement>(null);
  const field = useRef<HTMLInputElement>(null);
  const [found, setFound] = useState<{ car: Car; hits: Hit[] } | null>(null);
  const [text, setText] = useState('');
  const [open, setOpen] = useState(false);
  const [whole, setWhole] = useState<Kind | null>(null); // the kind of which all hits are shown
  const [chosen, setChosen] = useState(0);
  const hits = found?.car === car ? found.hits : null;
  const groups = useMemo(
    () => find(hits ?? [], text).map((group, index) => ({ ...group, shown: group.hits.slice(0, whole === group.kind ? undefined : index ? SHOWN.others : SHOWN.first) })),
    [hits, text, whole],
  );
  const shown = groups.flatMap((group) => group.shown);
  const asked = text.trim() !== '';

  useEffect(() => {
    const stop = new AbortController();
    const { signal } = stop;
    document.addEventListener('pointerdown', (event) => !place.current!.contains(event.target as Node) && setOpen(false), { signal });
    document.addEventListener(
      'keydown',
      (event) => {
        const typing = (event.target as HTMLElement).closest('input, textarea, [contenteditable]');
        if (!(event.key === '/' && !typing) && !(event.key === 'k' && (event.metaKey || event.ctrlKey))) return;
        event.preventDefault();
        field.current!.focus();
      },
      { signal },
    );
    return () => stop.abort();
  }, []);

  // Everything with a name is only fetched for somebody who looks for something, and anew when the car changes meanwhile.
  useEffect(() => {
    if (!open || hits) return;
    let isWanted = true;
    loadHits(car).then((all) => isWanted && setFound({ car, hits: all }), console.error);
    return () => {
      isWanted = false;
    };
  }, [open, hits, car]);

  const begin = () => setOpen(true);
  const shut = () => {
    setOpen(false);
    setText('');
    setWhole(null);
    field.current!.blur();
  };
  const go = ({ to, apart }: Hit) => {
    shut();
    navigate(asShown(onPlans && apart ? apart : to));
  };
  const type = (words: string) => {
    setText(words);
    setChosen(0);
    setWhole(null);
    begin();
  };
  return (
    <div ref={useCover(undefined, place)} className={classes(styles.finder, open && asked && styles.open)}>
      <SearchField
        ref={field}
        className={styles.field}
        label={t('Search for a part, a figure or a symptom')}
        placeholder={isNarrow() ? t('Part, figure or symptom') : t('Find a part, a figure, a symptom')}
        enterKeyHint="search"
        autoComplete="off"
        spellCheck={false}
        value={text}
        onChange={(event) => type(event.target.value)}
        onFocus={begin}
        onKeyDown={(event) => {
          if (event.key === 'Enter' && shown[chosen]) go(shown[chosen]);
          if (event.key === 'Escape') shut();
          if (event.key !== 'ArrowDown' && event.key !== 'ArrowUp') return;
          event.preventDefault();
          setChosen(Math.max(0, Math.min(shown.length - 1, chosen + (event.key === 'ArrowDown' ? 1 : -1))));
        }}
      />
      {open && asked && (
        <div className={styles.results}>
          {groups.map(({ kind, title, hits: all, shown: these }) => (
            <section key={kind} aria-label={title}>
              <h3>{title}</h3>
              {these.map((hit) => (
                <button key={hit.to + hit.name} type="button" data-chosen={hit === shown[chosen] || undefined} onClick={() => go(hit)}>
                  <span>
                    {hit.name}
                    {hit.more && <small>{hit.more}</small>}
                  </span>
                  {hit.note && <b data-figure={kind === 'answer' || undefined}>{hit.note}</b>}
                </button>
              ))}
              {all.length > these.length && (
                <button type="button" className={styles.more} onClick={() => setWhole(kind)}>
                  {t('Show {n} more', { n: all.length - these.length })}
                </button>
              )}
            </section>
          ))}
          {!groups.length && <p>{hits ? t('Nothing with these words. Try fewer, in English or Spanish.') : t('Looking…')}</p>}
        </div>
      )}
    </div>
  );
}
