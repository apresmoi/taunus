import { type ReactNode, use, useEffect, useState } from 'react';
import { Navigate, useParams } from 'react-router';
import { useCar } from '../../cars/car';
import { type Alignment, type Change, type Line, loadAlignment, type Reading } from '../../data/alignment';
import { BookLink } from '../../features/books/BookLink';
import { Sources } from '../../features/books/Sources';
import { Picture } from '../../features/photos/Picture';
import { t } from '../../lang';
import { Fold, useFolds } from '../../ui/Fold';
import { Back, SidePanel } from '../../ui/Panel';
import { Row } from '../../ui/Row';
import { Segments } from '../../ui/Segments';
import styles from './Compare.module.css';
import { Dock } from './Dock';
import { useGo, useViewer } from './viewer';

/** How much of what is out of line to show: none of it, as it is, or more to make it visible. */
const AMOUNTS = [
  { value: 0, name: t('As it should be') },
  { value: 1, name: t('As it is') },
  { value: 5, name: '× 5' },
  { value: 10, name: '× 10' },
];
const START = 5;
const VERDICTS = { fine: t('fine'), watch: t('watch it'), 'put right': t('put it right') };

// The groups of the list
const OUT = t('Out of line');
const OTHER = t('Not as Ford fitted it');
const LOOKS_CHANGED = t("Ford's own, though it looks changed");
const FINE = t('In line');
const UNKNOWN = t("The photos can't tell");

/** Lays the car over what Ford built: what is out of line, and what was changed. */
export function Compare() {
  const car = useCar();
  const alignment = use(loadAlignment(car));
  return alignment ? <Comparing alignment={alignment} /> : <Navigate to={`/${car.id}`} replace />;
}

function Comparing({ alignment }: { alignment: Alignment }) {
  const { comparison } = useViewer();
  const go = useGo();
  const params = useParams();
  const folds = useFolds(OUT);
  const [amount, setAmount] = useState(START);
  const { lines, changes, straight, note } = alignment;
  const line = lines.find(({ id }) => id === params.thing);
  const change = changes.find(({ id }) => id === params.thing);
  const reading = straight.find((_, index) => idOf(index) === params.thing);
  const thing = (line || change || reading) && params.thing;
  const [out, other, fine] = [OUT, OTHER, FINE].map(folds.isOpen);

  useEffect(() => comparison!.setAmount(amount), [comparison, amount]);
  useEffect(() => {
    if (line) comparison!.show({ lines: [line], changes: [], readings: [], single: true });
    else if (change) comparison!.show({ lines: [], changes: [change], readings: [], single: true });
    else if (reading) comparison!.show({ lines: [], changes: [], readings: [reading], single: true });
    // What is unfolded in the list is on the car as well.
    else comparison!.show({ lines: out ? lines : [], changes: other ? changes : [], readings: fine ? straight : [], single: false });
  }, [comparison, lines, changes, straight, line, change, reading, out, other, fine]);

  const amounts = <Segments label={t('How much of the difference to show')} className={styles.amounts} options={AMOUNTS} value={amount} onChange={setAmount} />;
  return (
    <>
      <SidePanel label={t("Comparison with Ford's car")} place={thing}>
        {thing && <Back onClick={() => go('compare')}>{t('The whole car')}</Back>}
        {line && (
          <>
            <h2>{line.title}</h2>
            {amounts}
            <Legend />
            {line.readings.map((one) => (
              <ReadingView key={one.what} reading={one} />
            ))}
            <h4>{t('What it means')}</h4>
            <p>{line.means}</p>
            <h4>{t('How to make sure')}</h4>
            <p>{line.check}</p>
          </>
        )}
        {change && <ChangeView change={change} />}
        {reading && (
          <>
            <h2>{FINE}</h2>
            {amounts}
            <Legend />
            <ReadingView reading={reading} />
          </>
        )}
        {!thing && (
          <>
            <h2>{t("Your car over Ford's")}</h2>
            {amounts}
            <Legend />
            <Everything alignment={alignment} folds={folds} onOpen={(id) => go(`compare/${id}`)} />
            <p className={styles.note}>{note}</p>
          </>
        )}
      </SidePanel>
      <Dock />
    </>
  );
}

/** The address of something that is in line, which has no name of its own. */
function idOf(index: number): string {
  return `in-line-${index + 1}`;
}

