import { useStore } from 'zustand';
import { t } from '../../../lang';
import { Menu, Switch } from '../../../ui/Menu';
import { type Pace as PaceKind, SLOWLY } from '../../../viewer/car/running';
import { useViewer } from '../viewer';

const PACES: { id: PaceKind; name: string; short: string; note?: string }[] = [
  { id: 'life', name: t('As it is'), short: '1×' },
  { id: 'slow', name: t('Slow motion'), short: `1/${Math.round(1 / SLOWLY)}`, note: t('with its sound') },
  { id: 'strobe', name: t('Stroboscope'), short: t('Strobe'), note: t('while it runs on') },
];

/** How fast one sees it. */
export function Pace() {
  const { running } = useViewer();
  const { pace } = useStore(running.state);
  return (
    <Menu name={PACES.find(({ id }) => id === pace)?.short ?? t('Replay')} label={t('How fast you see it')} lit={pace !== 'life'}>
      {PACES.map(({ id, name, note }) => (
        <Switch key={id} on={id === pace} onSwitch={() => running.setPace(id)} note={note}>
          {name}
        </Switch>
      ))}
    </Menu>
  );
}
