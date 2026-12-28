import { use, useState } from 'react';
import { Link } from 'react-router';
import { useTitle } from '../../app/title';
import { TopBar } from '../../app/TopBar';
import { useCar } from '../../cars/car';
import { addressOf, type Family, loadFamily, meaningOf, nameOf, type Version } from '../../data/family';
import { addressOfOwn, keep, newOwn, type OwnTaunus, useOwn } from '../../data/own-taunus';
import { SideView } from '../../features/family/SideView';
import { Swatches } from '../../features/family/Swatches';
import { t } from '../../lang';
import styles from './ModelsPage.module.css';

/** Every Taunus of the family, with the colours that it came in. */
export function ModelsPage() {
  const family = use(loadFamily());
  const own = useOwn((state) => state.own);
  useTitle(t('Models'));
  return (
    <>
      <TopBar />
      <main className={styles.page}>
        <div className={styles.list}>
          <header>
            <h1>{t('Every Taunus of the family')}</h1>
            <p>{t('Ford Argentina built 197,031 of them from 1974 to 1984, in four shapes. All four are here in 3D, in the colours that Ford sold. Pick a colour, then open the car.')}</p>
            <nav className={styles.shapes} aria-label={t('Shapes')}>
              {family.groups.map(({ id, title }) => {
                const first = family.versions.find((version) => version.group === id && version.car);
                return (
                  <button key={id} type="button" onClick={() => document.getElementById(id)!.scrollIntoView({ behavior: 'smooth' })}>
                    {first && <SideView family={family} version={first} colour={first.first!} />}
                    {title}
                  </button>
                );
              })}
            </nav>
          </header>
          {family.groups.map(({ id, title, text }) => {
            const versions = family.versions.filter(({ group }) => group === id);
            return (
              <section key={id} aria-labelledby={id}>
                <h2 id={id}>{title}</h2>
                <p className="quiet">{text}</p>
                <div className={styles.cards}>
                  {versions.map((version) => (
                    <Card key={version.id} family={family} version={version} own={own} />
                  ))}
                </div>
              </section>
            );
          })}
          <footer className="quiet">
            {t("Codes, names and tones come from the paint lists of Club Taunus Argentina and of taunus.xl.free.fr, and from Ford's parts catalogue. A tone on a screen is not a paint formula.")}{' '}
            {t("The black coupé is modelled from a real car. The other bodies come from Ford's dimensioned side views and photos, so most of their outlines are right to about 2 to 5 cm.")}
          </footer>
        </div>
      </main>
    </>
  );
}

/** `own` is the visitor's own Taunus, if one was chosen. */
function Card({ family, version, own }: { family: Family; version: Version; own: OwnTaunus | null }) {
  const { factory } = useCar();
  const isOwn = own?.version === version.id;
  const [colour, setColour] = useState((isOwn && typeof own.paint === 'string' && own.paint) || version.first);
  const paint = colour && family.colours[colour];
  // Another version keeps what was painted on it.
  const makeOwn = (paint: string) => keep({ ...(own ?? newOwn('', '', '')), car: version.car!, version: version.id, paint });
  const choose = (next: string) => {
    setColour(next);
    if (isOwn) makeOwn(next);
  };
  return (
    <article className={styles.card}>
      {version.car && colour && (
        <Link className={styles.view} to={addressOf({ version, colour })} aria-label={t('{version}, {years}, in 3D', { version: version.name, years: version.years })}>
          <SideView family={family} version={version} colour={colour} />
        </Link>
      )}
      <h3>
        {version.name} <span>{version.years}</span>
        {version.market && <span>{version.market}</span>}
        {(isOwn || factory?.version === version.id) && <strong>{t('Yours')}</strong>}
      </h3>
      <p>{version.engine}</p>
      <p className="quiet">{version.signs}</p>
      {version.colours.length > 0 && <Swatches family={family} version={version} chosen={colour} onChoose={(sold) => choose(sold.colour)} />}
      {paint && (
        <p className={styles.paint}>
          {nameOf(paint)} <span className="quiet">{meaningOf(paint)}</span>
        </p>
      )}
      {version.car && colour && (
        <p className={styles.open}>
          <Link to={addressOf({ version, colour })}>{t('See it in 3D')}</Link>
          {!factory && (
            <button type="button" aria-pressed={isOwn} onClick={() => (isOwn ? keep(null) : makeOwn(colour))}>
              {isOwn ? t('Not mine after all') : t('This is my Taunus')}
            </button>
          )}
        </p>
      )}
      {isOwn && <Link to={addressOfOwn(own, 'yours')}>{t('Make it look like yours: paint, rust, seats')}</Link>}
      {version.like && <p className="quiet">{t('Shown with the Argentine body. Lamps, badges and trim differ a little.')}</p>}
    </article>
  );
}
