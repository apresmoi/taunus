import { useEffect, useLayoutEffect, useRef } from 'react';
import { useCover } from '../../ui/covers';
import { type Noise, placeInWords } from '../../viewer/bay/noises';
import styles from './EnginePage.module.css';

interface NoiseCardProps {
  noise: Noise;
  audio?: string;
  error: string;
  open: boolean;
  onToggle: () => void;
  onCause?: () => void;
}

export function NoiseCard({ noise, audio, error, open, onToggle, onCause }: NoiseCardProps) {
  const card = useRef<HTMLElement>(null);
  const recording = useRef<HTMLAudioElement>(null);
  const cover = useCover(undefined, card);
  useLayoutEffect(() => {
    if (card.current) card.current.scrollTop = 0;
  }, [noise]);
  useEffect(() => {
    const element = recording.current!;
    if (audio) element.src = audio;
    return () => {
      element.pause();
      element.removeAttribute('src');
      element.load();
    };
  }, [audio]);

  return (
    <section ref={cover} className={styles.noise} aria-label="About this noise">
      <h2><button type="button" className={styles.fold} aria-expanded={open} onClick={onToggle}>{noise.name}</button></h2>
      {/* oxlint-disable-next-line jsx-a11y/media-has-caption -- The engine recording has no speech and is described below. */}
      <audio ref={recording} controls aria-label={`Recording of ${noise.name}`} />
      <div className={styles.details} hidden={!open}>
        <p>{noise.description}</p>
        {noise.recorded && <p className="quiet">Recorded on {new Date(noise.recorded).toLocaleDateString('en-GB', { day: 'numeric', month: 'long', timeZone: 'UTC' })}.</p>}
        <dl>
          <dt>Where</dt>
          <dd>{placeInWords(noise)}</dd>
          <dt>Could be</dt>
          <dd>{noise.candidates.join('. ') || 'The engine as a whole.'}</dd>
          <dt>How to check</dt>
          <dd>{noise.wouldConfirm || 'Nothing to check.'}</dd>
        </dl>
        {!!noise.evidence?.length && (
          <details key={noise.id} className="quiet">
            <summary>How do we know?</summary>
            {noise.evidence.map((line) => <p key={line}>{line}</p>)}
          </details>
        )}
        {error && <p role="status">{error}</p>}
        {onCause && <button className={styles.cause} type="button" onClick={onCause}>Find the cause step by step</button>}
      </div>
    </section>
  );
}