function Everything({ alignment: { lines, changes, unchanged, straight, gaps }, folds, onOpen }: { alignment: Alignment; folds: ReturnType<typeof useFolds>; onOpen: (id: string) => void }) {
  const groups: [title: string, rows: ReactNode[]][] = [
    [
      OUT,
      lines.map(({ id, title, far, level }: Line) => (
        <Row key={id} onClick={() => onOpen(id)} note={far} urgent={level === 'urgent'}>
          {title}
        </Row>
      )),
    ],
    [
      OTHER,
      changes.map(({ id, name, verdict }: Change) => (
        <Row key={id} onClick={() => onOpen(id)} note={verdict !== 'fine' && VERDICTS[verdict]} urgent={verdict === 'put right'}>
          {name}
        </Row>
      )),
    ],
    [LOOKS_CHANGED, unchanged.map(({ name, why }) => <Remark key={name} about={name} text={why} />)],
    [
      FINE,
      straight.map(({ what, now }, index) => (
        <Row key={what} onClick={() => onOpen(idOf(index))} note={now.split(' ± ')[0]}>
          {what}
        </Row>
      )),
    ],
    [UNKNOWN, gaps.map(({ what, how }) => <Remark key={what} about={what} text={how} />)],
  ];
  return groups
    .filter(([, rows]) => rows.length)
    .map(([title, rows]) => (
      <Fold key={title} title={title} count={rows.length} open={folds.isOpen(title)} onToggle={() => folds.toggle(title)}>
        {rows}
      </Fold>
    ));
}

/** Something to read, with no more to it. */
function Remark({ about, text }: { about: string; text: string }) {
  return (
    <div className={styles.reading}>
      <b>{about}</b>
      <p className="quiet">{text}</p>
    </div>
  );
}

function ReadingView({ reading: { what, now, should, source, measured, known } }: { reading: Reading }) {
  return (
    <div className={styles.reading}>
      <p>{what}</p>
      <p>
        <b>{now}</b>
        <span className="quiet">{should ? t(' · should be {size}', { size: should }) : t(' · Ford gives no figure')}</span>
      </p>
      <details className="quiet">
        <summary>{t('How do we know?')}</summary>
        <p>
          <b>{t('Yours.')} </b>
          {measured}
        </p>
        <p>
          <b>{t("Ford's.")} </b>
          {known} {t('From {sources}.', { sources: <Sources of={source} /> })}
        </p>
      </details>
    </div>
  );
}

/** Something that is not as Ford fitted it. */
function ChangeView({ change }: { change: Change }) {
  const car = useCar();
  const fords = useViewer().comparison!.fordsFor(change);
  return (
    <>
      <h2>{change.name}</h2>
      {change.sure === 'likely' && <p className="quiet">{t('Likely, but the photos alone do not prove it.')}</p>}
      {fords.length > 0 && <Legend />}
      <h4>{t('On your car')}</h4>
      {change.picture && <Picture file={`private/alignment/${change.picture}`} />}
      <p>{change.now}</p>
      <h4>{t('What Ford fitted')}</h4>
      {change.reference && <Picture file={`private/alignment/${change.reference}`} />}
      <p>{change.ford}</p>
      {change.reference && car.has.photos && <p className="quiet">{t('The picture shows an unrestored GT SP of 1983.')}</p>}
      {change.asNew && <p className="quiet">{t('The car is shown here as it left the factory.')}</p>}
      {fords.length > 0 && (
        <details className={styles.sure}>
          <summary>{t('How sure is the blue part?')}</summary>
          {fords.map(({ node, name, exact, source }) => (
            <p key={node}>
              <b>{name}. </b>
              {exact === 'estimated' && t('Partly estimated:')}{' '}
              {source}
            </p>
          ))}
        </details>
      )}
      {change.catalogue.map(({ page, fig }) => (
        <p key={`${page}/${fig}`}>
          <BookLink book="parts" page={page} figure={fig}>
            {t("Ford's parts book, page {page}, number {fig}", { page, fig })}
          </BookLink>
        </p>
      ))}
      <h4>{t('What it means')}</h4>
      <p>{change.effect}</p>
    </>
  );
}

function Legend() {
  return (
    <p className={styles.legend}>
      <span>{t('your car')}</span>
      <span className={styles.should}>{t('as Ford built it')}</span>
      <span className={styles.fine}>{t('in line')}</span>
    </p>
  );
}
