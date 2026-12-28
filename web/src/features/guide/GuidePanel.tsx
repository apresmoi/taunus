// The panel that leads through a diagnosis: the list of problems, and one problem with its checks.

import { type ReactNode, useEffect, useEffectEvent, useState } from 'react';
import type { Guide, GuidePart, Problem } from '../../data/guide';
import type { Finding, Mine } from '../../data/mine';
import { useResults } from '../../data/results';
import { t } from '../../lang';
import { Fold, useFolds } from '../../ui/Fold';
import { Back, SidePanel } from '../../ui/Panel';
import { Row } from '../../ui/Row';
import { SearchField } from '../../ui/SearchField';
import { FindingView } from './FindingView';
import styles from './GuidePanel.module.css';
import { ProblemView } from './ProblemView';

const HEARD = t('Heard in your recordings');
const SEEN = t('Seen in your photos');
const OFTEN = t('Often asked');
/** What people come with most, by the ids of the problems. */
const FREQUENT = ['cranks-no-start', 'starter-dead', 'hard-start-hot', 'rough-idle', 'no-power', 'runs-hot', 'leaks-oil', 'battery-flat', 'pedal-sinks'];
const LEVELS: Record<Finding['level'], string> = { urgent: t('urgent'), soon: t('check soon'), note: '' };

export interface GuidePanelProps {
  guide: Guide;
  /** What is known about the owner's own car. */
  mine: Mine;
  /** What is open out of the list, if anything: a problem, or something that the photos or recordings show. */
  problem?: Problem;
  finding?: Finding;
  onProblem: (problem: Problem) => void;
  onFinding: (finding: Finding) => void;
  /** Back to the list. */
  onList: () => void;
  onPart: (part: GuidePart) => void;
  /** The parts under suspicion have changed, and the one that is being checked now. */
  onSuspects: (suspects: GuidePart[], current: GuidePart | null) => void;
  /** Something of the page's own to show with a problem, such as a recording of it. */
  extra?: ReactNode;
  /** What explains the problem, to unfold before the checks. */
  background?: ReactNode;
}

export function GuidePanel({ guide, mine, problem, finding, onProblem, onFinding, onList, onPart, onSuspects, extra, background }: GuidePanelProps) {
  const [words, setWords] = useState('');
  const folds = useFolds(mine.findings.some(({ from }) => from === 'recordings') ? HEARD : mine.findings.length ? SEEN : OFTEN);
  const suspectNobody = useEffectEvent(() => onSuspects([], null));
  useEffect(() => {
    if (!problem) suspectNobody();
  }, [problem]);
  return (
    <SidePanel label={t('Diagnosis')} place={problem?.id ?? finding?.id}>
      {problem || finding ? <Back onClick={onList}>{t('All problems')}</Back> : <SearchField label={t('Search the problems')} placeholder={t('What do you notice?')} value={words} onChange={(event) => setWords(event.target.value)} />}
      {problem && <ProblemView key={problem.id} guide={guide} notes={mine.notes.problems[problem.id]} problem={problem} onPart={onPart} onSuspects={onSuspects} extra={extra} background={background} />}
      {finding && <FindingView finding={finding} />}
      {!problem && !finding && (
        <>
          <Problems guide={guide} findings={mine.findings} words={words} folds={folds} onProblem={onProblem} onFinding={onFinding} />
          <p className={styles.note}>{guide.note}</p>
        </>
      )}
    </SidePanel>
  );
}

function Problems({ guide, findings: all, words, folds, onProblem, onFinding }: { guide: Guide; findings: Finding[]; words: string; folds: ReturnType<typeof useFolds> } & Pick<GuidePanelProps, 'onProblem' | 'onFinding'>) {
  const results = useResults(({ all }) => all);
  const searching = words.trim() !== '';
  const found = searching ? guide.search(words) : guide.problems;
  if (!found.length) return <p className={styles.nothing}>{t('Nothing with these words. Try fewer, or describe what you hear, smell or feel.')}</p>;
  const often = FREQUENT.flatMap((id) => found.find((problem) => problem.id === id) ?? []);
  const areas = [
    ...(searching ? [] : [{ area: OFTEN, problems: often }]),
    ...[...new Set(found.map(({ area }) => area))].map((area) => ({ area, problems: found.filter((problem) => problem.area === area) })),
  ];
  const noticed = [
    { title: HEARD, findings: all.filter(({ from }) => from === 'recordings') },
    { title: SEEN, findings: all.filter(({ from }) => !from) },
  ].filter(({ findings }) => findings.length);
  return (
    <div className={styles.areas}>
      {!searching &&
        noticed.map(({ title, findings }) => (
          <Fold key={title} title={title} count={findings.length} open={folds.isOpen(title)} onToggle={() => folds.toggle(title)}>
            {findings.map((finding) => (
              <Row key={finding.id} onClick={() => onFinding(finding)} note={LEVELS[finding.level]} urgent={finding.level === 'urgent'}>
                {finding.title}
              </Row>
            ))}
          </Fold>
        ))}
      {areas.map(({ area, problems }) => (
        // All that a search has found is unfolded.
        <Fold key={area} title={area} count={problems.length} open={searching || folds.isOpen(area)} onToggle={() => folds.toggle(area)}>
          {problems.map((problem) => {
            const done = problem.checks.filter(({ id }) => results[problem.id]?.[id]).length;
            return (
              <Row key={problem.id} onClick={() => onProblem(problem)} note={done > 0 && t('{done} of {all}', { done, all: problem.checks.length })}>
                {problem.name}
              </Row>
            );
          })}
        </Fold>
      ))}
    </div>
  );
}
