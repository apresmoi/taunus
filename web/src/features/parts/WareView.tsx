import type { Ware } from '../../data/shop';
import { CopyButton } from '../../ui/CopyButton';
import { OutLink } from '../../ui/OutLink';
import { longDay } from '../../ui/words';
import { Remarks } from '../mine/Remarks';
import { Picture } from '../photos/Picture';
import styles from './WareView.module.css';

/** How surely something is for this car, as its owner reads it. */
const FITS = { certain: 'Fits', likely: 'Should fit', ask: 'Compare first' };

/** Something that a shop sells, on a line that unfolds. */
export function WareView({ ware, remarks }: { ware: Ware; remarks?: string[] }) {
  const sizes = Object.entries(ware.sizes);
  return (
    <details className={styles.ware}>
      <summary>
        {ware.photo && <Picture file={`shop/${ware.photo}`} lazy />}
        <span>
          <b>{[ware.maker, ware.code].filter(Boolean).join(' ')}</b>
          <br />
          {ware.name}
        </span>
        <small className={styles[ware.fits]}>{FITS[ware.fits]}</small>
      </summary>
      <p>{ware.why}</p>
      <Remarks of={remarks} />
      {sizes.length > 0 && (
        <ul>
          {sizes.map(([what, size]) => (
            <li key={what}>
              {what}: <b>{size}</b>
            </li>
          ))}
        </ul>
      )}
      <p className="quiet">
        <OutLink to={ware.url}>{ware.shop}</OutLink>, read on {longDay(ware.seen)}.
      </p>
      <CopyButton text={ware.code}>{`Copy ${ware.code}`}</CopyButton>
    </details>
  );
}
