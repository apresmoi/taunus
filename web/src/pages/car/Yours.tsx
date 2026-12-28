import { useEffect, useEffectEvent, useState } from 'react';
import { Link, Navigate } from 'react-router';
import { useCar } from '../../cars/car';
import { type Colour, type Family, nameOf, type Version } from '../../data/family';
import { addressOfOwn, changeOwn, type CoverPicture, keep, MINE, newOwn, type OwnTaunus, paintOf, useOwn } from '../../data/own-taunus';
import { ColourFromPhoto } from '../../features/yours/ColourFromPhoto';
import { CoverFromPhoto } from '../../features/yours/CoverFromPhoto';
import { difference, fromHex, toHex } from '../../features/yours/photo';
import { Swatches } from '../../features/family/Swatches';
import { t } from '../../lang';
import { SidePanel } from '../../ui/Panel';
import { Segments } from '../../ui/Segments';
import type { Brush } from '../../viewer/car/own-car';
import { VIEWS } from '../../viewer/car/views';
import { Dock, Reset } from './Dock';
import { LayPhoto } from './LayPhoto';
import { useCarState, useViewer } from './viewer';
import styles from './Yours.module.css';

/** The visitor's own Taunus as it really looks: its paint, rust and seats, from photos or by hand. */
export function Yours() {
  const car = useCar();
  const { family } = useViewer();
  const own = useOwn((state) => state.own);
  const sold = useCarState((state) => state.sold);
  const isHere = own?.car === car.id;
  // Without one yet, what is on the page becomes it.
  const begin = useEffectEvent(() => {
    if (isHere) return;
    const version = sold?.version ?? family.versions.find((one) => one.car === car.id)!;
    keep({ ...(own ?? newOwn('', '', '')), car: car.id, version: version.id, paint: sold && sold.colour !== MINE ? sold.colour : version.first! });
  });
  useEffect(() => begin(), [car]);
  if (!isHere) return null;
  if (sold?.colour !== MINE) return <Navigate to={addressOfOwn(own, 'yours')} replace />;
  return <Workshop own={own} version={family.versions.find(({ id }) => id === own.version)!} />;
}

const BRUSHES: { value: Brush['mark']; name: string }[] = [
  { value: 'rust', name: t('Rust') },
  { value: 'primer', name: t('Primer') },
  { value: 'other', name: t('Other colour') },
  { value: 'mud', name: t('Mud') },
  { value: 'nothing', name: t('Rub out') },
];
const SIZES = [
  { value: 0.05, name: t('Small') },
  { value: 0.12, name: t('Medium') },
  { value: 0.3, name: t('Large') },
];
const BRIGHTER = 1.2; // steps by which the light of a paint from a photo can be corrected

