import { Suspense, use, useEffect, useRef } from 'react';
import { loadJson } from '../../../data/json';
import { FILES, t } from '../../../lang';
import { OutLink } from '../../../ui/OutLink';
import styles from './Credits.module.css';

interface Credit {
  name: string;
  by: string;
  from: string;
  /** Its name, and an address behind it if one has to say that. */
  licence: string;
}

const LISTS = ['world/credits.json', 'world/cattle/credits.json'];
let credits: Promise<Credit[]> | null = null;
const load = () => (credits ??= Promise.all(LISTS.map((file) => loadJson<Credit[]>(FILES + file))).then((lists) => lists.flat()));

/** Who has made what of the countryside, and gives it to everybody. */
export function Credits({ onClose }: { onClose: () => void }) {
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const shown = dialog.current!;
    shown.showModal();
    return () => shown.close();
  }, []);
  return (
    <dialog ref={dialog} className={styles.credits} aria-label={t('Who made the countryside')} onCancel={onClose}>
      <header>
        <h2>{t('Who made the countryside')}</h2>
        <button type="button" aria-label={t('Close')} onClick={onClose}>
          ×
        </button>
      </header>
      <p className="quiet">{t('Sky, ground, bark, plants and cows are made from scans and models that these people share freely. Colours, sizes and movements were changed for this road.')}</p>
      <Suspense>
        <List />
      </Suspense>
    </dialog>
  );
}

function List() {
  return (
    <ul>
      {use(load()).map(({ name, by, from, licence }) => {
        const [title, address] = licence.split(' http');
        return (
          <li key={from}>
            <OutLink to={from}>{name}</OutLink> {by}, {address ? <OutLink to={`http${address}`}>{title}</OutLink> : title}
          </li>
        );
      })}
    </ul>
  );
}
