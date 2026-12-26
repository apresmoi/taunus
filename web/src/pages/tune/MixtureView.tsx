import { type RefObject, useState } from 'react';
import { Link } from 'react-router';
import { useCar } from '../../cars/car';
import type { Mixture } from '../../data/tuning';
import { Sources } from '../../features/books/Sources';
import { estimateJetChange, formatLambdaTarget } from './mixture';
import styles from './MixtureView.module.css';

const COLUMN_LABELS = ['Speed', 'Load', 'Circuit', 'Aim for λ'];

interface MixtureViewProps {
  mixture: Mixture;
  calculatorRef: RefObject<HTMLElement | null>;
}

/** Lambda reference table by engine load and fuel-jet sizing estimator. */
export function MixtureView({ mixture, calculatorRef }: MixtureViewProps) {
  const car = useCar();

  return (
    <section className={styles.mixture}>
      <h1>{mixture.title}</h1>
      <p className={styles.lead}>Starting ranges only. Open a target for the checks. Full throttle only on a dyno.</p>
      <div className={styles.related}>
        <Link to={`/${car.id}/tune/road-test`}>Log a test</Link>
        <Link to={`/${car.id}/tune/jets-and-power`}>Check the jets</Link>
        <Link
          to={`/${car.id}/tune/calculator`}
          onClick={() => calculatorRef.current?.scrollIntoView()}
        >
          Jet calculator ↓
        </Link>
      </div>

      <table className={styles.table}>
        <thead>
          <tr>
            {COLUMN_LABELS.map((label) => (
              <th key={label}>{label}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {mixture.table.map((row) => {
            const limit = row.limits[0];
            const target = formatLambdaTarget(limit);
            return (
              <tr key={row.id}>
                <td data-label={COLUMN_LABELS[0]}>{row.speed}</td>
                <td data-label={COLUMN_LABELS[1]}>{row.load}</td>
                <td data-label={COLUMN_LABELS[2]}>{row.circuit}</td>
                <td data-label={COLUMN_LABELS[3]} aria-label={target}>
                  <details>
                    <summary>{target}</summary>
                    <p>{limit.label}</p>
                    <p>{row.check}</p>
                    <small>
                      <Sources of={[limit.source]} />
                    </small>
                  </details>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>

      <details>
        <summary>This Solex, the original jets and the fuel</summary>
        {mixture.notes.map((note) => (
          <p key={note.text}>
            {note.text}
            {' · '}
            <Sources of={note.sources} />
          </p>
        ))}
      </details>

      <JetCalculator jet={mixture.jetSizing} sectionRef={calculatorRef} />
    </section>
  );
}

function JetCalculator({
  jet,
  sectionRef,
}: {
  jet: Mixture['jetSizing'];
  sectionRef: RefObject<HTMLElement | null>;
}) {
  const [oldDiameter, setOldDiameter] = useState('');
  const [measured, setMeasured] = useState('');
  const [target, setTarget] = useState('');
  const [touched, setTouched] = useState(false);

  const output = touched ? estimateJetChange(oldDiameter, measured, target) : '';

  const fields = [
    { label: 'Old diameter (mm)', placeholder: '1.375', value: oldDiameter, onChange: setOldDiameter },
    { label: 'Measured λ', placeholder: '1.05', value: measured, onChange: setMeasured },
    { label: 'Target λ', placeholder: '0.98', value: target, onChange: setTarget },
  ];

  return (
    <section ref={sectionRef} className={styles.calculator}>
      <h2>{jet.title}</h2>
      <p>{jet.instructions[0]}</p>
      <div className={styles.numbers}>
        {fields.map((field) => (
          <label key={field.label}>
            {field.label}
            <input
              inputMode="decimal"
              placeholder={field.placeholder}
              value={field.value}
              onChange={(event) => {
                setTouched(true);
                field.onChange(event.target.value);
              }}
            />
          </label>
        ))}
      </div>
      <output className={styles.output}>{output}</output>
      <p>{jet.instructions[3]}</p>
      <details>
        <summary>Formula and example</summary>
        {[1, 2, 4].map((index) => (
          <p key={index}>{jet.instructions[index]}</p>
        ))}
        <small>
          <Sources of={[jet.source]} />
        </small>
      </details>
    </section>
  );
}
