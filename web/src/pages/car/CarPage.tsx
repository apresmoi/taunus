import { Suspense, useEffect, useLayoutEffect, useRef, useState } from 'react';
import { Outlet, useLocation, useSearchParams } from 'react-router';
import { Failure } from '../../app/Failed';
import { Loading } from '../../app/Loading';
import { useTitle } from '../../app/title';
import { TopBar } from '../../app/TopBar';
import { useCar } from '../../cars/car';
import { setShown } from '../../cars/shown';
import { Failing } from '../../data/failing';
import { soldAs } from '../../data/family';
import { t } from '../../lang';
import { CoversContext } from '../../ui/covers';
import { keyOf } from '../../viewer/car/apart';
import { CarViewer } from '../../viewer/car/car-viewer';
import { Covers } from '../../viewer/covers';
import { AboutPart } from './AboutPart';
import styles from './CarPage.module.css';
import { planPath, useGo, useViewer, ViewerContext, withPart } from './viewer';

/** The whole car in 3D, for the pages that show it: to look at, taken apart, for a diagnosis, and against Ford's. */
export function CarPage() {
  const car = useCar();
  useTitle();
  const host = useRef<HTMLDivElement>(null);
  const [covers] = useState(() => new Covers());
  const [viewer, setViewer] = useState<CarViewer | null>(null);
  const [progress, setProgress] = useState(0);
  const [failure, setFailure] = useState<string | null>(null);
  // The cabins that Ford fitted to this body are only loaded once somebody wants to see one of its versions.
  const [address] = useSearchParams();
  const wanted = !car.first || address.has('as');
  const [asSold, setAsSold] = useState(wanted);
  if (wanted && !asSold) setAsSold(true);
  useEffect(() => {
    const stop = new AbortController();
    CarViewer.load({ host: host.current!, car, asSold, covers, onProgress: setProgress, signal: stop.signal }).then((loaded) => {
      setViewer(loaded);
      if (import.meta.env.DEV) Object.assign(window, { viewer: loaded }); // to try things out
    }, (error) => {
      if (stop.signal.aborted) return;
      console.error(error);
      setFailure(error instanceof Failing ? error.message : t('The car could not be loaded.'));
    });
    return () => {
      stop.abort();
      setViewer(null);
    };
  }, [car, asSold, covers]);

  return (
    <div className={styles.page}>
      <div ref={host} />
      {failure && <Failure>{failure}</Failure>}
      {!viewer && !failure && <Loading progress={progress}>{progress < 1 ? t('Loading the car… {share}%', { share: Math.round(progress * 100) }) : t('Preparing the model…')}</Loading>}
      {viewer && (
        <CoversContext value={covers}>
          <ViewerContext value={viewer}>
            <Controls />
          </ViewerContext>
        </CoversContext>
      )}
    </div>
  );
}

const TABS = ['', 'plans', 'diagnose', 'yours', 'compare', 'microphones', 'run'] as const;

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
