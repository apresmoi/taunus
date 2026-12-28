import { type ReactNode, use } from 'react';
import { Link } from 'react-router';
import { Lost } from '../../app/Lost';
import { useTitle } from '../../app/title';
import { TopBar } from '../../app/TopBar';
import { fileOf, useCar } from '../../cars/car';
import { loadAlignment } from '../../data/alignment';
import { type Finding, loadMine } from '../../data/mine';
import { loadRecordings, Recording } from '../../features/mine/Recording';
import { t } from '../../lang';
import styles from './MinePage.module.css';

const LOUDEST = 3; // recordings to have at hand

/** Everything about the owner's own car. This page is only on the owner's computer. */
export function MinePage() {
  return useCar().has.mine ? <Overview /> : <Lost />;
}

function Overview() {
  const car = useCar();
  const { findings } = use(loadMine(car));
  const alignment = use(loadAlignment(car));
  const recordings = use(loadRecordings(car));
  useTitle(t('My car'));
  const at = `/${car.id}`;
  const level = (wanted: Finding['level']) => findings.filter((finding) => finding.level === wanted);
  return (
    <>
      <TopBar />
      <main className={styles.page}>
        <div className={styles.list}>
          <header>
            <h1>{t('My car')}</h1>
            <p>{t('What your photos, recordings and measurements show. It is only on this computer, and not on the public website.')}</p>
          </header>
          <div className={styles.cards}>
            <Card title={t('Look at these first')} more={{ to: `${at}/diagnose`, name: t('All {n} findings', { n: findings.length }) }}>
              <ul>
                {[...level('urgent'), ...level('soon').filter(({ from }) => from)].map(({ id, title, level: urgency }) => (
                  <li key={id} className={urgency === 'urgent' ? styles.urgent : undefined}>
                    <Link to={`${at}/diagnose/seen/${id}`}>{title}</Link>
                  </li>
                ))}
              </ul>
            </Card>
            {recordings.length > 0 && (
              <Card title={t('Its noises')} more={{ to: `${at}/engine/noises`, name: t('All {n} recordings, on the engine', { n: recordings.length }) }}>
                {recordings.slice(0, LOUDEST).map(({ id }) => (
                  <Recording key={id} id={id} named />
                ))}
              </Card>
            )}
            {alignment && (
              <Card title={t('Against what Ford built')} more={{ to: `${at}/compare`, name: t("Lay the car over Ford's, with {n} changes", { n: alignment.changes.length }) }}>
                <dl>
                  {alignment.lines.map(({ id, title, far }) => (
                    <div key={id}>
                      <dt>
                        <Link to={`${at}/compare/${id}`}>{title}</Link>
                      </dt>
                      <dd>{far}</dd>
                    </div>
                  ))}
                </dl>
              </Card>
            )}
            {car.has.tuning && (
              <Card title={t('Making the engine run well')} more={{ to: `${at}/tune`, name: t('Go on with the next check') }}>
                <p>{t('Step by step from the fuel hoses to the mixture. Your readings are kept in this browser.')}</p>
              </Card>
            )}
            {car.has.scan && (
              <Card title={t('The engine bay')} more={{ to: `${at}/engine`, name: t('Open the scan') }}>
                <p>{t('Put together from your photos: every hose as it lies, and where each noise comes from.')}</p>
                {car.has.photos && <img src={fileOf(car, 'private/photos/thumbs/20261224_161433.jpg')} alt="" loading="lazy" onError={(event) => event.currentTarget.remove()} />}
              </Card>
            )}
            {car.has.cabin && (
              <Card title={t('The cabin')} more={{ to: `${at}/inside`, name: t('Look around') }}>
                <p>{t('Your photos from the inside, as a room to look around in. The dashboard is also in the 3D car.')}</p>
                <Link to={`${at}?look=dashboard`}>{t('The dashboard in 3D')}</Link>
              </Card>
            )}
          </div>
        </div>
      </main>
    </>
  );
}

function Card({ title, more, children }: { title: string; more: { to: string; name: string }; children: ReactNode }) {
  return (
    <section className={styles.card}>
      <h2>{title}</h2>
      {children}
      <Link className={styles.more} to={more.to}>
        {more.name} ›
      </Link>
    </section>
  );
}
