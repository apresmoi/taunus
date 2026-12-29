import { use, useEffect } from 'react';
import { useNavigate, useParams, useSearchParams } from 'react-router';
import { ownCar, useCar } from '../../cars/car';
import { asShown } from '../../cars/shown';
import { type Circuit, loadCircuits } from '../../data/circuits';
import { type Guide, loadGuide, type Problem } from '../../data/guide';
import { loadMine, type Notes } from '../../data/mine';
import { CircuitView } from '../../features/guide/CircuitView';
import { GuidePanel } from '../../features/guide/GuidePanel';
import { Recording } from '../../features/mine/Recording';
import { t } from '../../lang';
import styles from './Diagnose.module.css';
import { Dock } from './Dock';
import { HearIt } from './HearIt';
import { useGo, useViewer } from './viewer';

/** Leads from what one notices to the cause, and shows the suspects on the car. */
export function Diagnose() {
  const car = useCar();
  const viewer = useViewer();
  const go = useGo();
  const guide = use(loadGuide(car));
  const circuits = use(loadCircuits(car));
  const mine = use(loadMine(car));
  // What the owner's own car has shown stays in the list with every other one, and leads back to it.
  const own = ownCar ?? car;
  const { findings } = use(loadMine(own));
  const navigate = useNavigate();
  const params = useParams();
  const [, setAddress] = useSearchParams();
  const problem = guide.problems.find(({ id }) => id === params.problem);
  const finding = mine.findings.find(({ id }) => id === params.finding);

  useEffect(() => {
    viewer.diagnosis.showFinding(finding ?? null);
    if (!finding && !problem) viewer.camera.reset();
  }, [viewer, finding, problem]);

  return (
    <>
      <GuidePanel
        guide={guide}
        mine={{ ...mine, findings }}
        problem={problem}
        finding={finding}
        onProblem={({ id }) => go(`diagnose/${id}`)}
        onFinding={({ id }) => navigate(asShown(`/${own.id}/diagnose/seen/${id}`))}
        onList={() => go('diagnose')}
        onPart={({ id }) => setAddress({ part: id }, { replace: true, state: { stay: true } })}
        onSuspects={(...these) => viewer.diagnosis.suspect(...these)}
        extra={
          problem && (
            <>
              <Recording id={problem.id} />
              {viewer.scene.canRun && problem.turns && <WatchGears />}
            </>
          )
        }
        background={
          problem && (
            <>
              <HearIt problem={problem} />
              <Circuits circuits={circuits} notes={mine.notes.circuits} problem={problem} guide={guide} />
            </>
          )
        }
      />
      <Dock beside />
    </>
  );
}

function WatchGears() {
  const go = useGo();
  return (
    <button type="button" className={styles.watch} onClick={() => go('run/gearbox')}>
      {t('Watch what turns in each gear')}
    </button>
  );
}

function Circuits({ circuits, notes, problem, guide }: { circuits: Circuit[]; notes: Notes['circuits']; problem: Problem; guide: Guide }) {
  const { diagnosis } = useViewer();
  return circuits
    .filter(({ problems }) => problems.includes(problem.id))
    .map((circuit) => <CircuitView key={circuit.id} circuit={circuit} notes={notes[circuit.id]} guide={guide} onStep={(step) => diagnosis.showStep(step, step.part ? guide.part(step.part) : undefined)} />);
}
