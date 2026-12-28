import { Suspense, useEffect, useLayoutEffect, useRef, useState } from 'react';
import { Outlet, useLocation, useSearchParams } from 'react-router';
import { Failure } from '../../app/Failed';
import { Loading } from '../../app/Loading';
import { useTitle } from '../../app/title';
import { TopBar } from '../../app/TopBar';
import { useCar } from '../../cars/car';
import { Failing } from '../../data/failing';
import { CoversContext } from '../../ui/covers';
import { Tabs } from '../../ui/Tabs';
import { keyOf } from '../../viewer/car/apart';
import { CarViewer } from '../../viewer/car/car-viewer';
import { Covers } from '../../viewer/covers';
import { AboutPart } from './AboutPart';
import styles from './CarPage.module.css';
import { Finder } from './Finder';
import { planPath, useGo, useViewer, ViewerContext, withPart } from './viewer';

/** The whole car in 3D, with four things to do with it. */
export function CarPage() {
  const car = useCar();
  useTitle();
  const host = useRef<HTMLDivElement>(null);
  const [covers] = useState(() => new Covers());
  const [viewer, setViewer] = useState<CarViewer | null>(null);
  const [progress, setProgress] = useState(0);
  const [failure, setFailure] = useState<string | null>(null);
  useEffect(() => {
    const stop = new AbortController();
    CarViewer.load({ host: host.current!, car, covers, onProgress: setProgress, signal: stop.signal }).then(setViewer, (error) => {
      if (stop.signal.aborted) return;
      console.error(error);
      setFailure(error instanceof Failing ? error.message : 'The car could not be loaded.');
    });
    return () => {
      stop.abort();
      setViewer(null);
    };
  }, [car, covers]);

  return (
    <main className={styles.page}>
      <div ref={host} />
      {failure && <Failure>{failure}</Failure>}
      {!viewer && !failure && <Loading progress={progress}>{progress < 1 ? `Loading the car… ${Math.round(progress * 100)}%` : 'Preparing the model…'}</Loading>}
      {viewer && (
        <CoversContext value={covers}>
          <ViewerContext value={viewer}>
            <Controls />
          </ViewerContext>
        </CoversContext>
      )}
    </main>
  );
}

const TABS = [
  { path: '', name: 'Whole car' },
  { path: 'plans', name: 'Floor plans', needs: 'plans' },
  { path: 'diagnose', name: 'Diagnose', needs: 'guide' },
  { path: 'compare', name: 'Compare', needs: 'alignment' },
] as const;

/** Not among the tabs, because it is only of use after a new recording. The engine page leads there. */
const MICROPHONES = { path: 'microphones' } as const;

function Controls() {
  const car = useCar();
  const viewer = useViewer();
  const go = useGo();
  const [address, setAddress] = useSearchParams();
  const [, , here = ''] = useLocation().pathname.split('/');
  const tabs = TABS.filter((entry) => !('needs' in entry) || car.has[entry.needs]);
  const { path: tab } = [...TABS, MICROPHONES].find(({ path }) => path === here) ?? TABS[0];

  // Before the effects of what is on the tab, which show their own things on the car
  useLayoutEffect(() => viewer.start(tab || 'car'), [viewer, tab]);

  useEffect(() => {
    viewer.answer({
      onPart: (part) => {
        const compared = tab === 'compare' && part && viewer.comparison?.about(part);
        if (compared) return go(`compare/${compared.id}`);
        // It was clicked, so the camera stays where it is.
        if (part || address.has('part') || address.has('kind')) setAddress((now) => withPart(now, part && keyOf(part)), { replace: true, state: { stay: true } });
      },
      onPlan: (plan, unit) => go(planPath(plan, unit)),
      onCompared: (id) => go(`compare/${id}`),
    });
  });

  return (
    <>
      <TopBar>
        {tabs.length > 1 && (
          <Tabs label="What to do with the car" className={styles.tabs} tabs={tabs.map(({ path, name }) => ({ to: `/${car.id}/${path}`, name, exact: path === '' }))} />
        )}
        <Finder onPlans={tab === 'plans'} />
        <button
          type="button"
          className={styles.reset}
          aria-label="Reset view"
          onClick={() => {
            go(tab === 'plans' ? 'plans' : tab, { replace: true });
            if (tab === 'plans') return viewer.plans.show(null, null);
            viewer.tidyUp();
            viewer.camera.reset();
          }}
        >
          <span className="long">Reset view</span>
          <span className="short" aria-hidden="true">
            ↺
          </span>
        </button>
      </TopBar>
      {/* While these load, the car stays in sight. */}
      <Suspense>
        <Outlet />
      </Suspense>
      <Suspense>
        <AboutPart onPlans={tab === 'plans'} />
      </Suspense>
    </>
  );
}
