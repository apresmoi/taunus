import { Fragment, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router';
import { useCar } from '../../cars/car';
import { asShown } from '../../cars/shown';
import { t } from '../../lang';
import { useCover } from '../../ui/covers';
import type { Plan, Unit } from '../../viewer/car/apart';
import { Dock } from './Dock';
import styles from './FloorPlans.module.css';
import { planPath, useGo, useViewer } from './viewer';

/** The car taken apart one level at a time: all plans, a plan with its assemblies, an assembly with its parts. */
export function FloorPlans() {
  const { plans, scene } = useViewer();
  const go = useGo();
  const params = useParams();
  const plan = scene.layout.plans.find(({ id }) => id === params.plan) ?? null;
  const unit = (plan && scene.layout.unitsIn(plan).find(({ id }) => id === params.unit)) ?? null;
  useEffect(() => plans.show(plan, unit), [plans, plan, unit]);
  useEffect(() => {
    if (!plan) return;
    const back = (event: KeyboardEvent) => {
      if (event.key === 'Escape' && event.target === document.body) go(planPath(unit && plan, null));
    };
    document.addEventListener('keydown', back);
    return () => document.removeEventListener('keydown', back);
  }, [go, plan, unit]);
  return (
    <>
      <Where plan={plan} unit={unit} />
      <Dock>{plan && <Spread key={unit?.id ?? plan.id} onSpread={(amount) => plans.setSpread(amount)} />}</Dock>
    </>
  );
}

/** Says where one is, and leads back. */
function Where({ plan, unit }: { plan: Plan | null; unit: Unit | null }) {
  const { id } = useCar();
  const steps = [{ name: t('All parts'), path: planPath(null, null) }];
  if (plan) steps.push({ name: plan.name, path: planPath(plan, null) });
  if (unit) steps.push({ name: unit.name, path: planPath(plan, unit) });
  return (
    <nav ref={useCover('top')} className={styles.path} aria-label={t('Where you are')}>
      {steps.map(({ name, path }, index) => (
        <Fragment key={path}>
          {index > 0 && '›'}
          {index === steps.length - 1 ? <b>{name}</b> : <Link to={asShown(`/${id}/${path}`)}>{name}</Link>}
        </Fragment>
      ))}
      <span>{unit ? t('Point at a part to see what it belongs to, or click it for more.') : plan ? t('Click an assembly to open it. Small ones are drawn larger.') : t('Click a system to open it.')}</span>
    </nav>
  );
}

function Spread({ onSpread }: { onSpread: (amount: number) => void }) {
  const [amount, setAmount] = useState(100);
  return (
    <label className={styles.spread}>
      {t('together')}
      <input
        type="range"
        min={0}
        max={100}
        value={amount}
        aria-label={t('How far it is taken apart')}
        onChange={(event) => {
          setAmount(event.target.valueAsNumber);
          onSpread(event.target.valueAsNumber / 100);
        }}
      />
      {t('apart')}
    </label>
  );
}
