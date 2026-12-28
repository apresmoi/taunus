import { t } from '../../lang';
import { useEffect } from 'react';
import { Link } from 'react-router';
import { useStore } from 'zustand';
import { Lost } from '../../app/Lost';
import { useTitle } from '../../app/title';
import { TopBar } from '../../app/TopBar';
import { fileOf, useCar } from '../../cars/car';
import { PhotoDock } from '../../features/photos/PhotoDock';
import { usePhotoViewer } from '../../features/photos/photo-viewer';
import { ViewerMessage } from '../../ui/ViewerMessage';
import { CoversContext } from '../../ui/covers';
import { CabinViewer } from '../../viewer/cabin/cabin-viewer';
import type { Covers } from '../../viewer/covers';
import styles from './InsidePage.module.css';

const HINT = {
  mouse: t('Drag to look around, scroll to move closer. Step from photo to photo, or pick one.'),
  touch: t('Drag to look around, pinch to move closer. Step from photo to photo.'),
};

export function InsidePage() {
  const car = useCar();
  return car.has.cabin ? <Inside key={car.id} /> : <Lost />;
}

function Inside() {
  const car = useCar();
  useTitle(t('Cabin'));
  const { host, viewer, covers, photoCovers, failure, used } = usePhotoViewer(t('3D scene of the cabin'), (canvas, model, photos) =>
    new CabinViewer(canvas, model, photos, {
      model: fileOf(car, 'private/cabin/cabin.spz'),
      cameras: fileOf(car, 'private/cabin/cameras.json'),
      level: fileOf(car, 'private/photos/level.json'),
    }),
  );
  return (
    <CoversContext value={covers}>
      <div ref={host} />
      {viewer ? <InsideView viewer={viewer} photoCovers={photoCovers} used={used} /> : <ViewerMessage failure={failure} cabin />}
    </CoversContext>
  );
}

function InsideView({ viewer, photoCovers, used }: { viewer: CabinViewer; photoCovers: Covers; used: boolean }) {
  const car = useCar();
  const { ready, failure, progress, viewpoints, photo } = useStore(viewer.state);
  useEffect(() => {
    if (!ready || failure) return;
    const lifetime = new AbortController();
    window.addEventListener('keydown', (event) => {
      if (event.target instanceof HTMLInputElement || event.altKey || event.metaKey || event.ctrlKey) return;
      if (event.key === 'ArrowLeft') viewer.step(-1);
      if (event.key === 'ArrowRight') viewer.step(1);
    }, { signal: lifetime.signal });
    return () => lifetime.abort();
  }, [viewer, ready, failure]);

  if (!ready || failure) return <ViewerMessage failure={failure} progress={progress} cabin />;
  return (
    <>
      <PhotoDock viewpoints={viewpoints} photo={photo} photoCovers={photoCovers} onPhoto={(index) => viewer.visit(index)} onClose={() => viewer.closePhoto()} hint={HINT} hintOn={!used} />
      <CoversContext value={photoCovers}>
        <TopBar edge="top">
          <div className={styles.steps}>
            <button type="button" onClick={() => viewer.step(-1)}>{t('‹ Photo before')}</button>
            <button type="button" onClick={() => viewer.step(1)}>{t('Next photo ›')}</button>
          </div>
          <Link className={styles.model} to={`/${car.id}?look=dashboard`}>{t('The dashboard in 3D')}</Link>
        </TopBar>
      </CoversContext>
    </>
  );
}
