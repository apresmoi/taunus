import { useEffect, useState } from 'react';
import { Link } from 'react-router';
import { ownCar, useCar } from '../../cars/car';
import { asShown, useSold } from '../../cars/shown';
import { fullName, meaningOf, nameOf, trimOf } from '../../data/family';
import { t } from '../../lang';
import { useDress } from './Colours';
import { Note, useHeld } from './Dock';
import { versusAddress } from './versus/address';
import { useViewer } from './viewer';
import styles from './WhichCar.module.css';

/**
 * Which car this is, in which paint and with which upholstery. It says as much about each of them, in the same place and in
 * the same size, so that nothing jumps when another one comes.
 */
export function WhichCar() {
  const { family } = useViewer();
  const { id, name, year, first, has } = useCar();
  const sold = useSold();
  const dress = useDress();
  const trim = sold && trimOf(family, sold);
  const paint = sold && family.colours[sold.colour];
  const back = has.mine ? t('Back to yours') : t('Back to black');
  return (
    <Note className={styles.card}>
      <p>
        <strong>{sold ? `${fullName(family, sold.version)}, ${[sold.version.market, sold.version.years].filter(Boolean).join(' ')}` : `${name}, ${year}`}</strong>
        <small>
          <span>{paint ? [nameOf(paint), meaningOf(paint)].filter(Boolean).join(', ') : has.mine ? t('Your car as it is, black with a red pearl') : t('Black with a red pearl')}</span>
          {trim && <span>{t('Upholstery: {name} ({code})', { name: trim.name, code: trim.code })}</span>}
        </small>
      </p>
      <span className={styles.others} data-widest={[t('All models'), back].join('\n')}>
        {first && sold ? (
          <button type="button" onClick={() => dress(null)}>
            {back}
          </button>
        ) : (
          <Link to={asShown(`/${id}/models`)}>{t('All models')}</Link>
        )}
      </span>
      <Link to={sold ? versusAddress(sold) : `/${id}/versus`}>{t('Compare')}</Link>
      <HowToMove />
    </Note>
  );
}

/** Whether somebody has moved a car on this visit, and so knows how. */
let isKnown = false;

/** For newcomers, with any car. */
function HowToMove() {
  const [wasKnown] = useState(() => isKnown);
  const isHeld = useHeld();
  const { id } = useCar();
  useEffect(() => {
    isKnown ||= isHeld;
  }, [isHeld]);
  if (wasKnown || isHeld) return null;
  return (
    <p className={styles.how}>
      <span className={styles.mouse}>{t('Drag to turn, scroll to zoom, Shift-drag to move. Click a part to see what it is.')}</span>
      <span className={styles.touch}>{t('Drag to turn, pinch to zoom, two fingers to move. Tap a part to see what it is.')}</span>{' '}
      {!ownCar && <Link to={asShown(`/${id}/models`)}>{t('Is yours another one? Choose it')}</Link>}
    </p>
  );
}
