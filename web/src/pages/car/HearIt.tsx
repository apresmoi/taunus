import { faultsFor, type FaultKind, newlyChosen, viewOf } from '../../data/faults';
import type { Problem } from '../../data/guide';
import { t } from '../../lang';
import styles from './HearIt.module.css';
import { useCarState, useGo, useViewer } from './viewer';

/** The causes of a problem that the running car can have: one switches one on, and hears and sees whether it is like that on the own car. */
export function HearIt({ problem }: { problem: Problem }) {
  const viewer = useViewer();
  const go = useGo();
  const kinds = faultsFor(problem.id, { hasPoints: useCarState(({ sold }) => sold !== null) });
  if (!viewer.scene.canRun || !kinds.length) return null;
  const hear = (kind: FaultKind) => {
    viewer.running.setFaults({ [kind.id]: newlyChosen(kind) });
    go(['run', viewOf(kind)].filter(Boolean).join('/'), { state: { start: true } });
  };
  return (
    <section className={styles.hear}>
      <h3>{t('Hear it on the running car')}</h3>
      <p>{t('The same engine, with one thing wrong. Does yours sound like that?')}</p>
      <div>
        {kinds.map((kind) => (
          <button key={kind.id} type="button" onClick={() => hear(kind)}>
            {kind.name}
          </button>
        ))}
      </div>
    </section>
  );
}
