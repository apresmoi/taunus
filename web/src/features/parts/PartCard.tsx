import { use } from 'react';
import { useCar } from '../../cars/car';
import type { Guide, GuidePart, Problem } from '../../data/guide';
import { loadSearchWords, wordsFor } from '../../data/search';
import { loadShop, waresFor } from '../../data/shop';
import { Card } from '../../ui/Panel';
import { Row } from '../../ui/Row';
import { BookLink } from '../books/BookLink';
import { Sources } from '../books/Sources';
import styles from './PartCard.module.css';
import { SearchWords } from './SearchWords';
import { WareView } from './WareView';

/** What the guide knows about a part, or as much of it as there is. */
export type PartInfo = Pick<GuidePart, 'id' | 'name' | 'es'> &
  Partial<GuidePart> & {
    /** Its node in the 3D models, and the group that this is in. */
    node?: string;
    group?: string;
    /** Where the size of its 3D model comes from. */
    size?: string;
  };

export interface Action {
  name: string;
  run: () => void;
}

interface PartCardProps {
  part: PartInfo;
  guide: Guide;
  /** What can be done with it on the model. */
  actions?: Action[];
  /** Leads to the parts that it is connected with. */
  connected?: Action[];
  onProblem: (problem: Problem) => void;
  onClose: () => void;
  /** Whether it lies over a panel on a narrow window. */
  over?: boolean;
}

/** What is known about a part, on a card beside the model. */
export function PartCard({ part, guide, actions = [], connected = [], onProblem, onClose, over }: PartCardProps) {
  const car = useCar();
  const wares = waresFor(use(loadShop(car)), part);
  const words = wordsFor(use(loadSearchWords(car)), part);
  const problems = guide.problemsWith(part);
  const { catalogue = [], manual = [], values = [] } = part;
  return (
    <Card label="About this part" onClose={onClose} over={over}>
      <h2>{part.name}</h2>
      <p className="quiet">{part.es}</p>
      {actions.length > 0 && (
        <p className={styles.actions}>
          {actions.map(({ name, run }) => (
            <button key={name} type="button" onClick={run}>
              {name}
            </button>
          ))}
        </p>
      )}
      {part.does && <p>{part.does}</p>}
      {part.where && <p>{part.where}</p>}
      <SearchWords key={`${part.group}:${part.node ?? part.id}`} entry={words} />
      {connected.length > 0 && (
        <>
          <h4>Connected with</h4>
          <Rows actions={connected} />
        </>
      )}
      {values.length > 0 && (
        <>
          <h4>Good to know</h4>
          <ul>
            {values.map(({ what, value, source }) => (
              <li key={what}>
                {what}: <b>{value}</b> (<Sources of={[source]} />)
              </li>
            ))}
          </ul>
        </>
      )}
      {problems.length > 0 && (
        <>
          <h4>Can be behind</h4>
          <Rows actions={problems.map((problem) => ({ name: problem.name, run: () => onProblem(problem) }))} />
        </>
      )}
      {catalogue.length + manual.length > 0 && (
        <>
          <h4>Look it up</h4>
          {catalogue.map(({ page, fig }) => (
            <p key={`${page}/${fig}`}>
              <BookLink book="parts" page={page} figure={fig}>
                Ford's parts book, page {page}, number {fig}
              </BookLink>
            </p>
          ))}
          {manual.map((page) => (
            <p key={page}>
              <BookLink book="workshop" page={page}>
                Workshop manual, page {page}
              </BookLink>
            </p>
          ))}
        </>
      )}
      {wares.length > 0 && (
        <>
          <h4>In the shops</h4>
          {wares.map((ware) => (
            <WareView key={ware.url + ware.code} ware={ware} />
          ))}
        </>
      )}
      {part.size && <p className={styles.size}>{part.size}</p>}
    </Card>
  );
}

function Rows({ actions }: { actions: Action[] }) {
  return (
    <div className={styles.rows}>
      {actions.map(({ name, run }, index) => (
        <Row key={index} onClick={run}>
          {name}
        </Row>
      ))}
    </div>
  );
}
