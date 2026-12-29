import { t } from '../../lang';
import { use, useEffect, useState } from 'react';
import { Navigate, useParams } from 'react-router';
import { useStore } from 'zustand';
import { useCar } from '../../cars/car';
import { loadMicrophones, type MicPlace, type Microphones as Loaded } from '../../data/microphones';
import { Picture } from '../../features/photos/Picture';
import { Choice, Menu, Switch } from '../../ui/Menu';
import { Back, SidePanel } from '../../ui/Panel';
import { Row } from '../../ui/Row';
import { VIEWS } from '../../viewer/car/views';
import { Dock, Hint } from './Dock';
import styles from './Microphones.module.css';
import { useGo, useViewer } from './viewer';

const ENGINE = VIEWS.find(({ id }) => id === 'engine')!;

/** Where the microphones sat while the engine was recorded, for the owner to put right. */
export function Microphones() {
  const car = useCar();
  const microphones = use(loadMicrophones(car));
  return microphones ? <Placing {...microphones} /> : <Navigate to={`/${car.id}`} replace />;
}

function Placing({ places, placed, place }: Loaded) {
  const viewer = useViewer();
  const go = useGo();
  const params = useParams();
  const { spots, failed } = useStore(placed);
  const [hidden, setHidden] = useState<string[]>([]);
  const chosen = places.find(({ id }) => id === params.place) ?? null;
  const open = ({ id }: MicPlace) => go(`microphones/${id}`);

  useEffect(() => {
    if (!chosen) return viewer.lookFrom({ ...ENGINE, open: undefined });
    viewer.microphones.lookAt({ ...chosen, ...placed.getState().spots[chosen.id] });
  }, [viewer, placed, chosen]);
  useEffect(() => {
    const now = places.map((other) => ({ ...other, ...spots[other.id] }));
    viewer.microphones.show(now, chosen, open, (spot) => chosen && place(chosen.id, spot));
  });
  useEffect(() => viewer.microphones.clear(hidden), [viewer, hidden]);

  return (
    <>
      <SidePanel label={t('Microphones')} place={chosen?.id}>
        {chosen ? (
          <>
            <Back onClick={() => go('microphones')}>{t('All microphones')}</Back>
            <Place key={chosen.id} about={chosen} own={chosen.id in spots} onPlace={(spot) => place(chosen.id, spot)} />
            <Next places={places.filter(({ id }) => !(id in spots) && id !== chosen.id)} onOpen={open} />
          </>
        ) : (
          <>
            <h2>{t('Where were the microphones?')}</h2>
            <p>{t('Choose one, then click the car where it sat. That is saved at once.')}</p>
            {places.map((other) => (
              <Row key={other.id} onClick={() => open(other)} note={other.id in spots ? t('placed by you') : other.seen ? t('from the video') : t('guessed')} urgent={!(other.id in spots) && !other.seen}>
                {other.name}
              </Row>
            ))}
          </>
        )}
        {failed && <p className={styles.failed}>{t("This could not be saved. Is the website's server running?")}</p>}
      </SidePanel>
      <Dock above={chosen && <Hint about={chosen.name} mouse={t('Click the car where the microphone sat. Drag to turn, scroll to zoom, Shift-drag to move.')} touch={t('Tap the car where the microphone sat. Drag to turn, pinch to zoom, two fingers to move.')} />}>
        <Menu name={t('Hide')} lit={hidden.length > 0}>
          {viewer.scene.groups.map(({ id, title }) => (
            <Switch key={id} on={hidden.includes(id)} onSwitch={(on) => setHidden(on ? [...hidden, id] : hidden.filter((other) => other !== id))}>
              {title}
            </Switch>
          ))}
        </Menu>
        <Menu name={t('Look at')}>
          {VIEWS.map((view) => (
            <Choice key={view.id} onChoose={() => viewer.lookFrom({ ...view, open: undefined })}>
              {view.name}
            </Choice>
          ))}
        </Menu>
      </Dock>
    </>
  );
}

function Place({ about: { name, when, note, picture, at, facing }, own, onPlace }: { about: MicPlace; own: boolean; onPlace: (spot: Pick<MicPlace, 'at' | 'facing'> | null) => void }) {
  return (
    <>
      <h2>{name}</h2>
      <p className="quiet">{when}</p>
      {picture && <Picture file={picture} />}
      <p>{note}</p>
      <div className={styles.answer}>
        <p role="status">{own ? t('Placed by you, and saved. Click again to move it.') : t('Click the car where it sat.')}</p>
        <button type="button" onClick={() => onPlace(own ? null : { at, facing })}>
          {own ? t('Undo') : t('It is right as it is')}
        </button>
      </div>
    </>
  );
}

/** Leads on to one that the owner has not placed yet. */
function Next({ places: [next], onOpen }: { places: MicPlace[]; onOpen: (place: MicPlace) => void }) {
  if (!next) return null;
  return (
    <Row onClick={() => onOpen(next)} note={t('next')}>
      {next.name}
    </Row>
  );
}
