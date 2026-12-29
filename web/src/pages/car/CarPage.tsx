import { Suspense, use, useEffect, useLayoutEffect, useRef, useState } from 'react';
import { Outlet, useLocation, useSearchParams } from 'react-router';
import { useStore } from 'zustand';
import { Loading } from '../../app/Loading';
import { useTitle } from '../../app/title';
import { TopBar } from '../../app/TopBar';
import { useCar } from '../../cars/car';
import { setShown } from '../../cars/shown';
import { soldAs } from '../../data/family';
import { t } from '../../lang';
import { CoversContext } from '../../ui/covers';
import { keyOf } from '../../viewer/car/apart';
import type { CarViewer } from '../../viewer/car/car-viewer';
import { getCast } from '../../viewer/car/cast';
import { Covers } from '../../viewer/covers';
import { AboutPart } from './AboutPart';
import styles from './CarPage.module.css';
import { planPath, useGo, useViewer, ViewerContext, withPart } from './viewer';

/** The whole car in 3D, for the pages that show it: to look at, taken apart, for a diagnosis, and against Ford's. */
export function CarPage() {
  useTitle();
  const host = useRef<HTMLDivElement>(null);
  const [covers] = useState(() => new Covers());
  const [cast] = useState(getCast);
  useLayoutEffect(() => {
    cast.open(host.current!, covers);
    return () => cast.close();
  }, [cast, covers]);
  return (
    <div className={styles.page}>
      <div ref={host} />
      <CoversContext value={covers}>
        <Suspense fallback={<Coming />}>
          <OnStage />
        </Suspense>
        <Next />
      </CoversContext>
    </div>
  );
}

/** Instead of the first car, until that is there. */
function Coming() {
  const share = useStore(getCast().state, ({ coming }) => coming?.share ?? 0);
  return <Loading progress={share}>{share < 1 ? t('Loading the car… {share}%', { share: Math.round(share * 100) }) : t('Preparing the model…')}</Loading>;
}

/** While the next car comes, the one before stays in sight. A line along the top says that something is under way. */
function Next() {
  const coming = useStore(getCast().state, (state) => state.coming);
  if (!coming?.isNext) return null;
  return (
    <div className={styles.next} role="progressbar" aria-label={t('Loading the car… {share}%', { share: Math.round(coming.share * 100) })} aria-valuenow={Math.round(coming.share * 100)}>
      <div style={{ scale: `${(0.08 + 0.92 * coming.share).toFixed(3)} 1` }} />
    </div>
  );
}

/** The car in the address. React keeps the page as it is until that can be shown. */
function OnStage() {
  const car = useCar();
  const [address] = useSearchParams();
  const showroom = useLocation().pathname.split('/')[2] === 'models';
  // The cabins that Ford fitted to this body are only loaded once somebody wants to see one of its versions.
  const viewer = use(getCast().bring('first', car, showroom || !car.first || address.has('as'), address));
  return (
    <ViewerContext value={viewer}>
      <Entrance viewer={viewer} />
      <Controls />
    </ViewerContext>
  );
}

/** Comes before everything else that has to do with a new car. */
function Entrance({ viewer }: { viewer: CarViewer }) {
  useLayoutEffect(() => {
    getCast().enter('first', viewer);
    if (import.meta.env.DEV) Object.assign(window, { viewer }); // to try things out
  }, [viewer]);
  return null;
}

const TABS = ['', 'plans', 'diagnose', 'yours', 'compare', 'microphones', 'run', 'versus'] as const;

/** These show the owner's own car, whatever it is shown as elsewhere. */
const AS_IT_IS = ['compare', 'microphones'];

function Controls() {
  const car = useCar();
  const viewer = useViewer();
  const go = useGo();
  const [address, setAddress] = useSearchParams();
  const [, , here = ''] = useLocation().pathname.split('/');
  const tab = TABS.find((path) => path === here) ?? '';

  // Before the effects of what is on the tab, which show their own things on the car
  useLayoutEffect(() => viewer.start(tab || 'car'), [viewer, tab]);

  const sold = AS_IT_IS.includes(tab) ? null : soldAs(viewer.family, car, address);
  const [version, colour, trim] = [sold?.version, sold?.colour, sold?.trim];
  useLayoutEffect(() => {
    const now = version && colour ? { version, colour, trim } : null;
    viewer.showAs(now);
    if (!AS_IT_IS.includes(tab)) setShown(car.id, now);
  }, [viewer, car, tab, version, colour, trim]);

  useEffect(() => {
    viewer.answer({
      onPart: (part) => {
        if (here === 'models') return;
        const compared = tab === 'compare' && part && viewer.comparison?.about(part);
        if (compared) return go(`compare/${compared.id}`);
        // It was clicked, so the camera stays where it is.
        if (part || ['part', 'kind', 'whole'].some((name) => address.has(name))) setAddress((now) => withPart(now, part && keyOf(part)), { replace: true, state: { stay: true } });
      },
      onPlan: (plan, unit) => go(planPath(plan, unit)),
      onCompared: (id) => go(`compare/${id}`),
    });
  });

  return (
    <>
      <TopBar />
      {/* While these load, the car stays in sight. */}
      <main>
        <Suspense>
          <Outlet />
        </Suspense>
        <Suspense>
          <AboutPart onPlans={tab === 'plans'} />
        </Suspense>
      </main>
    </>
  );
}
