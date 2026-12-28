import { type CSSProperties, useState } from 'react';
import { Link } from 'react-router';
import { useStore } from 'zustand';
import { useCar } from '../../../cars/car';
import { asShown } from '../../../cars/shown';
import { type FaultKind, type FaultsChosen, faultsOf, newlyChosen } from '../../../data/faults';
import { t } from '../../../lang';
import { Fold, useFolds } from '../../../ui/Fold';
import { SidePanel } from '../../../ui/Panel';
import { Segments } from '../../../ui/Segments';
import { useCarState, useViewer } from '../viewer';
import styles from './FaultPanel.module.css';

const WHICH = {
  cylinder: ['1', '2', '3', '4'],
  wheel: [t('front left'), t('front right'), t('rear left'), t('rear right')],
};

/** Everything that can be wrong with the running car, to switch on and off, and to turn up and down. */
export function FaultPanel({ onClose }: { onClose: () => void }) {
  const { running } = useViewer();
  const { faults } = useStore(running.state);
  // Ford switched the coil with breaker points. The car that greets people has an electronic module.
  const kinds = faultsOf({ hasPoints: useCarState(({ sold }) => sold !== null) });
  const areas = [...new Set(kinds.map(({ area }) => area))];
  const { isOpen, toggle } = useFolds(areas[0]);
  const [open, setOpen] = useState<string | null>(null);
  const chosen = kinds.filter(({ id }) => id in faults);
  const change = (id: string, one: FaultsChosen[string] | null) => {
    const { [id]: _, ...others } = faults;
    running.setFaults(one ? { ...others, [id]: one } : others);
  };
  const lineOf = (kind: FaultKind) => (
    <FaultLine
      key={kind.id}
      kind={kind}
      chosen={faults[kind.id] ?? null}
      open={open === kind.id}
      onOpen={() => setOpen(open === kind.id ? null : kind.id)}
      onChange={(one) => {
        change(kind.id, one);
        if (one && !(kind.id in faults)) setOpen(kind.id);
      }}
    />
  );
  return (
    <SidePanel label={t('What is wrong with it')}>
      <header className={styles.head}>
        <h2>{t('What is wrong with it')}</h2>
        <button type="button" aria-label={t('Close')} onClick={onClose}>
          ×
        </button>
      </header>
      <p className="quiet">{t('Switch something on while it runs. It changes the cause: what you see, hear and measure comes from that.')}</p>
      {chosen.length > 0 && (
        <section className={styles.chosen} aria-label={t('Switched on')}>
          {chosen.map(lineOf)}
          <button type="button" className={styles.mend} onClick={() => running.setFaults({})}>
            {t('Mend everything')}
          </button>
        </section>
      )}
      {areas.map((area) => {
        const its = kinds.filter((kind) => kind.area === area && !(kind.id in faults));
        return (
          <Fold key={area} title={area} count={its.length} open={isOpen(area)} onToggle={() => toggle(area)}>
            {its.map(lineOf)}
          </Fold>
        );
      })}
    </SidePanel>
  );
}

function FaultLine({ kind, chosen, open, onOpen, onChange }: { kind: FaultKind; chosen: FaultsChosen[string] | null; open: boolean; onOpen: () => void; onChange: (chosen: FaultsChosen[string] | null) => void }) {
  const car = useCar();
  const { amount, choices, one, signs, problem } = kind;
  const value = chosen?.value ?? 0;
  const which = chosen?.which ?? 0;
  return (
    <div className={styles.fault} data-on={chosen ? '' : undefined}>
      <div className={styles.name}>
        <button type="button" role="switch" aria-checked={chosen !== null} aria-label={kind.name} onClick={() => onChange(chosen ? null : newlyChosen(kind))} />
        <button type="button" aria-expanded={open} onClick={onOpen}>
          {kind.name}
          {chosen && amount && <small>{amount.say(value)}</small>}
        </button>
      </div>
      {open && (
        <div className={styles.about}>
          {chosen && amount && (
            <input
              type="range"
              aria-label={kind.name}
              aria-valuetext={amount.say(value)}
              min={amount.from}
              max={amount.to}
              step={amount.step}
              value={value}
              style={{ '--sound': (amount.sound - amount.from) / (amount.to - amount.from) } as CSSProperties}
              onChange={(event) => onChange({ value: Number(event.target.value), which })}
            />
          )}
          {chosen && choices && <Segments label={kind.name} options={choices.map((name, i) => ({ value: i, name }))} value={value} onChange={(next) => onChange({ value: next, which })} />}
          {chosen && one && <Segments label={one === 'cylinder' ? t('Cylinder') : t('Wheel')} className={one === 'wheel' ? styles.wheels : undefined} options={WHICH[one].map((name, i) => ({ value: i, name }))} value={which} onChange={(next) => onChange({ value, which: next })} />}
          <p>{signs}</p>
          {problem && car.has.guide && <Link to={asShown(`/${car.id}/diagnose/${problem}`)}>{t('How to find it on the car')}</Link>}
        </div>
      )}
    </div>
  );
}
