import { type ReactNode, useEffect, useEffectEvent, useRef, useState } from 'react';
import type { Check, Guide, GuidePart, Problem } from '../../data/guide';
import { resultOf, useResults, type Verdict } from '../../data/results';
import { beside, t } from '../../lang';
import { classes } from '../../ui/classes';
import { shortDay } from '../../ui/words';
import type { Notes } from '../../data/mine';
import { Sources } from '../books/Sources';
import { Remarks } from '../mine/Remarks';
import styles from './ProblemView.module.css';

interface ProblemViewProps {
  guide: Guide;
  /** Remarks about the owner's own car. */
  notes?: Notes['problems'][string];
  problem: Problem;
  onPart: (part: GuidePart) => void;
  onSuspects: (suspects: GuidePart[], current: GuidePart | null) => void;
  extra?: ReactNode;
  background?: ReactNode;
}

/** One problem, and the checks that find its cause one after the other. */
export function ProblemView({ guide, notes, problem, onPart, onSuspects, extra, background }: ProblemViewProps) {
  const { all, set, clear } = useResults();
  const [current, setCurrent] = useState<Check | null>(null);
  const { checks } = problem;
  const verdicts = checks.map((check) => resultOf(all, problem, check)?.verdict);

  const tell = useEffectEvent(() => {
    const left = checks.filter((_, index) => verdicts[index] !== 'good').map(({ part }) => part);
    onSuspects([...new Set(left)].map((id) => guide.part(id)), current && guide.part(current.part));
  });
  useEffect(() => tell(), [problem, current, all]);

  const judge = (check: Check, verdict: Verdict) => {
    set(problem, check, verdict);
    if (verdict === 'bad') return setCurrent(check);
    const after = checks.slice(checks.indexOf(check) + 1);
    setCurrent(after.find((other) => !resultOf(all, problem, other)) ?? null);
  };

  return (
    <>
      <h2>{problem.name}</h2>
      {beside(problem.other) && <p className="quiet">{beside(problem.other)}</p>}
      {problem.stop && <p className={styles.warning}>{problem.stop}</p>}
      {extra}
      <p>{problem.first}</p>
      <Remarks of={notes?.first} />
      {background}
      <ol className={styles.checks}>
        {checks.map((check, index) => (
          <li key={check.id} className={verdicts[index] && styles[verdicts[index]]}>
            <Title check={check} part={guide.part(check.part)} day={resultOf(all, problem, check)?.on} open={check === current} onToggle={() => setCurrent(check === current ? null : check)} />
            {check === current && <Details check={check} remarks={notes?.checks?.[check.id]} part={guide.part(check.part)} verdict={verdicts[index]} onPart={onPart} onJudge={(verdict) => judge(check, verdict)} />}
          </li>
        ))}
      </ol>
      {verdicts.every((verdict) => verdict === 'good') && <p className="quiet">{t('All of these are fine. Repeat the checks you were least sure of, or pick another problem that fits.')}</p>}
      {verdicts.some(Boolean) && (
        <button
          type="button"
          className={styles.again}
          onClick={() => {
            clear(problem);
            setCurrent(null);
          }}
        >
          {t('Start over')}
        </button>
      )}
    </>
  );
}

function Title({ check, part, day, open, onToggle }: { check: Check; part: GuidePart; day?: string; open: boolean; onToggle: () => void }) {
  const title = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (open) title.current!.parentElement!.scrollIntoView({ block: 'nearest' });
  }, [open]);
  return (
    <button ref={title} type="button" className={styles.title} aria-expanded={open} onClick={onToggle}>
      <span>{check.name}</span>
      <small>
        {part.name}
        {day && ` · ${shortDay(day)}`}
      </small>
    </button>
  );
}

function Details({ check, remarks, part, verdict, onPart, onJudge }: { check: Check; remarks?: string[]; part: GuidePart; verdict?: Verdict; onPart: (part: GuidePart) => void; onJudge: (verdict: Verdict) => void }) {
  const answers: [Verdict, string, string][] = [
    ['good', t('Fine.'), check.good],
    ['bad', t('Not right.'), check.bad],
  ];
  return (
    <div className={styles.details}>
      <button type="button" className={styles.part} onClick={() => onPart(part)}>
        <b>{part.name}</b>
        {beside(part.other) ? ` (${part.other}). ` : '. '}
        {part.where}
      </button>
      <ol className={styles.steps}>
        {check.do.map((step) => (
          <li key={step}>{step}</li>
        ))}
      </ol>
      {check.care && <p className={styles.warning}>{check.care}</p>}
      <Remarks of={remarks} />
      {answers.map(([kind, label, text]) => (
        <button key={kind} type="button" className={classes(styles.answer, styles[kind])} aria-pressed={verdict === kind} onClick={() => onJudge(kind)}>
          <b>{label}</b> {text}
        </button>
      ))}
      {check.fix && verdict === 'bad' && (
        <p>
          <b>{t('What to do.')} </b>
          {check.fix}
        </p>
      )}
      <p className={styles.sources}>
        {t('From {sources}', { sources: <Sources of={check.source} /> })}
      </p>
    </div>
  );
}
