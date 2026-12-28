import { Link, useSearchParams } from 'react-router';
import { useCar } from '../../cars/car';
import { meaningOf, nameOf, type Sold, soldAs } from '../../data/family';
import { Swatches } from '../../features/family/Swatches';
import { t } from '../../lang';
import { Choice, Menu } from '../../ui/Menu';
import styles from './Colours.module.css';
import { Note } from './Dock';
import { useCarState, useViewer } from './viewer';

/** What the address says about the version and the paint, and how to change that. The part that is chosen stays. */
function useSold(): [Sold | null, (sold: Sold | null) => void] {
  const car = useCar();
  const { family } = useViewer();
  const [address, setAddress] = useSearchParams();
  const change = (sold: Sold | null) =>
    setAddress(
      (now) => {
        const next = new URLSearchParams(now);
        next.delete('as');
        next.delete('colour');
        if (sold) next.set('as', sold.version.id);
        if (sold) next.set('colour', sold.colour);
        return next;
      },
      { replace: true, state: { stay: true } },
    );
  return [soldAs(family, car, address), change];
}

/** The menu with every paint that Ford sold on this body, by the version that had it. */
export function Colours() {
  const { family } = useViewer();
  const { id, first, factory, has } = useCar();
  const [sold, change] = useSold();
  const [version, colour] = [sold?.version.id, sold?.colour];
  return (
    <Menu name={t('Colours')} lit={Boolean(first && sold)}>
      <div className={styles.versions}>
        {first && <Choice onChoose={() => change(null)}>{has.mine ? t('Your car as it is, black with a red pearl') : t('Black with a red pearl')}</Choice>}
        {factory && (
          <Choice onChoose={() => change({ version: family.versions.find((one) => one.id === factory.version)!, colour: factory.colour })}>
            {t('Your car as it left the factory, {colour}', { colour: nameOf(family.colours[factory.colour]) })}
          </Choice>
        )}
        {family.versions
          .filter(({ car }) => car === id)
          .map((one) => (
            <section key={one.id}>
              <h3>
                {one.name} <span>{[one.market, one.years].filter(Boolean).join(', ')}</span>
              </h3>
              <Swatches family={family} version={one} chosen={one.id === version ? colour! : null} onChoose={change} />
            </section>
          ))}
        <Link to="models">{t('All models')}</Link>
      </div>
    </Menu>
  );
}

/** What the car is shown as, unless it is just the one that greets people. */
export function ShownAs() {
  const { family } = useViewer();
  const { first, has } = useCar();
  const sold = useCarState((state) => state.sold);
  const [, change] = useSold();
  if (!sold) return null;
  const { version, colour } = sold;
  const paint = family.colours[colour];
  return (
    <Note className={styles.shown}>
      <p>
        <strong>
          {version.market ? version.name : `${version.name}, ${version.years}`}
          {version.market && `, ${version.market} ${version.years}`}
        </strong>{' '}
        {nameOf(paint)} <span className="quiet">{meaningOf(paint)}</span>
      </p>
      {first ? (
        <button type="button" onClick={() => change(null)}>
          {has.mine ? t('Back to yours') : t('Back to black')}
        </button>
      ) : (
        <Link to="models">{t('All models')}</Link>
      )}
    </Note>
  );
}
