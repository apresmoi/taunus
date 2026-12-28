import { use, useEffect, useEffectEvent, useMemo } from 'react';
import { useLocation, useSearchParams } from 'react-router';
import { useCar } from '../../cars/car';
import { loadGuide } from '../../data/guide';
import { PartCard } from '../../features/parts/PartCard';
import { t } from '../../lang';
import { keyOf } from '../../viewer/car/apart';
import { isNarrow } from '../../ui/narrow';
import { chosenIn } from './chosen';
import { planPath, useCarState, useGo, useViewer, withPart } from './viewer';

const CONNECTED = 6; // neighbours of a part to name on its card

interface AboutPartProps {
  onPlans: boolean;
}

/** Lights up the part that the address names, and says what is known about it. */
export function AboutPart(props: AboutPartProps) {
  // Another version may have another part of that name.
  const version = useCarState(({ sold }) => sold?.version.id);
  return <About key={version} {...props} />;
}

function About({ onPlans }: AboutPartProps) {
  const viewer = useViewer();
  const car = useCar();
  const guide = use(loadGuide(car));
  const go = useGo();
  const { pathname, state } = useLocation();
  const [address, setAddress] = useSearchParams();
  const chosen = useMemo(() => chosenIn(address, viewer, guide), [address, viewer, guide]);
  useCarState(({ off, open }) => `${off} ${open}`); // which change what can be done with the part

  const show = useEffectEvent(() => {
    viewer.choose(chosen?.mark ?? null);
    if (chosen?.mark && !onPlans && !state?.stay) viewer.reveal(chosen.mark);
  });
  useEffect(() => show(), [chosen, pathname]);

  // What another version has is shown on that one.
  const elsewhere = !onPlans && chosen?.part && !viewer.scene.isFitted(chosen.part) ? chosen.part.versions : undefined;
  useEffect(() => {
    if (!elsewhere) return;
    const version = viewer.family.versions.find((one) => one.car === car.id && elsewhere.includes(one.version!));
    setAddress((now) => {
      const next = new URLSearchParams(now);
      for (const key of ['as', 'colour', 'trim']) next.delete(key);
      if (version) next.set('as', version.id);
      return next;
    }, { replace: true });
  }, [elsewhere, viewer, car, setAddress]);

  if (!chosen) return null;
  const { part, info } = chosen;
  const unit = part && viewer.plans.unitOf(part);
  const apart = unit ? [{ name: t('See it taken apart'), run: () => go(`${planPath(viewer.plans.planOf(unit), unit)}?part=${keyOf(part)}`) }] : [];
  const close = () => setAddress((now) => withPart(now, null), { replace: true });
  // On a phone the card would hide what comes off, and how to put it back.
  const onCar = (part ? viewer.workbench.actionsFor(part) : []).map(({ name, run }) => ({
    name,
    run: () => {
      run();
      if (isNarrow()) close();
    },
  }));
  const actions = !part ? [] : onPlans ? [{ name: t('Show it in the car'), run: () => go(`?part=${keyOf(part)}`) }] : [...onCar, ...apart];
  const removal = guide.parts.find(({ id }) => id === info.id)?.removal;
  const inTheWay = viewer.workbench.named(removal?.off ?? []);
  const first = part && removal && {
    parts: inTheWay.map((one) => ({ name: one.name, run: () => setAddress((now) => 'main' in one ? withPart(now, null, one.main) : withPart(now, keyOf(one)), { replace: true }) })),
    run: () => {
      viewer.takeOff([...inTheWay, viewer.scene.nextOff(part)]);
      if (isNarrow()) close();
    },
  };
  const connected = !part ? [] : viewer.scene.connectedTo(part).slice(0, CONNECTED).map((other) => ({
    name: other.name,
    run: () => {
      const there = onPlans ? viewer.plans.unitOf(other) : null;
      if (there) go(`${planPath(viewer.plans.planOf(there), there)}?part=${keyOf(other)}`);
      else setAddress((now) => withPart(now, keyOf(other)), { replace: true });
    },
  }));
  return <PartCard part={info} guide={guide} actions={actions} connected={connected} first={onPlans ? undefined : first} onProblem={({ id }) => go(`diagnose/${id}`)} onClose={close} over={!onPlans} />;
}