function Workshop({ own, version }: { own: OwnTaunus; version: Version }) {
  const viewer = useViewer();
  const { family } = viewer;
  const [photo, setPhoto] = useState<'paint' | 'seats' | 'body' | null>(null);
  const [mark, setMark] = useState<Brush['mark'] | null>(null);
  const [radius, setRadius] = useState(SIZES[1].value);

  useEffect(() => viewer.showOwn(own), [viewer, own]);
  useEffect(() => {
    viewer.own.take(mark && { mark, radius });
    return () => viewer.own.take(null);
  }, [viewer, mark, radius]);
  useEffect(() => viewer.own.answer((marks) => changeOwn({ marks })), [viewer]);

  const paint = paintOf(own, family);
  const seats = VIEWS.find(({ id }) => id === 'cabin')!;
  if (photo === 'body') {
    return (
      <>
        <LayPhoto
          paint={paint.hex}
          onClose={() => setPhoto(null)}
          onLaid={(laid) => {
            changeOwn({ laid });
            setPhoto(null);
          }}
        />
        <Dock>
          <Views />
        </Dock>
      </>
    );
  }
  return (
    <>
      <SidePanel label={t('Your Taunus')}>
        <h2>{t('Your Taunus as it is')}</h2>
        <p className="quiet">
          {t('From photos or by hand. It is kept in this browser, and nothing of it is sent anywhere.')}
        </p>
        <p>
          <b>{version.name}</b>, {version.years} · <Link to={`/${own.car}/models`}>{t('Another version')}</Link>
        </p>

        <h3 className={styles.title}>{t('Paint')}</h3>
        <div className={styles.row}>
          <span className={styles.paint} style={{ background: paint.hex }} />
          <span>{nameOf(paint)}</span>
          <button type="button" onClick={() => setPhoto('paint')}>
            {t('From a photo')}
          </button>
        </div>
        {typeof own.paint === 'string' ? (
          <Swatches family={family} version={version} chosen={own.paint} onChoose={({ colour }) => changeOwn({ paint: colour })} />
        ) : (
          <FromPhoto key={photo} paint={own.paint} family={family} />
        )}
        <Range name={t('Burnt by the sun')} value={own.tired} onChange={(tired) => changeOwn({ tired })} />
        <Range name={t('Dust')} value={own.dust} onChange={(dust) => changeOwn({ dust })} />

        <h3 className={styles.title}>{t('Rust and patches')}</h3>
        <div className={styles.brushes} role="group" aria-label={t('What the brush paints')}>
          {BRUSHES.map(({ value, name }) => (
            <button key={value} type="button" aria-pressed={value === mark} onClick={() => setMark(value === mark ? null : value)}>
              {name}
            </button>
          ))}
        </div>
        {mark && (
          <>
            <p className="quiet">{t('Now paint on the car. Beside it, dragging still turns the view, and so do two fingers.')}</p>
            <div className={styles.row}>
              <Segments label={t('Size of the brush')} options={SIZES} value={radius} onChange={setRadius} />
              {mark === 'other' && <input type="color" value={own.other} aria-label={t('The other colour')} onChange={(event) => changeOwn({ other: event.target.value })} />}
            </div>
          </>
        )}
        <p>{t('Or where it usually comes through:')}</p>
        <div className={styles.brushes}>
          <button type="button" onClick={() => viewer.own.gather('rust', 0.35)}>
            {t('A little rust')}
          </button>
          <button type="button" onClick={() => viewer.own.gather('rust', 0.85)}>
            {t('A lot of rust')}
          </button>
          <button type="button" onClick={() => viewer.own.gather('mud', 0.6)}>
            {t('Mud from the road')}
          </button>
          <button type="button" onClick={() => viewer.own.clean()}>
            {t('Clean it all')}
          </button>
        </div>

        <h3 className={styles.title}>{t('Photos on the bodywork')}</h3>
        <p>{t('What a photo shows of the car is laid on it: rust, stickers, dirt. You show where it was taken from by touching a few spots.')}</p>
        <div className={styles.brushes}>
          <button
            type="button"
            onClick={() => {
              setMark(null);
              setPhoto('body');
            }}
          >
            {own.laid ? t('Lay on another one') : t('Lay on a photo')}
          </button>
          {own.laid && (
            <button type="button" onClick={() => changeOwn({ laid: undefined })}>
              {t('Take them off')}
            </button>
          )}
        </div>

        <h3 className={styles.title}>{t('Seats and doors')}</h3>
        <div className={styles.row}>
          <span>{own.seats ? t('Your cloth') : t('Black, as from Ford')}</span>
          <button
            type="button"
            onClick={() => {
              viewer.lookFrom(seats);
              setPhoto('seats');
            }}
          >
            {t('From a photo')}
          </button>
        </div>
        {own.seats && <Cloth own={own} seats={own.seats} />}

        <h3 className={styles.title}>{t('And then')}</h3>
        <p>{t('It greets you when you come back to this browser, and is on all pages with your Taunus.')}</p>
        <div className={styles.brushes}>
          <button
            type="button"
            onClick={() => {
              const { id, first, car } = version;
              keep(newOwn(car!, id, first!));
            }}
          >
            {t('Start again')}
          </button>
          <Link to={`/${own.car}/models`} className={styles.forget} onClick={() => keep(null)}>
            {t('Forget my Taunus')}
          </Link>
        </div>
      </SidePanel>
      <Dock>
        <Views inside />
      </Dock>
      {photo === 'paint' && (
        <ColourFromPhoto
          onClose={() => setPhoto(null)}
          onChoose={(hex) => {
            changeOwn({ paint: { hex, metallic: false } });
            setPhoto(null);
          }}
        />
      )}
      {photo === 'seats' && (
        <CoverFromPhoto
          onClose={() => setPhoto(null)}
          onChoose={(pixels) => {
            const cover: CoverPicture = { pixels, perMetre: own.seats?.perMetre ?? 4 };
            changeOwn({ seats: cover, ...(own.doors && { doors: cover }) });
            setPhoto(null);
          }}
        />
      )}
    </>
  );
}

