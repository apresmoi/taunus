import { figure, t } from '../../lang';
import { type ReactNode, useEffect, useEffectEvent, useLayoutEffect, useRef, useState } from 'react';
import { fileOf, useCar } from '../../cars/car';
import { CoversContext, useCover } from '../../ui/covers';
import type { PhotoView, Viewpoint } from '../../viewer/camera/viewpoints';
import type { Covers } from '../../viewer/covers';
import styles from './PhotoDock.module.css';

interface PhotoDockProps {
  viewpoints: Viewpoint[];
  photo: PhotoView | null;
  photoCovers: Covers;
  onPhoto: (index: number) => void;
  onClose: () => void;
  hint: { mouse: string; touch: string };
  hintOn: boolean;
  hintOnNarrow?: boolean;
  shade?: boolean;
}

export function PhotoDock({ viewpoints, photo, photoCovers, onPhoto, onClose, hint, hintOn, hintOnNarrow = true, shade = false }: PhotoDockProps) {
  const car = useCar();
  const [fade, setFade] = useState(0);
  const [lastPhoto, setLastPhoto] = useState<PhotoView | null>(null);
  if (photo?.arrived && photo !== lastPhoto) setLastPhoto(photo);
  const shown = photo?.arrived ? photo : lastPhoto ?? photo;
  const viewpoint = shown && viewpoints[shown.index];
  const strip = useRef<HTMLElement>(null);
  const chosen = useRef<HTMLButtonElement>(null);
  const cover = useCover('bottom', strip);
  const index = photo?.index;
  const available = car.has.photos && viewpoints.length > 0;
  const close = useEffectEvent(onClose);

  useEffect(() => {
    const lifetime = new AbortController();
    const { signal } = lifetime;
    window.addEventListener('keydown', (event) => {
      if (event.key === 'Escape') close();
    }, { signal });
    strip.current?.addEventListener('wheel', (event) => {
      if (Math.abs(event.deltaY) <= Math.abs(event.deltaX)) return;
      event.preventDefault();
      strip.current?.scrollBy({ left: event.deltaY, behavior: 'instant' });
    }, { passive: false, signal });
    return () => lifetime.abort();
  }, [available]);

  useLayoutEffect(() => {
    chosen.current?.scrollIntoView({ block: 'nearest', inline: 'center' });
  }, [index]);

  const photos = fileOf(car, 'private/photos/');
  return (
    <>
      {available && photo && shown?.index !== photo.index && (
        <img hidden alt="" src={`${photos}large/${viewpoints[photo.index].file}`} />
      )}
      {available && shown && viewpoint && (
        <div
          className={styles.frame}
          data-arrived={photo?.arrived ?? false}
          data-shade={shade}
          style={{ left: shown.frame.x, top: shown.frame.y, width: shown.frame.width, height: shown.frame.height }}
        >
          <img alt="" src={`${photos}large/${viewpoint.file}`} style={{ opacity: fade / 100, backgroundImage: `url("${photos}thumbs/${viewpoint.file}")` }} />
        </div>
      )}
      <div className={styles.dock} data-strip={available ? '' : undefined}>
        <p className={styles.hint} data-shown={hintOn && (!available || !photo)} data-narrow={hintOnNarrow}>
          <span className={styles.mouse}>{hint.mouse}</span>
          <span className={styles.touch}>{hint.touch}</span>
        </p>
        {available && (
          <>
            <CoversContext value={photoCovers}>
              <Compare index={index} onClose={onClose}>
                <input type="range" min="0" max="100" value={fade} onChange={(event) => setFade(event.target.valueAsNumber)} aria-label={t('Fade the photo over the 3D view')} />
              </Compare>
            </CoversContext>
            <nav ref={cover} className={styles.strip} aria-label={t('Photos')}>
              <span>{t('Fly to a photo')}</span>
              {viewpoints.map(({ file, width, height }, number) => (
                <button
                  type="button"
                  key={file}
                  ref={number === index ? chosen : undefined}
                  data-number={figure(number + 1)}
                  title={t('Fly to photo {number}', { number: figure(number + 1) })}
                  aria-label={t('Fly to photo {number}', { number: figure(number + 1) })}
                  aria-current={number === index || undefined}
                  style={{ aspectRatio: `${width} / ${height}` }}
                  onClick={() => onPhoto(number)}
                >
                  <img alt="" draggable={false} src={`${photos}thumbs/${file}`} />
                </button>
              ))}
            </nav>
          </>
        )}
      </div>
    </>
  );
}

function Compare({ index, onClose, children }: { index?: number; onClose: () => void; children: ReactNode }) {
  return (
    <div ref={useCover('bottom')} className={styles.compare} data-shown={index !== undefined} role="group" aria-label={t('Compare with the photo')}>
      <span>{index !== undefined && t('Photo {number}', { number: figure(index + 1) })}</span>
      <label>{t('3D {slider} Photo', { slider: children })}</label>
      <button type="button" onClick={onClose}>{t('Close')}</button>
    </div>
  );
}
