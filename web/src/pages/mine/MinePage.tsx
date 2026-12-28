import { type ReactNode, use } from 'react';
import { Link } from 'react-router';
import { Lost } from '../../app/Lost';
import { useTitle } from '../../app/title';
import { TopBar } from '../../app/TopBar';
import { fileOf, useCar } from '../../cars/car';
import { loadAlignment } from '../../data/alignment';
import { type Finding, loadMine } from '../../data/mine';
import { loadRecordings, Recording } from '../../features/mine/Recording';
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
  useTitle('My car');
  const at = `/${car.id}`;
  const level = (wanted: Finding['level']) => findings.filter((finding) => finding.level === wanted);
  return (
    <>
      <TopBar />
      <main className={styles.page}>
        <div className={styles.list}>
          <header>
            <h1>My car</h1>
            <p>What your photos, recordings and measurements show. It is only on this computer, and not on the public website.</p>
          </header>
          <div className={styles.cards}>
            <Card title="Look at these first" more={{ to: `${at}/diagnose`, name: `All ${findings.length} findings` }}>
              <ul>
                {[...level('urgent'), ...level('soon').filter(({ from }) => from)].map(({ id, title, level: urgency }) => (
                  <li key={id} className={urgency === 'urgent' ? styles.urgent : undefined}>
                    <Link to={`${at}/diagnose/seen/${id}`}>{title}</Link>
                  </li>
                ))}
              </ul>
            </Card>
            {recordings.length > 0 && (
              <Card title="Its noises" more={{ to: `${at}/engine/noises`, name: `All ${recordings.length} recordings, on the engine` }}>
                {recordings.slice(0, LOUDEST).map(({ id }) => (
                  <Recording key={id} id={id} named />
                ))}
              </Card>
            )}
            {alignment && (
              <Card title="Against what Ford built" more={{ to: `${at}/compare`, name: `Lay the car over Ford's, with ${alignment.changes.length} changes` }}>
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
              <Card title="Making the engine run well" more={{ to: `${at}/tune`, name: 'Go on with the next check' }}>
                <p>Step by step from the fuel hoses to the mixture. Your readings are kept in this browser.</p>
              </Card>
            )}
            {car.has.scan && (
              <Card title="The engine bay" more={{ to: `${at}/engine`, name: 'Open the scan' }}>
                <p>Put together from your photos: every hose as it lies, and where each noise comes from.</p>
                {car.has.photos && <img src={fileOf(car, 'private/photos/thumbs/20261224_161433.jpg')} alt="" loading="lazy" onError={(event) => event.currentTarget.remove()} />}
              </Card>
            )}
            {car.has.cabin && (
              <Card title="The cabin" more={{ to: `${at}/inside`, name: 'Look around' }}>
                <p>Your photos from the inside, as a room to look around in. The dashboard is also in the 3D car.</p>
                <Link to={`${at}?look=dashboard`}>The dashboard in 3D</Link>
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
