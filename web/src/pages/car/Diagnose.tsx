import { use, useEffect, useRef } from 'react';
import { useParams, useSearchParams } from 'react-router';
import { useCar } from '../../cars/car';
import { type Circuit, loadCircuits } from '../../data/circuits';
import { type Guide, type GuidePart, loadGuide, type Problem } from '../../data/guide';
import { loadMine, type Notes } from '../../data/mine';
import { CircuitView } from '../../features/guide/CircuitView';
import { GuidePanel } from '../../features/guide/GuidePanel';
import { Recording } from '../../features/mine/Recording';
import styles from './Diagnose.module.css';
import { Dock } from './Dock';
import { Running } from './Running';
import { useCarState, useGo, useViewer } from './viewer';

const TURNING = ['Clutch and gearbox', 'Drive to the rear wheels']; // areas in which it helps to see what turns

/** Leads from what one notices to the cause, and shows the suspects on the car. */
export function Diagnose() {
  const car = useCar();
  const viewer = useViewer();
  const go = useGo();
  const guide = use(loadGuide(car));
  const circuits = use(loadCircuits(car));
  const mine = use(loadMine(car));
  const params = useParams();
  const [, setAddress] = useSearchParams();
  const running = useCarState((state) => state.running);
  const problem = guide.problems.find(({ id }) => id === params.problem);
  const finding = mine.findings.find(({ id }) => id === params.finding);

  useEffect(() => {
    viewer.diagnosis.showFinding(finding ?? null);
    if (!finding && !problem) viewer.camera.reset();
  }, [viewer, finding, problem]);

  const suspects = useRef<[GuidePart[], GuidePart | null]>([[], null]);
  const suspect = (...these: [GuidePart[], GuidePart | null]) => {
    suspects.current = these;
    viewer.diagnosis.suspect(...these);
  };
  // The running engine is shown on its own. After it the suspects come back.
  const ran = useRef(false);
  useEffect(() => {
    if (ran.current && !running) viewer.diagnosis.suspect(...suspects.current);
    ran.current = running;
  }, [viewer, running]);

  return (
    <>
      <GuidePanel
        guide={guide}
        mine={mine}
        problem={problem}
        finding={finding}
        onProblem={({ id }) => go(`diagnose/${id}`)}
        onFinding={({ id }) => go(`diagnose/seen/${id}`)}
        onList={() => go('diagnose')}
        onPart={({ id }) => setAddress({ part: id }, { replace: true, state: { stay: true } })}
        onSuspects={suspect}
        extra={
          problem && (
            <>
              <Recording id={problem.id} />
              {viewer.engine.canRun && TURNING.includes(problem.area) && <WatchGears />}
            </>
          )
        }
        background={problem && <Circuits circuits={circuits} notes={mine.notes.circuits} problem={problem} guide={guide} />}
      />
      <Dock beside above={running && <Running />} />
    </>
  );
}

function WatchGears() {
  const { diagnosis, engine } = useViewer();
  return (
    <button
      type="button"
      className={styles.watch}
      onClick={() => {
        diagnosis.end();
        engine.run(true);
        engine.change('1');
      }}
    >
      Watch what turns in each gear
    </button>
  );
}

function Circuits({ circuits, notes, problem, guide }: { circuits: Circuit[]; notes: Notes['circuits']; problem: Problem; guide: Guide }) {
  const { diagnosis } = useViewer();
  return circuits
    .filter(({ problems }) => problems.includes(problem.id))
    .map((circuit) => <CircuitView key={circuit.id} circuit={circuit} notes={notes[circuit.id]} guide={guide} onStep={(step) => diagnosis.showStep(step, step.part ? guide.part(step.part) : undefined)} />);
}
