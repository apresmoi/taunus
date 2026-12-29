import { Suspense, use, useState } from 'react';
import { Link } from 'react-router';
import { cars } from 'virtual:cars';
import { useCar } from '../cars/car';
import { asShown, useSold } from '../cars/shown';
import type { Car } from '../cars/types';
import { addressOf, type Family, fullName, lineOf, loadFamily, type Version } from '../data/family';
import { addressOfOwn, MINE, useOwn } from '../data/own-taunus';
import { SideView } from '../features/family/SideView';
import { t } from '../lang';
import { Menu, useCloseMenu } from '../ui/Menu';
import { useSamePage } from './same-page';
import styles from './Switcher.module.css';

const BLACK = '#0d0c0d';

/** What a car goes by. */
interface Title {
  name: string;
  /** The same without its line, where there is only room for what tells it apart. */
  model: string;
  years: string | number;
}

function titleOf(name: string, line: string, years: string | number): Title {
  return { name, model: name.startsWith(`${line} `) ? name.slice(line.length + 1) : name, years };
}

/** The one that greets people is none of Ford's versions, and has the name of the car itself. */
function titleOfCar({ name, year }: Car): Title {
  const short = name.replace(/ coupé| saloon| sedán/, '');
  return titleOf(short, short.split(' ')[0], year);
}

function titleOfVersion(family: Family, version: Version): Title {
  return titleOf(fullName(family, version), lineOf(family, version).name, version.years);
}

/** Which Ford the pages are about, and all the others to change to. */
export function Switcher() {
  const car = useCar();
  const family = use(loadFamily());
  const sold = useSold();
  const { name, model, years } = sold ? titleOfVersion(family, sold.version) : titleOfCar(car);
  // The button is as wide as the longest of them all, so that nothing beside it moves when another one is chosen.
  const all = [...cars.map(titleOfCar), ...family.versions.filter((version) => version.car).map((version) => titleOfVersion(family, version))];
  const lines = (say: (title: Title) => string) => all.map(say).join('\n');
  return (
    <div className={styles.switcher}>
      <Menu
        align="below"
        label={t('{name}, {years}. Change the model', { name, years })}
        name={
          <span className={styles.name} data-widest={lines((one) => `${one.name}  ${one.years}`)} data-names={lines((one) => one.name)} data-models={lines((one) => one.model)}>
            <b>{name.slice(0, name.length - model.length)}</b>
            {model} <small>{years}</small>
          </span>
        }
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
  const shown = useSold();
  const own = useOwn((state) => state.own);
  const first = cars.find((one) => one.first);
  const real = first && family.versions.find((version) => version.car === first.id);
  const mine = own && family.versions.find(({ id }) => id === own.version);
  const to = useSamePage();
  const isOwn = shown?.colour === MINE;
  const current = shown?.version ?? family.versions.find((one) => one.car === car.id);
  const [line, setLine] = useState(current ? lineOf(family, current) : family.lines[0]);
  const groups = family.groups.filter((one) => one.line === line.id && family.versions.some((version) => version.group === one.id && version.car));
  const middle = Math.ceil(groups.length / 2);
  const group = (id: string) => {
    const { title } = family.groups.find((one) => one.id === id)!;
    return (
      <section key={id} aria-label={title}>
        <h3>{title}</h3>
        {family.versions
          .filter((version) => version.group === id && version.car)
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
      {family.lines.length > 1 && <nav className={styles.lines}>
        {family.lines.map((one) => <button key={one.id} aria-pressed={one === line} onClick={() => setLine(one)}>{one.name}</button>)}
      </nav>}
      <div>
        {first && real && lineOf(family, real) === line && (
          <Model
            family={family}
            version={real}
            hex={BLACK}
            to={to(`/${first.id}`, first)}
            on={car === first && !shown}
            name={first.has.mine ? t('My car') : t('{model}, black', { model: real.name })}
            note={first.has.mine ? `${first.name}, ${first.year}` : t('the real one that is modelled here')}
          />
        )}
        {own && mine && lineOf(family, mine) === line && (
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
        {groups.slice(0, middle).map(({ id }) => group(id))}
      </div>
      <div>{groups.slice(middle).map(({ id }) => group(id))}</div>
      <All />
    </div>
  );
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
    <p className={styles.all}>
      <Link to={asShown(`/${car.id}/models`)} onClick={close}>{t('All of them, in every colour')}</Link>
      <Link to={asShown(`/${car.id}/versus`)} onClick={close}>{t('Two side by side')}</Link>
    </p>
  );
}