/** From where to look at the car, also into it. */
function Views({ inside = false }: { inside?: boolean }) {
  const viewer = useViewer();
  return (
    <>
      {VIEWS.filter(({ id }) => ['left', 'right', 'front', 'rear', 'above', ...(inside ? ['cabin'] : [])].includes(id)).map((view) => (
        <button key={view.id} type="button" onClick={() => viewer.lookFrom(view)}>
          {view.name}
        </button>
      ))}
      <Reset
        onReset={() => {
          viewer.tidyUp();
          viewer.camera.reset();
        }}
      />
    </>
  );
}

/** A paint out of a photo can be corrected, and may be one of Ford's after all. */
function FromPhoto({ paint, family }: { paint: { hex: string; metallic: boolean }; family: Family }) {
  const [taken] = useState(paint.hex);
  const [brighter, setBrighter] = useState(0);
  const [id, nearest] = nearestTo(paint.hex, family);
  return (
    <>
      <Range
        name={t('Lighter or darker')}
        value={0.5 + brighter / BRIGHTER / 2}
        onChange={(share) => {
          const steps = (share - 0.5) * 2 * BRIGHTER;
          setBrighter(steps);
          changeOwn({ paint: { ...paint, hex: toHex(fromHex(taken), steps) } });
        }}
      />
      <label className={styles.check}>
        <input type="checkbox" checked={paint.metallic} onChange={(event) => changeOwn({ paint: { ...paint, metallic: event.target.checked } })} />
        {t('Metallic')}
      </label>
      <div className={styles.row}>
        <span className={styles.paint} style={{ background: nearest.hex }} />
        <span>{t('Most like Ford’s {name}', { name: nameOf(nearest) })}</span>
        <button type="button" onClick={() => changeOwn({ paint: id })}>
          {t('Take that')}
        </button>
      </div>
    </>
  );
}

/** Of the paints that Ford Argentina sold. */
function nearestTo(hex: string, { colours }: Family): [id: string, colour: Colour] {
  return Object.entries(colours)
    .filter(([id]) => id.startsWith('ar-'))
    .reduce((best, one) => (difference(one[1].hex, hex) < difference(best[1].hex, hex) ? one : best));
}

function Cloth({ own, seats }: { own: OwnTaunus; seats: CoverPicture }) {
  const change = (perMetre: number) => {
    const cover = { ...seats, perMetre };
    changeOwn({ seats: cover, ...(own.doors && { doors: cover }) });
  };
  return (
    <>
      <Range name={t('Size of the pattern')} value={(8 - seats.perMetre) / 7.5} onChange={(share) => change(8 - share * 7.5)} />
      <label className={styles.check}>
        <input type="checkbox" checked={Boolean(own.doors)} onChange={(event) => changeOwn({ doors: event.target.checked ? seats : undefined })} />
        {t('On the door panels as well')}
      </label>
      <div className={styles.brushes}>
        <button type="button" onClick={() => changeOwn({ seats: undefined, doors: undefined })}>
          {t('Back to black')}
        </button>
      </div>
    </>
  );
}

function Range({ name, value, onChange }: { name: string; value: number; onChange: (value: number) => void }) {
  return (
    <label className={styles.range}>
      <span>{name}</span>
      <input type="range" min={0} max={1} step={0.01} value={value} onChange={(event) => onChange(event.target.valueAsNumber)} />
    </label>
  );
}
