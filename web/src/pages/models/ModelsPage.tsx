import { use, useState } from 'react';
import { Link } from 'react-router';
import { useTitle } from '../../app/title';
import { TopBar } from '../../app/TopBar';
import { useCar } from '../../cars/car';
import { addressOf, type Family, loadFamily, meaningOf, nameOf, type Version } from '../../data/family';
import { ownTaunus, setOwnTaunus } from '../../data/own-taunus';
import { SideView } from '../../features/family/SideView';
import { Swatches } from '../../features/family/Swatches';
import { t } from '../../lang';
import styles from './ModelsPage.module.css';

/** Every Taunus of the family, with the colours that it came in. */
export function ModelsPage() {
  const family = use(loadFamily());
  const [own, setOwn] = useState(ownTaunus);
  useTitle(t('Models'));
  const choose = (address: string | null) => {
    setOwnTaunus(address);
    setOwn(address);
  };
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
                    <Card key={version.id} family={family} version={version} own={own} onOwn={choose} />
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

/** `own` is the address of the visitor's own Taunus, if one was chosen. */
function Card({ family, version, own, onOwn }: { family: Family; version: Version; own: string | null; onOwn: (address: string | null) => void }) {
  const { factory } = useCar();
  const isOwn = own?.includes(`as=${version.id}&`) ?? false;
  const [colour, setColour] = useState((isOwn && new URLSearchParams(own!.split('?')[1]).get('colour')) || version.first);
  const paint = colour && family.colours[colour];
  const choose = (next: string) => {
    setColour(next);
    if (isOwn) onOwn(addressOf({ version, colour: next }));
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
            <button type="button" aria-pressed={isOwn} onClick={() => onOwn(isOwn ? null : addressOf({ version, colour }))}>
              {isOwn ? t('Not mine after all') : t('This is my Taunus')}
            </button>
          )}
        </p>
      )}
      {version.like && <p className="quiet">{t('Shown with the Argentine body. Lamps, badges and trim differ a little.')}</p>}
    </article>
  );
}
