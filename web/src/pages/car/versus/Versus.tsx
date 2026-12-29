import { use, useEffect, useLayoutEffect, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router';
import { cars } from 'virtual:cars';
import { useCar } from '../../../cars/car';
import { askFor, type Family, type Sold, soldAs } from '../../../data/family';
import { t } from '../../../lang';
import { Choice, Menu, Switch } from '../../../ui/Menu';
import { Segments } from '../../../ui/Segments';
import type { CarViewer } from '../../../viewer/car/car-viewer';
import { getCast } from '../../../viewer/car/cast';
import { VIEWS } from '../../../viewer/car/views';
import { Dock, Reset } from '../Dock';
import { useCarState, useViewer } from '../viewer';
import { Curtain } from './Curtain';
import { Differences } from './Differences';
import { Named } from './Named';
import styles from './Versus.module.css';

type Layout = 'beside' | 'curtain';
const LAYOUTS: { value: Layout; name: string }[] = [
  { value: 'beside', name: t('Side by side') },
  { value: 'curtain', name: t('One over the other') },
];

/** Two cars that are seen from the same place: whoever turns one turns the other. */
export function Versus() {
  const viewer = useViewer();
  const { family } = viewer;
  const car = useCar();
  const navigate = useNavigate();
  const [address, setAddress] = useSearchParams();
  const cast = getCast();
  /** Null is the car that greets people, which is none of Ford's paints. */
  const asSold = soldAs(family, car, address);
  const here = asSold ?? firstOf(family, viewer);
  const beside = besideIt(family, here, address);
  const second = use(cast.bring('second', cars.find(({ id }) => id === beside.version.car)!, true, beside));
  const [layout, setLayout] = useState<Layout>('beside');
  const [isTold, setIsTold] = useState(() => window.innerWidth > 900);

  useLayoutEffect(() => () => cast.dismiss(), [cast]);
  useLayoutEffect(() => cast.enter('second', second), [cast, second]);
  useLayoutEffect(() => cast.setLayout(layout), [cast, layout, second]);
  useLayoutEffect(() => {
    second.start('versus');
    second.showAs(beside);
  }, [second, beside.version, beside.colour]); // oxlint-disable-line react/exhaustive-deps

  const both = [viewer, second];
  const { glass, open } = useCarState((state) => state);
  const openings = new Map(both.flatMap(({ scene }) => scene.openings.map((one) => [one.id, one])));

  // The address says which one it is from the beginning, so that it stays when somebody changes the first.
  useEffect(() => {
    if (!address.has('with')) setAddress({ ...Object.fromEntries(address), with: beside.version.id, paint: beside.colour }, { replace: true });
  }, [address, setAddress, beside.version, beside.colour]);

  /** Puts other cars into the address: on the left, on the right, or both. */
  const change = (left: Sold | null, right: Sold) => {
    const query = new URLSearchParams({ ...(left && askFor(left)), with: right.version.id, paint: right.colour });
    navigate(`/${left?.version.car ?? car.id}/versus?${query}`, { replace: true });
  };

  return (
    <div className={styles.versus} data-layout={layout}>
      {layout === 'curtain' && <Curtain onDraw={(share) => cast.stage.drawCurtain(share)} />}
      <Named family={family} version={here.version} colour={asSold && here.colour} place="first" onChoose={(sold) => change(sold, beside)} />
      <Named family={family} {...beside} place="second" onChoose={(sold) => change(asSold, sold)} />
      <Dock above={isTold && <Differences family={family} both={[here.version, beside.version]} />}>
        <Segments label={t('How to compare')} options={LAYOUTS} value={layout} onChange={setLayout} />
        <Menu name={t('Look at')}>
          {VIEWS.map((view) => (
            <Choice key={view.id} onChoose={() => lookAt(both, view)}>
              {view.name}
            </Choice>
          ))}
        </Menu>
        <Menu name={t('Open')} lit={open.length > 0}>
          <Switch on={open.length >= openings.size} onSwitch={(on) => both.forEach((one) => one.scene.openings.forEach(({ id }) => one.setOpen(id, on)))}>
            {t('Everything')}
          </Switch>
          {[...openings.values()].map(({ id, name }) => (
            <Switch key={id} on={open.includes(id)} onSwitch={(on) => both.forEach((one) => one.setOpen(id, on))}>
              {name}
            </Switch>
          ))}
        </Menu>
        <button type="button" aria-pressed={glass} onClick={() => both.forEach((one) => one.setGlass(!glass))}>
          {t('See through')}
        </button>
        <button type="button" aria-pressed={isTold} onClick={() => setIsTold(!isTold)}>
          {t('Differences')}
        </button>
        <button type="button" onClick={() => change(beside, here)}>
          {t('Swap sides')}
        </button>
        <Reset
          onReset={() => {
            both.forEach((one) => one.tidyUp());
            viewer.camera.reset();
            setAddress(address, { replace: true });
          }}
        />
      </Dock>
    </div>
  );
}

function lookAt([first, second]: CarViewer[], view: (typeof VIEWS)[number]) {
  first.lookFrom(view);
  if (view.open) second.setOpen(view.open, true);
}

/** What Ford sold it as. */
function firstOf({ versions }: Family, { car }: CarViewer): Sold {
  const version = versions.find((one) => one.car === car.id)!;
  return { version, colour: version.first! };
}

/** The car that the address puts beside the first one, or else the next one of another shape. */
function besideIt({ versions }: Family, here: Sold, address: URLSearchParams): Sold {
  const shown = versions.filter(({ car }) => car);
  const from = shown.indexOf(here.version);
  const after = [...shown.slice(from + 1), ...shown.slice(0, from)];
  const version = shown.find(({ id }) => id === address.get('with')) ?? after.find(({ group, market }) => group !== here.version.group && !market) ?? after[0];
  const colour = version.colours.find((id) => id === address.get('paint')) ?? version.first!;
  return { version, colour };
}
