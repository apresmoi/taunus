import type { CSSProperties } from 'react';
import { type Circuit, nodesOf, type Step } from '../../data/circuits';
import type { Guide } from '../../data/guide';
import { Row } from '../../ui/Row';
import { Sources } from '../books/Sources';
import styles from './CircuitView.module.css';

/** The letters that Ford's drawings use for the colours of wires, and what they look like. */
const COLOURS: Record<string, [name: string, colour: string]> = {
  A: ['blue', '#3f7fd6'],
  B: ['white', '#f2f2ee'],
  G: ['grey', '#8f959b'],
  K: ['pink', '#ef9fb4'],
  M: ['brown', '#8a5a33'],
  N: ['black', '#111214'],
  O: ['orange', '#ef8a2b'],
  P: ['violet', '#8b5fbf'],
  R: ['red', '#d63a32'],
  V: ['green', '#3f9d57'],
  Y: ['yellow', '#f0cf3c'],
};

const FUSES = 'fuse-box';

interface CircuitViewProps {
  circuit: Circuit;
  guide: Guide;
  /** Shows on the car what a step is about. */
  onStep: (step: Step) => void;
}

/** A circuit to read, whose steps can be chosen. */
export function CircuitView({ circuit, guide, onStep }: CircuitViewProps) {
  return (
    <details className={styles.circuit}>
      <summary>
        <b>Its circuit</b> <span className="quiet">{circuit.name}</span>
      </summary>
      <p>
        <b>Measure here first. </b>
        {circuit.measure}
      </p>
      {circuit.ways.map(({ name, steps }) => (
        <Way key={name} name={name} steps={steps} guide={guide} onStep={onStep} />
      ))}
      {circuit.notes && <p className="quiet">{circuit.notes}</p>}
      <p className={styles.sources}>
        From <Sources of={circuit.sources} />
      </p>
    </details>
  );
}

function Way({ name, steps, guide, onStep }: { name: string; steps: Step[] } & Pick<CircuitViewProps, 'guide' | 'onStep'>) {
  // The way to the fuses is much the same for every circuit, and a good fuse proves it.
  const fuse = steps.findIndex(({ part }) => part === FUSES);
  const before = fuse > 1 && fuse < steps.length - 1 ? fuse : 0;
  const list = (from: number, to: number) => (
    <ol>
      {steps.slice(from, to).map((step, index) => (
        <li key={from + index}>
          <StepView step={step} guide={guide} onStep={onStep} />
        </li>
      ))}
    </ol>
  );
  return (
    <>
      <h4>{name}</h4>
      {before > 0 && (
        <details className={styles.before}>
          <summary className="quiet">From the battery to {steps[fuse].at ?? 'the fuse box'}</summary>
          {list(0, before)}
        </details>
      )}
      {list(before, steps.length)}
    </>
  );
}

function StepView({ step, guide, onStep }: { step: Step } & Pick<CircuitViewProps, 'guide' | 'onStep'>) {
  if (step.earth !== undefined) {
    return (
      <p className={styles.earth}>
        <b>Earth. </b>
        {step.earth}
      </p>
    );
  }
  const places = Boolean(step.part) || nodesOf(step).length > 0;
  return (
    <>
      {step.wire === undefined ? (
        <Row onClick={() => onStep(step)} note={step.at} disabled={!places}>
          {step.part ? guide.part(step.part).name : step.name}
        </Row>
      ) : (
        <button type="button" className={styles.wire} onClick={() => onStep(step)} disabled={!places}>
          <i style={looksOf(step.wire)} />
          <span>{inWords(step)}</span>
          {step.sure === 'likely' && <small>likely</small>}
        </button>
      )}
      {step.note && <p className={styles.aside}>{step.note}</p>}
    </>
  );
}

function inWords({ wire, book }: Step): string {
  if (wire) return coloursOf(wire);
  return book ? `colour not known, ${coloursOf(book)} on Ford's older cars` : 'colour not known';
}

/** "N-R" as black with red. */
function coloursOf(wire: string): string {
  const [base, ...stripes] = wire.split('-').map((letter) => COLOURS[letter][0]);
  return stripes.length ? `${base} with ${stripes.join(' and ')}` : base;
}

/** A piece of the wire itself. */
function looksOf(wire: string): CSSProperties {
  if (!wire) return {};
  const [base, ...stripes] = wire.split('-').map((letter) => COLOURS[letter][1]);
  const bands = stripes.map((colour, index) => `linear-gradient(${colour}, ${colour}) 0 ${40 + index * 40}% / 100% 3px no-repeat`);
  return { background: [...bands, base].join(', ') };
}
