import type { CSSProperties } from 'react';
import { Choice, Menu, Switch } from '../../ui/Menu';
import { SYSTEMS } from '../../viewer/car/systems';
import { VIEWS } from '../../viewer/car/views';
import { Colours, ShownAs } from './Colours';
import { Dock, Hint, Note } from './Dock';
import { Running } from './Running';
import { useCarState, useViewer } from './viewer';
import styles from './WholeCar.module.css';

/** The car as it stands, to open, look through, light up and take parts off. */
export function WholeCar() {
  const viewer = useViewer();
  const { glass, open, systems, named, off, running, sold } = useCarState((state) => state);
  const { openings } = viewer.scene;
  const all = openings.map(({ id }) => id);
  const everySystem = SYSTEMS.map(({ id }) => id);
  const toggled = (list: string[], id: string, on: boolean) => (on ? [...list, id] : list.filter((other) => other !== id));
  return (
    <Dock
      above={
        <>
          {running ? <Running /> : off.length > 0 && <TakenOff />}
          {systems.length > 0 ? (
            <Lit />
          ) : (
            !running &&
            !off.length &&
            (sold ? (
              <ShownAs />
            ) : (
              <Hint
                mouse="Drag to turn, scroll to zoom, Shift-drag to move. Click a part to see what it is."
                touch="Drag to turn, pinch to zoom, two fingers to move. Tap a part to see what it is."
              />
            ))
          )}
        </>
      }
    >
      <button type="button" aria-label="See through" aria-pressed={glass} onClick={() => viewer.setGlass(!glass)}>
        <span className="long">See through</span>
        <span className="short">Glass</span>
      </button>
      <Menu name="Open" lit={open.length > 0}>
        <Switch on={open.length === all.length} onSwitch={(on) => all.forEach((id) => viewer.setOpen(id, on))}>
          Everything
        </Switch>
        {openings.map(({ id, name, es }) => (
          <Switch key={id} on={open.includes(id)} onSwitch={(on) => viewer.setOpen(id, on)} note={es}>
            {name}
          </Switch>
        ))}
      </Menu>
      <Menu name="Systems" lit={systems.length > 0}>
        <Switch on={systems.length === everySystem.length} onSwitch={(on) => viewer.setSystems(on ? everySystem : [])}>
          All of them
        </Switch>
        {SYSTEMS.map(({ id, name, es, color }) => (
          <Switch key={id} on={systems.includes(id)} onSwitch={(on) => viewer.setSystems(toggled(systems, id, on))} note={es} color={inCss(color)}>
            {name}
          </Switch>
        ))}
      </Menu>
      <Menu name="View">
        {VIEWS.map((view) => (
          <Choice key={view.name} onChoose={() => viewer.lookFrom(view)}>
            {view.name}
          </Choice>
        ))}
      </Menu>
      <Colours />
      <button type="button" aria-pressed={named} onClick={() => viewer.nameEverything(!named)}>
        Names
      </button>
      {viewer.engine.canRun && (
        <button type="button" aria-pressed={running} onClick={() => viewer.engine.run(!running)}>
          Run<span className="long"> the engine</span>
        </button>
      )}
    </Dock>
  );
}

/** The systems that are lit up, by their colours. A click takes one away. */
function Lit() {
  const viewer = useViewer();
  const systems = useCarState((state) => state.systems);
  return (
    <div className={styles.lit} aria-label="Systems that are lit up">
      {SYSTEMS.filter(({ id }) => systems.includes(id)).map(({ id, name, color }) => (
        <button key={id} type="button" title="Take it away" style={{ '--sign': inCss(color) } as CSSProperties} onClick={() => viewer.setSystems(systems.filter((other) => other !== id))}>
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
        {off.at(-1)} is off{off.length > 1 && `, ${off.length} in all`}.
      </p>
      <button type="button" onClick={() => workbench.putBack(false)}>
        Put it back
      </button>
      {off.length > 1 && (
        <button type="button" onClick={() => workbench.putBack(true)}>
          Put all back
        </button>
      )}
      <button type="button" aria-pressed={aside} onClick={() => workbench.setAside(!aside)}>
        Hide them
      </button>
    </Note>
  );
}

function inCss(color: number): string {
  return `#${color.toString(16).padStart(6, '0')}`;
}
