import { Suspense, use, useLayoutEffect, useRef, useState } from 'react';
import { useNavigate, useParams } from 'react-router';
import { useStore } from 'zustand';
import { Lost } from '../../app/Lost';
import { useTitle } from '../../app/title';
import { TopBar } from '../../app/TopBar';
import { fileOf, useCar } from '../../cars/car';
import { Guide, loadGuide } from '../../data/guide';
import { GuidePanel } from '../../features/guide/GuidePanel';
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

const EMPTY_GUIDE = new Guide({ note: '', parts: [], problems: [], findings: [] });
const LOOKS: { value: Look; name: string }[] = [{ value: 'color', name: 'Colour' }, { value: 'surface', name: 'Surface' }];
const TABS = [
  { value: 'diagnose', name: 'Diagnose' },
  { value: 'parts', name: 'Parts' },
  { value: 'noises', name: 'Noises' },
] as const;
const HINT = {
  mouse: 'Drag to turn, scroll to zoom, Shift-drag to move, double-click to centre. Click a part to see its name.',
  touch: 'Drag to turn, pinch to zoom, two fingers to move, double-tap to centre. Tap a part to see its name.',
};

export function EnginePage() {
  const car = useCar();
  return car.has.scan ? <Engine key={car.id} /> : <Lost />;
}

function Engine() {
  const car = useCar();
  useTitle('Engine bay');
  const guide = car.has.guide ? use(loadGuide(car)) : EMPTY_GUIDE;
  const layer = useRef<HTMLDivElement>(null);
  const { host, viewer, covers, photoCovers, failure, used } = usePhotoViewer('3D model of the engine bay', (canvas, model, photos) =>
    new BayViewer(canvas, layer.current!, model, photos, {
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
  const [section, item, seen] = place.split('/');
  const tab = TABS.find(({ value }) => value === section)?.value ?? null;
  const problem = tab === 'diagnose' && item !== 'seen' ? guide.problems.find(({ id }) => id === item) : undefined;
  const finding = tab === 'diagnose' && item === 'seen' ? guide.findings.find(({ id }) => id === seen) : undefined;
  const { look, parts, chosen, described, noises, viewpoints, photo, noiseError } = useStore(viewer.state);
  const noise = tab === 'noises' ? (item ? noises.find(({ id }) => id === item) : noises[0]) : undefined;
  const firstNoise = noises[0];
  const noiseProblem = noise && guide.problems.find(({ id }) => id === noise.id);
  const problemNoise = problem && noises.find(({ id }) => id === problem.id);
  const part = described ?? guide.parts.find(({ name }) => name === chosen?.name);
  const [openedGuide, setOpenedGuide] = useState(false);
  const [noiseDetails, setNoiseDetails] = useState(true);
  if (tab === 'diagnose' && !openedGuide) setOpenedGuide(true);
  const path = `/${car.id}/engine`;
  const go = (next = '') => navigate(next ? `${path}/${next}` : path);
  const openProblem = (id: string) => go(`diagnose/${id}`);
  const openNoise = (id: string) => go(`noises/${id}`);

  useLayoutEffect(() => viewer.choosePart(null), [place, viewer]);
  useLayoutEffect(() => {
    viewer.showParts(tab === 'parts');
    if (tab !== 'diagnose') viewer.showSuspects([], null);
  }, [tab, viewer]);

  useLayoutEffect(() => viewer.showFinding(finding), [finding, viewer]);
  useLayoutEffect(() => { void viewer.showNoise(noise ?? null, tab === 'noises'); }, [noise, tab, viewer]);
  const touchHint = tab === null;
  return (
    <>
      <PhotoDock viewpoints={viewpoints} photo={photo} photoCovers={photoCovers} onPhoto={(index) => viewer.visit(index)} onClose={() => viewer.closePhoto()} hint={HINT} hintOn={!used && tab !== 'diagnose'} hintOnNarrow={touchHint} shade />
      <CoversContext value={photoCovers}>
        <TopBar edge="top">
          <Segments label="Show the model in" options={LOOKS} value={look} onChange={(next) => viewer.setLook(next)} />
          <Segments
            label="Show on the model"
            options={TABS.filter(({ value }) => value === 'parts' || (value === 'diagnose' ? guide.problems.length || guide.findings.length : firstNoise))}
            value={tab}
            onChange={(next) => {
              if (next === tab) go();
              else if (next === 'noises' && firstNoise) openNoise(firstNoise.id);
              else go(next);
            }}
          />
          <button className={styles.reset} type="button" aria-label="Reset view" onClick={() => viewer.reset()}>
            <span className="long">Reset view</span><span className="short" aria-hidden="true">↺</span>
          </button>
        </TopBar>
      </CoversContext>
      <div className={styles.panels} data-photo={photo !== null} data-guide={tab === 'diagnose'}>
        {openedGuide && (
          <div hidden={tab !== 'diagnose'}>
            <GuidePanel
              guide={guide}
              problem={problem}
              finding={finding}
              onProblem={({ id }) => openProblem(id)}
              onFinding={({ id }) => go(`diagnose/seen/${id}`)}
              onList={() => go('diagnose')}
              onPart={(part) => viewer.describePart(part)}
              onSuspects={(suspects, current) => viewer.showSuspects(suspects, current)}
              extra={problemNoise && <button className={styles.listen} type="button" onClick={() => openNoise(problemNoise.id)}>Hear it, and see where it comes from</button>}
            />
          </div>
        )}
        <div hidden={tab !== 'parts'}>
          <ModelList
            label="Parts"
            entries={parts}
            chosen={chosen}
            onChoose={(part) => viewer.choosePart(part, true)}
            onPoint={(part) => viewer.pointAtPart(part)}
          />
        </div>
        <div hidden={tab !== 'noises'}>
          <ModelList label="Noises" entries={noises} chosen={noise} onChoose={({ id }) => openNoise(id)}>
            {car.has.microphones && (
              <button type="button" className={styles.more} onClick={() => navigate(`/${car.id}/microphones`)}>
                Where the microphones were ›
              </button>
            )}
          </ModelList>
        </div>
        {noise && (
          <NoiseCard
            noise={noise}
            audio={viewer.audioOf(noise)}
            error={noiseError}
            open={noiseDetails}
            onToggle={() => setNoiseDetails(!noiseDetails)}
            onCause={noiseProblem && (() => openProblem(noiseProblem.id))}
          />
        )}
        {part && tab !== 'noises' && (
          <div className={styles.part}>
            <Suspense>
              <PartCard
                part={part}
                guide={guide}
                over={tab === 'diagnose'}
                onClose={() => viewer.choosePart(null)}
                onProblem={({ id }) => openProblem(id)}
              />
            </Suspense>
          </div>
        )}
      </div>
    </>
  );
}
