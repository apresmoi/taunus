import { shortDay } from '../../ui/words';
import { t } from '../../lang';
import { useEffect, useLayoutEffect, useRef } from 'react';
import { useLocation } from 'react-router';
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
  const { state } = useLocation(); // whoever comes from a recording wants to hear it
  useLayoutEffect(() => {
    if (card.current) card.current.scrollTop = 0;
  }, [noise]);
  useEffect(() => {
    const element = recording.current!;
    if (audio) element.src = audio;
    if (audio && state?.play) element.play().catch(() => {}); // unless the browser waits for a click
    return () => {
      element.pause();
      element.removeAttribute('src');
      element.load();
    };
  }, [audio, state]);

  return (
    <section ref={cover} className={styles.noise} aria-label={t('About this noise')}>
      <h2><button type="button" className={styles.fold} aria-expanded={open} onClick={onToggle}>{noise.name}</button></h2>
      {/* oxlint-disable-next-line jsx-a11y/media-has-caption -- The engine recording has no speech and is described below. */}
      <audio ref={recording} controls aria-label={t('Recording of {name}', { name: noise.name })} />
      <div className={styles.details} hidden={!open}>
        <p>{noise.description}</p>
        {noise.recorded && <p className="quiet">{t('Recorded on {day}.', { day: shortDay(noise.recorded) })}</p>}
        <dl>
          <dt>{t('Where')}</dt>
          <dd>{placeInWords(noise)}</dd>
          <dt>{t('Could be')}</dt>
          <dd>{noise.candidates.join('. ') || t('The engine as a whole.')}</dd>
          <dt>{t('How to check')}</dt>
          <dd>{noise.wouldConfirm || t('Nothing to check.')}</dd>
        </dl>
        {!!noise.evidence?.length && (
          <details key={noise.id} className="quiet">
            <summary>{t('How do we know?')}</summary>
            {noise.evidence.map((line) => <p key={line}>{line}</p>)}
          </details>
        )}
        {error && <p role="status">{error}</p>}
        {onCause && <button className={styles.cause} type="button" onClick={onCause}>{t('Find the cause step by step')}</button>}
      </div>
    </section>
  );
}
