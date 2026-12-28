import type { CSSProperties } from 'react';
import { type Circuit, nodesOf, type Step } from '../../data/circuits';
import type { Guide } from '../../data/guide';
import type { Notes } from '../../data/mine';
import { t } from '../../lang';
import { Row } from '../../ui/Row';
import { Sources } from '../books/Sources';
import { Remarks } from '../mine/Remarks';
import styles from './CircuitView.module.css';

/** The letters that Ford's drawings use for the colours of wires, and what they look like. */
const COLOURS: Record<string, [name: string, colour: string]> = {
  A: [t('blue'), '#3f7fd6'],
  B: [t('white'), '#f2f2ee'],
  G: [t('grey'), '#8f959b'],
  K: [t('pink'), '#ef9fb4'],
  M: [t('brown'), '#8a5a33'],
  N: [t('black'), '#111214'],
  O: [t('orange'), '#ef8a2b'],
  P: [t('violet'), '#8b5fbf'],
  R: [t('red'), '#d63a32'],
  V: [t('green'), '#3f9d57'],
  Y: [t('yellow'), '#f0cf3c'],
};

const FUSES = 'fuse-box';

interface CircuitViewProps {
  circuit: Circuit;
  /** Remarks about the owner's own car. */
  notes?: Notes['circuits'][string];
  guide: Guide;
  /** Shows on the car what a step is about. */
  onStep: (step: Step) => void;
}

/** A circuit to read, whose steps can be chosen. */
export function CircuitView({ circuit, notes, guide, onStep }: CircuitViewProps) {
  return (
    <details className={styles.circuit}>
      <summary>
        <b>{t('Its circuit')}</b> <span className="quiet">{circuit.name}</span>
      </summary>
      <p>
        <b>{t('Measure here first.')} </b>
        {circuit.measure}
      </p>
      {circuit.ways.map(({ name, steps }, way) => (
        <Way key={name} name={name} steps={steps} remarksOn={(step) => notes?.steps?.[`${way + 1}/${step + 1}`]} guide={guide} onStep={onStep} />
      ))}
      {circuit.notes && <p className="quiet">{circuit.notes}</p>}
      <Remarks of={notes?.notes} />
      <p className={styles.sources}>
        {t('From {sources}', { sources: <Sources of={circuit.sources} /> })}
      </p>
    </details>
  );
}

/** `remarksOn` has what is different on the owner's car, by the number of a step. */
function Way({ name, steps, remarksOn, guide, onStep }: { name: string; steps: Step[]; remarksOn: (step: number) => string[] | undefined } & Pick<CircuitViewProps, 'guide' | 'onStep'>) {
  // The way to the fuses is much the same for every circuit, and a good fuse proves it.
  const fuse = steps.findIndex(({ part }) => part === FUSES);
  const before = fuse > 1 && fuse < steps.length - 1 ? fuse : 0;
  const list = (from: number, to: number) => (
    <ol>
      {steps.slice(from, to).map((step, index) => (
        <li key={from + index}>
          <StepView step={step} remarks={remarksOn(from + index)} guide={guide} onStep={onStep} />
        </li>
      ))}
    </ol>
  );
  return (
    <>
      <h4>{name}</h4>
      {before > 0 && (
        <details className={styles.before}>
          <summary className="quiet">{t('From the battery to {place}', { place: steps[fuse].at ?? t('the fuse box') })}</summary>
          {list(0, before)}
        </details>
      )}
      {list(before, steps.length)}
    </>
  );
}

function StepView({ step, remarks, guide, onStep }: { step: Step; remarks?: string[] } & Pick<CircuitViewProps, 'guide' | 'onStep'>) {
  if (step.earth !== undefined) {
    return (
      <p className={styles.earth}>
        <b>{t('Earth.')} </b>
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
          {step.sure === 'likely' && <small>{t('likely')}</small>}
        </button>
      )}
      {step.note && <p className={styles.aside}>{step.note}</p>}
      {remarks?.map((text) => (
        <p key={text} className={styles.aside}>
          {text}
        </p>
      ))}
    </>
  );
}

function inWords({ wire, book }: Step): string {
  if (wire) return coloursOf(wire);
  return book ? t("colour not known, {colours} on Ford's older cars", { colours: coloursOf(book) }) : t('colour not known');
}

/** "N-R" as black with red. */
function coloursOf(wire: string): string {
  const [base, ...stripes] = wire.split('-').map((letter) => COLOURS[letter][0]);
  return stripes.length ? t('{base} with {stripes}', { base, stripes: stripes.join(t(' and ')) }) : base;
}

/** A piece of the wire itself. */
function looksOf(wire: string): CSSProperties {
  if (!wire) return {};
  const [base, ...stripes] = wire.split('-').map((letter) => COLOURS[letter][1]);
  const bands = stripes.map((colour, index) => `linear-gradient(${colour}, ${colour}) 0 ${40 + index * 40}% / 100% 3px no-repeat`);
  return { background: [...bands, base].join(', ') };
}
