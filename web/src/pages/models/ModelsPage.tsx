import { use, useState } from 'react';
import { Link } from 'react-router';
import { useTitle } from '../../app/title';
import { TopBar } from '../../app/TopBar';
import { useCar } from '../../cars/car';
import { addressOf, type Family, loadFamily, meaningOf, nameOf, type Version } from '../../data/family';
import { SideView } from '../../features/family/SideView';
import { Swatches } from '../../features/family/Swatches';
import styles from './ModelsPage.module.css';

/** Every Taunus of the family, with the colours that it came in. */
export function ModelsPage() {
  const family = use(loadFamily());
  useTitle('Models');
  return (
    <main className={styles.page}>
      <TopBar className={styles.bar} />
      <div className={styles.list}>
        <header>
          <h1>Every Taunus of the family</h1>
          <p>
            Ford Argentina built 197,031 of them from 1974 to 1984, in four shapes. All four are here in 3D, in the colours that Ford sold. Pick a colour, then
            open the car.
          </p>
        </header>
        {family.groups.map(({ id, title, text }) => {
          const versions = family.versions.filter(({ group }) => group === id);
          return (
            <section key={id} aria-labelledby={id}>
              <h2 id={id}>{title}</h2>
              <p className="quiet">{text}</p>
              <div className={styles.cards}>
                {versions.map((version) => (
                  <Card key={version.id} family={family} version={version} />
                ))}
              </div>
            </section>
          );
        })}
        <footer className="quiet">
          Codes, names and tones come from the paint lists of Club Taunus Argentina and of taunus.xl.free.fr, and from Ford's parts catalogue. A tone on a screen is not a paint
          formula. The bodies other than yours are modelled from Ford's dimensioned side views and photos, so most outlines are right to about 2 to 5 cm.
        </footer>
      </div>
    </main>
  );
}

function Card({ family, version }: { family: Family; version: Version }) {
  const { factory } = useCar();
  const [colour, setColour] = useState(version.first);
  const paint = colour && family.colours[colour];
  return (
    <article className={styles.card}>
      {version.car && colour && (
        <Link className={styles.view} to={addressOf({ version, colour })} aria-label={`${version.name}, ${version.years}, in 3D`}>
          <SideView family={family} version={version} colour={colour} />
        </Link>
      )}
      <h3>
        {version.name} <span>{version.years}</span>
        {version.market && <span>{version.market}</span>}
        {factory?.version === version.id && <strong>Yours</strong>}
      </h3>
      <p>{version.engine}</p>
      <p className="quiet">{version.signs}</p>
      {version.colours.length > 0 && <Swatches family={family} version={version} chosen={colour} onChoose={(sold) => setColour(sold.colour)} />}
      {paint && (
        <p className={styles.paint}>
          {nameOf(paint)} <span className="quiet">{meaningOf(paint)}</span>
        </p>
      )}
      {version.car && colour && (
        <Link className={styles.open} to={addressOf({ version, colour })}>
          See it in 3D
        </Link>
      )}
      {version.like && <p className="quiet">Shown with the Argentine body. Lamps, badges and trim differ a little.</p>}
    </article>
  );
}
