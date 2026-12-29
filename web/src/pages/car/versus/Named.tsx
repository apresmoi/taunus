import { type Family, fullName, lineOf, type Sold, type Version } from '../../../data/family';
import { SideView } from '../../../features/family/SideView';
import { Swatches } from '../../../features/family/Swatches';
import { t } from '../../../lang';
import { useCover } from '../../../ui/covers';
import { Choice, Menu } from '../../../ui/Menu';
import styles from './Versus.module.css';

interface NamedProps {
  family: Family;
  version: Version;
  /** Null if it is in none of that version's paints. */
  colour: string | null;
  place: 'first' | 'second';
  onChoose: (sold: Sold) => void;
}

/** Which car stands on this side, with all the others to put there instead, and its paints. */
export function Named({ family, version, colour, place, onChoose }: NamedProps) {
  const name = fullName(family, version);
  return (
    <div className={styles.named} data-place={place} ref={useCover('top')}>
      <Menu align="below" label={t('{name}, {years}. Change the model', { name, years: version.years })} name={<><strong>{name}</strong> <span>{version.years}</span></>}>
        <div className={styles.cars}>
          {family.groups.map((group) => {
            const versions = family.versions.filter((one) => one.group === group.id && one.car);
            if (!versions.length) return null;
            return (
              <section key={group.id}>
                <h3>{[family.lines.length > 1 && lineOf(family, versions[0]).name, group.title].filter(Boolean).join(' · ')}</h3>
                {versions.map((one) => (
                  <Choice key={one.id} onChoose={() => onChoose({ version: one, colour: one.first! })}>
                    <SideView family={family} version={one} colour={one.first!} />
                    <span>
                      <strong>{one.name}</strong> {[one.market, one.years].filter(Boolean).join(', ')}
                    </span>
                  </Choice>
                ))}
              </section>
            );
          })}
        </div>
      </Menu>
      <Swatches family={family} version={version} chosen={colour} onChoose={onChoose} />
    </div>
  );
}
