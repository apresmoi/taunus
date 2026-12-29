import { Link, useSearchParams } from 'react-router';
import { useCar } from '../../cars/car';
import { asShown, useSold } from '../../cars/shown';
import { askFor, nameOf, type Sold, trimOf, trimsOf } from '../../data/family';
import { Swatches } from '../../features/family/Swatches';
import { Trims } from '../../features/family/Trims';
import { t } from '../../lang';
import { Choice, Menu } from '../../ui/Menu';
import styles from './Colours.module.css';
import { useViewer } from './viewer';

/** Changes what the address says about the version and the paint. The part that is chosen stays. */
export function useDress(): (sold: Sold | null) => void {
  const [, setAddress] = useSearchParams();
  return (sold) =>
    setAddress(
      (now) => {
        const next = new URLSearchParams(now);
        for (const key of ['as', 'colour', 'trim']) next.delete(key);
        if (sold) Object.entries(askFor(sold)).forEach(([key, value]) => next.set(key, value));
        return next;
      },
      { replace: true, state: { stay: true } },
    );
}

/** The menu with every paint that Ford sold on this body, by the version that had it. */
export function Colours() {
  const { family } = useViewer();
  const { id, first, factory, has } = useCar();
  const sold = useSold();
  const change = useDress();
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
              <Swatches family={family} version={one} chosen={one.id === version ? colour! : null} onChoose={(next) => change({ ...next, trim: one.id === version ? sold!.trim : undefined })} />
              {one.id === version && <Trims trims={trimsOf(family.trims, one)} chosen={trimOf(family, sold!)} onChoose={(trim) => change({ ...sold!, trim })} />}
            </section>
          ))}
        <Link to={asShown(`/${id}/models`)}>{t('All models')}</Link>
      </div>
    </Menu>
  );
}
