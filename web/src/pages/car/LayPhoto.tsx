import { useEffect, useState } from 'react';
import { openPhoto } from '../../features/yours/photo';
import { Stage } from '../../features/yours/PhotoDialog';
import { figure, t } from '../../lang';
import { useCover } from '../../ui/covers';
import { isNarrow } from '../../ui/narrow';
import { type Landmark, landmarksFrom } from '../../viewer/car/landmarks';
import { errorOf, match, missOf, type Pair, seenFrom, type Shot } from '../../viewer/car/match';
import type { PhotoSkin } from '../../viewer/look/skin';
import styles from './LayPhoto.module.css';
import { useViewer } from './viewer';

const LEAST = 6; // spots
const GOOD = 0.05; // metres by which they may be off
const USUAL_LENS = 1.55;

interface LayPhotoProps {
  /** The colour of the car's paint, as in CSS. */
  paint: string;
  onLaid: (laid: PhotoSkin) => void;
  onClose: () => void;
}

/** Leads through laying a photo on the bodywork: turn the car like in the photo, touch the same spots in it, and lay it on. */
export function LayPhoto({ paint, onLaid, onClose }: LayPhotoProps) {
  const viewer = useViewer();
  const cover = useCover(isNarrow() ? 'bottom' : 'left');
  const [photo, setPhoto] = useState<HTMLCanvasElement | null>(null);
  const [landmarks, setLandmarks] = useState<Landmark[]>([]);
  const [at, setAt] = useState(0); // which of them is asked for now
  const [touched, setTouched] = useState<Record<number, [x: number, y: number]>>({}); // pixels of the photo
  const [here, setHere] = useState<[x: number, y: number] | null>(null); // the finger is still down

  useEffect(() => viewer.tidyUp(), [viewer]); // it has to be shut
  const landmark = landmarks[at];
  useEffect(() => {
    viewer.marks.set('match', landmark ? [{ name: landmark.name, spot: landmark.at.clone(), kind: 'part', parts: [] }] : []);
    return () => viewer.marks.set('match', []);
  }, [viewer, landmark]);

  const half = photo ? Math.max(photo.width, photo.height) / 2 : 1;
  const pairs = photo ? Object.entries(touched).map(([index, [x, y]]): Pair => ({ at: landmarks[Number(index)].at, seen: [(x - photo.width / 2) / half, (photo.height / 2 - y) / half] })) : [];
  const shot = pairs.length >= LEAST - 1 ? match(pairs, { eye: viewer.scene.camera.position.clone(), rotation: viewer.scene.camera.quaternion.clone(), focal: USUAL_LENS }) : null;
  const metres = shot ? errorOf(shot, pairs) * scaleOf(shot) : Infinity;
  const isAsking = landmarks.length > 0 && at < landmarks.length;

  const next = (now = touched) => {
    let index = at + 1;
    while (index in now) index++;
    setAt(index);
  };
  const spotOf = (index: number): [x: number, y: number] | null => {
    const seen = shot && seenFrom(shot, landmarks[index].at);
    return seen && [seen[0] * half + photo!.width / 2, photo!.height / 2 - seen[1] * half];
  };
  const mark = ([x, y]: [number, number], kind: string, key: string) => <i key={key} className={kind} style={{ left: `${(x / photo!.width) * 100}%`, top: `${(y / photo!.height) * 100}%` }} />;
  const expected = isAsking && !(at in touched) ? spotOf(at) : null;
  const worst = shot && Object.keys(touched).map(Number).reduce((one, other) => (missAt(shot, other) > missAt(shot, one) ? other : one));
  function missAt(from: Shot, index: number): number {
    return missOf(from, pairs[Object.keys(touched).indexOf(String(index))]);
  }

  return (
    <section ref={cover} className={styles.match} aria-label={t('A photo on the car')}>
      <header>
        <h2>{t('A photo on the car')}</h2>
        <button type="button" aria-label={t('Close')} onClick={onClose}>
          ×
        </button>
      </header>
      {!photo ? (
        <>
          <p>{t('Take it in even light, in the shade or under clouds, with the whole side of the car in it. Six to eight photos from all around cover it.')}</p>
          <label className={styles.open}>
            {t('Choose a photo')}
            <input type="file" accept="image/*" onChange={(event) => event.target.files?.[0] && openPhoto(event.target.files[0]).then(setPhoto, () => {})} />
          </label>
        </>
      ) : (
        <>
          <Stage
            photo={photo}
            marks={
              <>
                {Object.entries(touched).map(([index, spot]) => mark(spot, styles.spot, index))}
                {expected && mark(expected, styles.expected, 'expected')}
              </>
            }
            onPoint={(_, x, y) => isAsking && setHere([x, y])}
            onDone={() => {
              if (!here || !isAsking) return;
              const now = { ...touched, [at]: here };
              setTouched(now);
              setHere(null);
              next(now);
            }}
          />
          {!landmarks.length ? (
            <>
              <p>{t('Turn the car until it stands like the one in your photo. Roughly is enough.')}</p>
              <footer>
                <button type="button" className={styles.main} onClick={() => setLandmarks(landmarksFrom(viewer.scene, viewer.scene.camera.position))}>
                  {t('It stands like that')}
                </button>
              </footer>
            </>
          ) : isAsking ? (
            <>
              <p>
                {t('Touch in the photo what is marked on the car: {spot}', { spot: <b>{landmark.name}</b> })}{' '}
                <span className="quiet">{t('{done} of {all}', { done: Object.keys(touched).length, all: landmarks.length })}</span>
              </p>
              <footer>
                <button type="button" onClick={() => next()}>
                  {t('It can’t be seen')}
                </button>
                {pairs.length >= LEAST && (
                  <button type="button" onClick={() => setAt(landmarks.length)}>
                    {t('That is enough')}
                  </button>
                )}
              </footer>
            </>
          ) : shot && pairs.length >= LEAST ? (
            <>
              <p>
                {metres < GOOD
                  ? t('The spots fit to about {n} cm.', { n: figure(metres * 100, 0) })
                  : t('The spots don’t fit together well: they are about {n} cm off. Perhaps one is in the wrong place, or it is another body.', { n: figure(metres * 100, 0) })}
              </p>
              <footer>
                {metres >= GOOD && (
                  <button type="button" onClick={() => setAt(worst!)}>
                    {t('Touch again: {name}', { name: landmarks[worst!].name })}
                  </button>
                )}
                <button type="button" className={styles.main} onClick={() => onLaid(viewer.own.lay(photo, shot, paint, false))}>
                  {t('Lay on rust and marks')}
                </button>
                <button type="button" onClick={() => onLaid(viewer.own.lay(photo, shot, paint, true))}>
                  {t('Lay on everything')}
                </button>
              </footer>
              <p className="quiet">{t('Rust and marks leaves out what is only paint in the sun or in the shade.')}</p>
            </>
          ) : (
            <>
              <p>{t('At least {n} spots are needed. Turn the car a little, or take a photo that shows more of it.', { n: LEAST })}</p>
              <footer>
                <button
                  type="button"
                  onClick={() => {
                    setLandmarks([]);
                    setTouched({});
                    setAt(0);
                  }}
                >
                  {t('Once more')}
                </button>
              </footer>
            </>
          )}
        </>
      )}
    </section>
  );
}

/** Metres on the car for a half of the photo's longer side. */
function scaleOf({ eye, focal }: Shot): number {
  return eye.length() / focal;
}
