import { use, useEffect, useRef } from 'react';
import { Link, useParams } from 'react-router';
import { Lost } from '../../app/Lost';
import { useTitle } from '../../app/title';
import { TopBar } from '../../app/TopBar';
import { useCar } from '../../cars/car';
import { type Answer, type AnswerLine, type Answers, loadAnswers } from '../../data/answers';
import { Sources } from '../../features/books/Sources';
import { beside, localised, t } from '../../lang';
import { classes } from '../../ui/classes';
import styles from './DataPage.module.css';

const [OFTEN] = localised<Answers['groups'][number]>([{ id: 'often', name: 'Needed most', es: 'lo más buscado' }]);

/** The figures from Ford's books, without having to open them. The address can name one of them. */
export function DataPage() {
  const car = useCar();
  return car.has.answers ? <Quick /> : <Lost />;
}

function Quick() {
  const { about, groups, specs } = use(loadAnswers(true));
  const { answer } = useParams();
  const list = useRef<HTMLElement>(null);
  useTitle(t('Data'));
  const parts = [OFTEN, ...groups].map((group) => ({ ...group, answers: specs.filter(({ often, group: id }) => (group === OFTEN ? often : id === group.id)) }));
  // One that is asked for is shown in its own group, among its neighbours.
  useEffect(() => {
    if (answer) list.current!.querySelector(`[id="${CSS.escape(answer)}"]`)?.scrollIntoView({ block: 'center' });
  }, [answer]);
  return (
    <>
      <TopBar />
      <main className={styles.page}>
        <nav className={styles.groups} aria-label={t('Groups')}>
          {parts.map(({ id, name }) => (
            <button key={id} type="button" onClick={() => document.getElementById(`group-${id}`)!.scrollIntoView({ behavior: 'smooth' })}>
              {name}
            </button>
          ))}
        </nav>
        <section ref={list} className={styles.list}>
          <header>
            <h1>{t('Quick answers')}</h1>
          </header>
          {parts.map(({ id, name, other, answers }) => (
            <section key={id} id={`group-${id}`} aria-label={name}>
              <h2>
                {name} <small>{beside(other)}</small>
              </h2>
              <div className={styles.cards}>
                {answers.map((one) => (
                  <Card key={one.id} answer={one} chosen={one.id === answer && id !== OFTEN.id} anchor={id !== OFTEN.id} />
                ))}
              </div>
            </section>
          ))}
          <p className={styles.about}>{about}</p>
        </section>
      </main>
    </>
  );
}

function Card({ answer: { id, name, other, lines, say, doubt, part, order }, chosen, anchor }: { answer: Answer; chosen: boolean; anchor: boolean }) {
  const car = useCar();
  return (
    <article id={anchor ? id : undefined} className={classes(styles.card, chosen && styles.chosen)}>
      <h3>{name}</h3>
      {beside(other) && <p className="quiet">{beside(other)}</p>}
      {say && <p>{say}</p>}
      <dl>
        {inBlocks(lines).map(({ what, lines: these }) => (
          <div key={what}>
            <dt>{what}</dt>
            <dd>
              {these.map((line, index) => (
                <p key={index}>
                  <b>{line.value}</b>
                  {line.for && <span>{line.for}</span>}
                  {line.detail && <small>{line.detail}</small>}
                </p>
              ))}
            </dd>
          </div>
        ))}
      </dl>
      {order && <Order {...order} />}
      {doubt && (
        <p className={styles.doubt}>
          <b>{t('Careful.')} </b>
          {doubt}
        </p>
      )}
      <footer>
        <span>
          <Sources of={[...new Set(lines.map(({ source }) => source))]} />
        </span>
        {part && <Link to={`/${car.id}?part=${part}`}>{t('Show in 3D')}</Link>}
      </footer>
    </article>
  );
}

/** Lines about the same thing, such as one torque for three engines, stand under one name. */
function inBlocks(lines: AnswerLine[]): { what: string; lines: AnswerLine[] }[] {
  return [...new Set(lines.map(({ what }) => what))].map((what) => ({ what, lines: lines.filter((line) => line.what === what) }));
}

const [APART, EDGE] = [44, 26]; // between two bolts, and around them all

/** The bolts as they lie, seen from above, with the number of their turn. */
function Order({ rows, front, caption }: NonNullable<Answer['order']>) {
  const longest = Math.max(...rows.map(({ length }) => length));
  const [width, height] = [(longest - 1) * APART + 2 * EDGE, (rows.length - 1) * APART + 2 * EDGE];
  return (
    <figure className={styles.order}>
      <svg viewBox={`0 0 ${width} ${height}`} role="img" aria-label={`${caption}: ${rows.map((row) => row.join(', ')).join('; ')}`}>
        <rect x="4" y="4" width={width - 8} height={height - 8} rx="10" />
        {rows.map((row, y) =>
          row.map((number, x) => (
            <g key={number} transform={`translate(${EDGE + x * APART + ((longest - row.length) * APART) / 2} ${EDGE + y * APART})`}>
              <circle r="13" />
              <text textAnchor="middle" dominantBaseline="central">
                {number}
              </text>
            </g>
          )),
        )}
      </svg>
      <figcaption>
        {front === 'left' ? t('← front of the car.') : t('Front of the car →.')}{' '}
        {caption}
      </figcaption>
    </figure>
  );
}
