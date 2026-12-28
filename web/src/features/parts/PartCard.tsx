import { type ReactNode, use, useState } from 'react';
import { Link } from 'react-router';
import { useCar } from '../../cars/car';
import { answersAbout, loadAnswers } from '../../data/answers';
import type { Guide, GuidePart, Problem } from '../../data/guide';
import { loadMine } from '../../data/mine';
import { loadSearchWords, type SearchEntry, wordsFor } from '../../data/search';
import { loadShop, waresFor } from '../../data/shop';
import { beside, t } from '../../lang';
import { CopyButton } from '../../ui/CopyButton';
import { Card } from '../../ui/Panel';
import { Row } from '../../ui/Row';
import { BookLink } from '../books/BookLink';
import { Sources } from '../books/Sources';
import { Remarks } from '../mine/Remarks';
import styles from './PartCard.module.css';
import { inWords, SearchWords } from './SearchWords';
import { WareView } from './WareView';

/** What the guide knows about a part, or as much of it as there is. */
export type PartInfo = Pick<GuidePart, 'id' | 'name' | 'other'> &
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

/** What is known about a part, on a card beside the model: first what one looks up, and at the end where to buy it. */
export function PartCard({ part, guide, actions = [], connected = [], onProblem, onClose, over }: PartCardProps) {
  const car = useCar();
  const wares = waresFor(use(loadShop(car)), part);
  const words = wordsFor(use(loadSearchWords(car)), part);
  const { notes } = use(loadMine(car));
  const problems = guide.problemsWith(part);
  const { catalogue = [], manual = [] } = part;
  return (
    <Card label={t('About this part')} onClose={onClose} over={over}>
      <h2>{part.name}</h2>
      {beside(part.other) && <p className="quiet">{beside(part.other)}</p>}
      <Figures key={`${part.group}:${part.node ?? part.id}`} part={part} words={words} />
      {actions.length > 0 && (
        <p className={styles.actions}>
          {actions.map(({ name, run }) => (
            <button key={name} type="button" onClick={run}>
              {name}
            </button>
          ))}
        </p>
      )}
      <Remarks of={[...(notes.parts[part.id] ?? []), ...((words.key && notes.search[words.key]) || [])]} />
      {part.does && <p>{part.does}</p>}
      {part.where && <p>{part.where}</p>}
      {problems.length > 0 && (
        <>
          <h4>{t('What it can cause')}</h4>
          <Rows actions={problems.map((problem) => ({ name: problem.name, run: () => onProblem(problem) }))} />
        </>
      )}
      {catalogue.length + manual.length > 0 && (
        <>
          <h4>{t("In Ford's books")}</h4>
          {catalogue.map(({ page, fig }) => (
            <p key={`${page}/${fig}`}>
              <BookLink book="parts" page={page} figure={fig}>
                {t('Drawing: parts catalogue, page {page}, number {fig}', { page, fig })}
              </BookLink>
            </p>
          ))}
          {manual.map((page) => (
            <p key={page}>
              <BookLink book="workshop" page={page}>
                {t('How to: workshop manual, page {page}', { page })}
              </BookLink>
            </p>
          ))}
        </>
      )}
      {connected.length > 0 && (
        <>
          <h4>{t('Connected with')}</h4>
          <Rows actions={connected} />
        </>
      )}
      <details className={styles.buy}>
        <summary>{t('Buy it')}</summary>
        <SearchWords key={`${part.group}:${part.node ?? part.id}`} entry={words} />
        {wares.length > 0 && (
          <>
            <h4>{t('In the shops')}</h4>
            {wares.map((ware) => (
              <WareView key={ware.url + ware.code} ware={ware} remarks={notes.shop[ware.code]} />
            ))}
          </>
        )}
      </details>
      {part.size && <p className={styles.size}>{part.size}</p>}
    </Card>
  );
}

const SHOWN = 5; // figures at first
const FEW = 2; // lines of an answer that fit on the card
const SIZES = [['inside', t('Inside')], ['outside', t('Outside')], ['length', t('Length')]] as const;

/** The figures that one looks a part up for: Ford's number, sizes, torques and settings. */
function Figures({ part, words: { numbers = [], size } }: { part: PartInfo; words: SearchEntry }) {
  const car = useCar();
  const [all, setAll] = useState(false);
  const answers = answersAbout(use(loadAnswers(car.has.answers)), part);
  const rows: [name: string, value: ReactNode, detail?: ReactNode][] = [
    ...numbers.slice(0, 2).map(({ number }): [string, ReactNode] => [t('Ford number'), <>{number} <CopyButton text={number} className={styles.copy} /></>]),
    ...SIZES.flatMap(([key, name]): [string, ReactNode][] => (size?.[key] ? [[name, inWords(size[key])]] : [])),
    ...answers.map(({ id, name, lines, doubt }): [string, ReactNode, ReactNode] => {
      const all = <Link to={`/${car.id}/data/${id}`}>{doubt ? t('Read this first') : t('More about it')}</Link>;
      if (lines.length > FEW) return [name, <Link key={id} to={`/${car.id}/data/${id}`}>{t('{n} figures', { n: lines.length })}</Link>, null];
      return [name, lines.map((line) => <span key={line.what + line.for}>{line.value}{line.for && <small>{line.for}</small>}</span>), (doubt || lines.some(({ detail }) => detail)) && all];
    }),
    ...(part.values ?? []).map(({ what, value, source }): [string, ReactNode, ReactNode] => [what, value, <Sources key={what} of={[source]} />]),
  ];
  if (!rows.length) return null;
  return (
    <>
      <dl className={styles.figures}>
        {rows.slice(0, all ? undefined : SHOWN).map(([name, value, detail], index) => (
          <div key={index}>
            <dt>{name}</dt>
            <dd>
              <b>{value}</b>
              {detail && <small>{detail}</small>}
            </dd>
          </div>
        ))}
      </dl>
      {!all && rows.length > SHOWN && (
        <button type="button" className={styles.more} onClick={() => setAll(true)}>
          {t('{n} more figures', { n: rows.length - SHOWN })}
        </button>
      )}
    </>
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
