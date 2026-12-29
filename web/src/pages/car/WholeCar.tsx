import { type CSSProperties, useEffect } from 'react';
import { Link, useSearchParams } from 'react-router';
import { useCar } from '../../cars/car';
import { beside, t } from '../../lang';
import { Choice, Menu, Switch } from '../../ui/Menu';
import { SYSTEMS } from '../../viewer/car/systems';
import { VIEWS } from '../../viewer/car/views';
import { Colours, ShownAs } from './Colours';
import { Dock, Hint, Note, Reset } from './Dock';
import { useCarState, useGo, useViewer } from './viewer';
import styles from './WholeCar.module.css';

/** The car as it stands, to open, look through, light up and take parts off. */
export function WholeCar() {
  const viewer = useViewer();
  const car = useCar();
  const go = useGo();
  const [address] = useSearchParams();
  const look = address.get('look');
  useEffect(() => {
    const view = VIEWS.find(({ id }) => id === look);
    if (view) viewer.lookFrom(view);
  }, [viewer, look]);
  const { glass, open, systems, named, off, sold } = useCarState((state) => state);
  const { openings } = viewer.scene;
  const all = openings.map(({ id }) => id);
  const everySystem = SYSTEMS.map(({ id }) => id);
  const toggled = (list: string[], id: string, on: boolean) => (on ? [...list, id] : list.filter((other) => other !== id));
  return (
    <Dock
      above={
        <>
          {off.length > 0 && <TakenOff />}
          {systems.length > 0 ? (
            <Lit />
          ) : (
            !off.length &&
            (sold ? (
              <ShownAs />
            ) : (
              <Hint
                car={`${car.maker} ${car.name}, ${car.year}`}
                mouse={t('Drag to turn, scroll to zoom, Shift-drag to move. Click a part to see what it is.')}
                touch={t('Drag to turn, pinch to zoom, two fingers to move. Tap a part to see what it is.')}
              >
                {!car.has.mine && <Link to="models">{t('Is yours another one? Choose it')}</Link>}
              </Hint>
            ))
          )}
        </>
      }
    >
      <Menu name={t('Look at')}>
        {VIEWS.map((view) => (
          <Choice key={view.id} onChoose={() => viewer.lookFrom(view)}>
            {view.name}
          </Choice>
        ))}
      </Menu>
      <button type="button" aria-pressed={glass} onClick={() => viewer.setGlass(!glass)}>
        {t('See through')}
      </button>
      <Menu name={t('Open')} lit={open.length > 0}>
        <Switch on={open.length === all.length} onSwitch={(on) => all.forEach((id) => viewer.setOpen(id, on))}>
          {t('Everything')}
        </Switch>
        {openings.map(({ id, name, other }) => (
          <Switch key={id} on={open.includes(id)} onSwitch={(on) => viewer.setOpen(id, on)} note={beside(other)}>
            {name}
          </Switch>
        ))}
      </Menu>
      <Menu name={t('Systems')} lit={systems.length > 0}>
        <Switch on={systems.length === everySystem.length} onSwitch={(on) => viewer.setSystems(on ? everySystem : [])}>
          {t('All of them')}
        </Switch>
        {SYSTEMS.map(({ id, name, other, color }) => (
          <Switch key={id} on={systems.includes(id)} onSwitch={(on) => viewer.setSystems(toggled(systems, id, on))} note={beside(other)} color={inCss(color)}>
            {name}
          </Switch>
        ))}
      </Menu>
      <Colours />
      <button type="button" aria-pressed={named} onClick={() => viewer.nameEverything(!named)}>
        {t('Names')}
      </button>
      {viewer.scene.canRun && (
        <button type="button" onClick={() => go('run/workshop', { state: { start: true } })}>
          {t('Run the engine')}
        </button>
      )}
      {viewer.scene.canRun && (
        <button type="button" data-main onClick={() => go('run')}>
          {t('Drive it')}
        </button>
      )}
      <Reset
        onReset={() => {
          go('', { replace: true });
          viewer.tidyUp();
          viewer.camera.reset();
        }}
      />
    </Dock>
  );
}

/** The systems that are lit up, by their colours. A click takes one away. */
function Lit() {
  const viewer = useViewer();
  const systems = useCarState((state) => state.systems);
  return (
    <div className={styles.lit} aria-label={t('Systems that are lit up')}>
      {SYSTEMS.filter(({ id }) => systems.includes(id)).map(({ id, name, color }) => (
        <button key={id} type="button" title={t('Take it away')} style={{ '--sign': inCss(color) } as CSSProperties} onClick={() => viewer.setSystems(systems.filter((other) => other !== id))}>
          {name}
        </button>
      ))}
    </div>
  );
}

/** What has come off the car, and how to put it back. */
function TakenOff() {
  const { workbench } = useViewer();
  const { off, aside } = useCarState((state) => state);
  return (
    <Note className={styles.off}>
      <p role="status">
        {off.length > 1 ? t('{name} is off, {n} in all.', { name: off.at(-1)!, n: off.length }) : t('{name} is off.', { name: off[0] })}
      </p>
      <button type="button" onClick={() => workbench.putBack(false)}>
        {t('Put it back')}
      </button>
      {off.length > 1 && (
        <button type="button" onClick={() => workbench.putBack(true)}>
          {t('Put all back')}
        </button>
      )}
      <button type="button" aria-pressed={aside} onClick={() => workbench.setAside(!aside)}>
        {t('Hide them')}
      </button>
    </Note>
  );
}

function inCss(color: number): string {
  return `#${color.toString(16).padStart(6, '0')}`;
}
