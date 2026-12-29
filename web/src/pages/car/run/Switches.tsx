import { useStore } from 'zustand';
import { t } from '../../../lang';
import { Menu, Switch } from '../../../ui/Menu';
import { useViewer } from '../viewer';
import { switchSignal } from './hands';

const TOOT = 450; // milliseconds

/** What there is to switch on the dashboard. */
export function Switches() {
  const { running } = useViewer();
  const { controls: { headlamps, wipers, horn, indicators } } = useStore(running.state);
  const signals = [
    { side: 'left', name: t('Turn signal, left'), note: 'Z' },
    { side: 'right', name: t('Turn signal, right'), note: 'X' },
    { side: 'both', name: t('Hazard lights'), note: 'B' },
  ] as const;
  return (
    <Menu name={t('Lights, horn')} lit={headlamps !== 'off' || wipers || indicators !== 'off'}>
      {signals.map(({ side, name, note }) => (
        <Switch key={side} on={indicators === side} onSwitch={() => switchSignal(running, side)} note={note}>
          {name}
        </Switch>
      ))}
      <Switch on={headlamps === 'dipped'} onSwitch={(on) => running.set({ headlamps: on ? 'dipped' : 'off' })} note="L">
        {t('Low beam')}
      </Switch>
      <Switch on={headlamps === 'main'} onSwitch={(on) => running.set({ headlamps: on ? 'main' : 'off' })}>
        {t('High beam')}
      </Switch>
      <Switch on={wipers} onSwitch={(on) => running.set({ wipers: on })}>
        {t('Wipers')}
      </Switch>
      <Switch
        on={horn}
        note="H"
        onSwitch={() => {
          running.set({ horn: true });
          setTimeout(() => running.set({ horn: false }), TOOT);
        }}
      >
        {t('Horn')}
      </Switch>
    </Menu>
  );
}
