import { useRef } from 'react';
import { useStore } from 'zustand';
import { t } from '../../../lang';
import { useViewer } from '../viewer';
import styles from './Ignition.module.css';

const LONG = 350; // milliseconds from which on a press turns the starter for as long as it lasts

/**
 * The lock with its key. A click starts the engine, as somebody who knows the car does: they hold the key until it has
 * caught. Whoever holds it down decides that for themselves. Another click switches it off.
 */
export function Ignition() {
  const { running } = useViewer();
  const { life, controls: { key } } = useStore(running.state);
  const pressed = useRef(0);
  const isOn = key !== 'off';
  return (
    <button
      type="button"
      className={styles.lock}
      data-key={key}
      aria-label={isOn ? t('Switch the engine off') : t('Start the engine')}
      aria-busy={life === 'waking'}
      onPointerDown={({ timeStamp, currentTarget, pointerId }) => {
        currentTarget.setPointerCapture(pointerId);
        pressed.current = isOn ? 0 : timeStamp;
        if (!isOn) running.turnKey('start');
      }}
      onPointerUp={({ timeStamp }) => {
        if (!pressed.current) return;
        if (timeStamp - pressed.current > LONG) running.turnKey('on');
        else running.startUp();
      }}
      onClick={(event) => {
        // The keyboard sends no pointer.
        if (event.detail === 0) return void (isOn ? running.turnKey('off') : running.startUp());
        if (isOn && !pressed.current) running.turnKey('off');
        pressed.current = 0;
        // Or the handbrake, which is the space bar, would turn the key again.
        event.currentTarget.blur();
      }}
    >
      <svg viewBox="0 0 40 40" aria-hidden="true">
        <circle cx="20" cy="20" r="18" />
        <g>
          <circle cx="20" cy="20" r="11" />
          <rect x="18.4" y="11.5" width="3.2" height="17" rx="1.6" />
        </g>
      </svg>
      <span>{isOn ? t('Switch off') : t('Start')}</span>
    </button>
  );
}
