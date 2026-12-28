import { t } from '../../lang';
import { Suspense, use, useLayoutEffect, useRef, useState } from 'react';
import { Navigate, useNavigate, useParams } from 'react-router';
import { useStore } from 'zustand';
import { Lost } from '../../app/Lost';
import { useTitle } from '../../app/title';
import { TopBar } from '../../app/TopBar';
import { fileOf, useCar } from '../../cars/car';
import { type Guide, loadGuide } from '../../data/guide';
import { PartCard } from '../../features/parts/PartCard';
import { PhotoDock } from '../../features/photos/PhotoDock';
import { usePhotoViewer } from '../../features/photos/photo-viewer';
import { CoversContext } from '../../ui/covers';
import { Segments } from '../../ui/Segments';
import { ViewerMessage } from '../../ui/ViewerMessage';
import type { Look } from '../../viewer/bay/bay-scene';
import { BayViewer } from '../../viewer/bay/bay-viewer';
import type { Covers } from '../../viewer/covers';
import names from '../../viewer/names/names.module.css';
import styles from './EnginePage.module.css';
import { ModelList } from './ModelList';
import { NoiseCard } from './NoiseCard';

const LOOKS: { value: Look; name: string }[] = [{ value: 'color', name: t('Colour') }, { value: 'surface', name: t('Surface') }];
const TABS = [
  { value: 'noises', name: t('Noises') },
  { value: 'parts', name: t('Parts') },
] as const;
const HINT = {
  mouse: t('Drag to turn, scroll to zoom, Shift-drag to move, double-click to centre. Click a part to see its name.'),
  touch: t('Drag to turn, pinch to zoom, two fingers to move, double-tap to centre. Tap a part to see its name.'),
};

/** A photographic scan of the owner's engine bay, with where its noises come from. */
export function EnginePage() {
  const car = useCar();
  const { '*': place = '' } = useParams();
  // The diagnosis was here once. Now it is with the whole car.
  if (place.startsWith('diagnose')) return <Navigate to={`/${car.id}/${place}`} replace />;
  return car.has.scan ? <Engine key={car.id} /> : <Lost />;
}

function Engine() {
  const car = useCar();
  useTitle(t('Engine bay'));
  const guide = use(loadGuide(car));
  const layer = useRef<HTMLDivElement>(null);
  const { host, viewer, covers, photoCovers, failure, used } = usePhotoViewer(t('3D model of the engine bay'), (canvas, model, photos) =>
    new BayViewer(canvas, layer.current!, model, photos, {
      guide,
      scan: fileOf(car, 'private/scan/'),
      noises: car.has.noises ? fileOf(car, 'private/noise/') : undefined,
    }),
  );
  return (
    <CoversContext value={covers}>
      <div ref={host} />
      <div ref={layer} className={names.layer} />
      {viewer ? <EngineView viewer={viewer} photoCovers={photoCovers} guide={guide} used={used} /> : <ViewerMessage failure={failure} />}
    </CoversContext>
  );
}

function EngineView({ viewer, photoCovers, guide, used }: { viewer: BayViewer; photoCovers: Covers; guide: Guide; used: boolean }) {
  const state = useStore(viewer.state);
  if (!state.ready || state.failure) return <ViewerMessage failure={state.failure} progress={state.progress} />;
  return <Controls viewer={viewer} photoCovers={photoCovers} guide={guide} used={used} />;
}

function Controls({ viewer, photoCovers, guide, used }: { viewer: BayViewer; photoCovers: Covers; guide: Guide; used: boolean }) {
  const car = useCar();
  const navigate = useNavigate();
  const { '*': place = '' } = useParams();
  const [section, item] = place.split('/');
  const { look, parts, chosen, noises, viewpoints, photo, noiseError } = useStore(viewer.state);
  const tab = section === 'parts' || !noises.length ? 'parts' : 'noises';
  const noise = tab === 'noises' ? (noises.find(({ id }) => id === item) ?? noises[0]) : undefined;
  const problem = noise && guide.problems.find(({ id }) => id === noise.id);
  const part = chosen?.guidePart;
  const [noiseDetails, setNoiseDetails] = useState(true);
  const go = (next: string) => navigate(`/${car.id}/${next}`);
  const openNoise = (id: string) => go(`engine/noises/${id}`);

  useLayoutEffect(() => viewer.choosePart(null), [place, viewer]);
  useLayoutEffect(() => viewer.showParts(tab === 'parts'), [tab, viewer]);
  useLayoutEffect(() => { void viewer.showNoise(noise ?? null, tab === 'noises'); }, [noise, tab, viewer]);
  return (
    <>
      <PhotoDock viewpoints={viewpoints} photo={photo} photoCovers={photoCovers} onPhoto={(index) => viewer.visit(index)} onClose={() => viewer.closePhoto()} hint={HINT} hintOn={!used} hintOnNarrow={false} shade />
      <CoversContext value={photoCovers}>
        <TopBar edge="top">
          <Segments label={t('Show on the model')} options={TABS.filter(({ value }) => value === 'parts' || noises.length)} value={tab} onChange={(next) => go(`engine/${next}`)} />
          <Segments label={t('Show the model in')} options={LOOKS} value={look} onChange={(next) => viewer.setLook(next)} />
          <button className={styles.reset} type="button" aria-label={t('Reset view')} onClick={() => viewer.reset()}>
            ↺
          </button>
        </TopBar>
      </CoversContext>
      <div className={styles.panels} data-photo={photo !== null}>
        {tab === 'parts' ? (
          <ModelList label="Parts" entries={parts} chosen={chosen} onChoose={(one) => viewer.choosePart(one, true)} onPoint={(one) => viewer.pointAtPart(one)} />
        ) : (
          <ModelList label="Noises" entries={noises} chosen={noise} onChoose={({ id }) => openNoise(id)}>
            {car.has.microphones && (
              <button type="button" className={styles.more} onClick={() => go('microphones')}>
                {t('Where the microphones were ›')}
              </button>
            )}
          </ModelList>
        )}
        {noise && (
          <NoiseCard
            noise={noise}
            audio={viewer.audioOf(noise)}
            error={noiseError}
            open={noiseDetails}
            onToggle={() => setNoiseDetails(!noiseDetails)}
            onCause={problem && (() => go(`diagnose/${problem.id}`))}
          />
        )}
        {part && tab === 'parts' && (
          <div className={styles.part}>
            <Suspense>
              <PartCard part={part} guide={guide} onClose={() => viewer.choosePart(null)} onProblem={({ id }) => go(`diagnose/${id}`)} />
            </Suspense>
          </div>
        )}
      </div>
    </>
  );
}
