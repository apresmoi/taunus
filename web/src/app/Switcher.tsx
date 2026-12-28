import { Suspense, use } from 'react';
import { Link, useLocation } from 'react-router';
import { cars } from 'virtual:cars';
import { useCar } from '../cars/car';
import { useShown } from '../cars/shown';
import type { Car } from '../cars/types';
import { addressOf, type Family, loadFamily, type Version } from '../data/family';
import { addressOfOwn, MINE, useOwn } from '../data/own-taunus';
import { SideView } from '../features/family/SideView';
import { t } from '../lang';
import { Menu, useCloseMenu } from '../ui/Menu';
import { pageAt, pagesOf } from './pages';
import styles from './Switcher.module.css';

/** These say as much about another car. From everywhere else one goes to that car itself. */
const STAYS = /^(diagnose|data|tune|books)(\/|$)/;
const BLACK = '#0d0c0d';
/** The groups of family.json that there are 3D bodies for, as the two columns of the list. */
const COUPES = ['coupe-1981', 'coupe-1975'];
const SALOONS = ['saloon-1981', 'saloon-1974'];

/** Which Taunus the pages are about, and all the others to change to. */
export function Switcher() {
  const car = useCar();
  const sold = useShown((all) => all[car.id]);
  const [name, years] = sold ? [sold.version.name, sold.version.years] : [car.name.replace(/ coupé| saloon| sedán/, ''), car.year];
  const [, model] = /^(?:Taunus )?(.*)$/.exec(name)!;
  return (
    <div className={styles.switcher}>
      <Menu
        align="below"
        label={t('Taunus {model}, {years}. Change the model', { model, years })}
        name={<><b>Taunus </b><strong>{model}</strong> <span>{years}</span></>}
      >
        <Suspense>
          <Models />
        </Suspense>
      </Menu>
    </div>
  );
}

function Models() {
  const family = use(loadFamily());
  const car = useCar();
  const shown = useShown((all) => all[car.id]);
  const own = useOwn((state) => state.own);
  const first = cars.find((one) => one.first);
  const real = first && family.versions.find((version) => version.car === first.id);
  const mine = own && family.versions.find(({ id }) => id === own.version);
  const to = useSamePage();
  const isOwn = shown?.colour === MINE;
  const group = (id: string) => {
    const { title } = family.groups.find((one) => one.id === id)!;
    return (
      <section key={id} aria-label={title}>
        <h3>{title}</h3>
        {family.versions
          .filter((version) => version.group === id)
          .map((version) => (
            <Model
              key={version.id}
              family={family}
              version={version}
              to={to(addressOf({ version, colour: version.first! }), cars.find((one) => one.id === version.car)!)}
              on={shown?.version === version && !isOwn}
              name={version.name}
              note={[version.market, version.years].filter(Boolean).join(', ')}
            />
          ))}
      </section>
    );
  };
  return (
    <div className={styles.models}>
      <div>
        {first && real && (
          <Model
            family={family}
            version={real}
            hex={BLACK}
            to={to(`/${first.id}`, first)}
            on={car === first && !shown}
            name={first.has.mine ? t('My car') : t('GT SP5, black')}
            note={first.has.mine ? `${first.name}, ${first.year}` : t('the real one that is modelled here')}
          />
        )}
        {own && mine && (
          <Model
            family={family}
            version={mine}
            hex={typeof own.paint === 'string' ? family.colours[own.paint].hex : own.paint.hex}
            to={addressOfOwn(own)}
            on={isOwn}
            name={t('Yours, as it is')}
            note={`${mine.name}, ${mine.years}`}
          />
        )}
        {COUPES.map(group)}
      </div>
      <div>{SALOONS.map(group)}</div>
      <All />
    </div>
  );
}

/** Makes the address of a car into that of the page that is open now, if this car has it too. */
function useSamePage(): (address: string, car: Car) => string {
  const { pathname, search } = useLocation();
  const here = pathname.split('/').slice(2).filter(Boolean).join('/');
  const look = here ? null : new URLSearchParams(search).get('look');
  return (address, car) => {
    const [path, asked] = address.split('?');
    const page = STAYS.test(here) && pageAt(pagesOf(car, t), here) ? `/${here}` : '';
    const all = new URLSearchParams(asked);
    if (look) all.set('look', look);
    return `${path}${page}${all.size ? `?${all}` : ''}`;
  };
}

interface ModelProps {
  family: Family;
  version: Version;
  /** Its paint, if that isn't the first one of the version. */
  hex?: string;
  to: string;
  /** Whether it is the one that is shown. */
  on: boolean;
  name: string;
  note: string;
}

function Model({ family, version, hex, to, on, name, note }: ModelProps) {
  const close = useCloseMenu();
  return (
    <Link to={to} onClick={close} className={styles.model} aria-current={on ? 'true' : undefined}>
      <SideView family={family} version={version} colour={version.first!} hex={hex} />
      <span className={styles.words}>
        <strong>{name}</strong>
        <span>{note}</span>
      </span>
    </Link>
  );
}

function All() {
  const car = useCar();
  const close = useCloseMenu();
  return (
    <Link to={`/${car.id}/models`} onClick={close} className={styles.all}>
      {t('Compare them all, in every colour')}
    </Link>
  );
}
