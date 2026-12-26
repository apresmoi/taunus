// The panel that leads through a diagnosis: the list of problems, and one problem with its checks.

import { type ReactNode, useEffect, useEffectEvent, useState } from 'react';
import type { Finding, Guide, GuidePart, Problem } from '../../data/guide';
import { useResults } from '../../data/results';
import { Fold, useFolds } from '../../ui/Fold';
import { Back, SidePanel } from '../../ui/Panel';
import { Row } from '../../ui/Row';
import { SearchField } from '../../ui/SearchField';
import { FindingView } from './FindingView';
import styles from './GuidePanel.module.css';
import { ProblemView } from './ProblemView';

const HEARD = 'Heard in your recordings';
const SEEN = 'Seen in your photos';

export interface GuidePanelProps {
  guide: Guide;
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

export function GuidePanel({ guide, problem, finding, onProblem, onFinding, onList, onPart, onSuspects, extra, background }: GuidePanelProps) {
  const [words, setWords] = useState('');
  const folds = useFolds(guide.findings.some(({ from }) => from === 'recordings') ? HEARD : SEEN);
  const suspectNobody = useEffectEvent(() => onSuspects([], null));
  useEffect(() => {
    if (!problem) suspectNobody();
  }, [problem]);
  return (
    <SidePanel label="Diagnosis" place={problem?.id ?? finding?.id}>
      {problem || finding ? <Back onClick={onList}>All problems</Back> : <SearchField label="Search the problems" placeholder="What do you notice?" value={words} onChange={(event) => setWords(event.target.value)} />}
      {problem && <ProblemView key={problem.id} guide={guide} problem={problem} onPart={onPart} onSuspects={onSuspects} extra={extra} background={background} />}
      {finding && <FindingView finding={finding} />}
      {!problem && !finding && (
        <>
          <Problems guide={guide} words={words} folds={folds} onProblem={onProblem} onFinding={onFinding} />
          <p className={styles.note}>{guide.note}</p>
        </>
      )}
    </SidePanel>
  );
}

function Problems({ guide, words, folds, onProblem, onFinding }: { guide: Guide; words: string; folds: ReturnType<typeof useFolds> } & Pick<GuidePanelProps, 'onProblem' | 'onFinding'>) {
  const results = useResults(({ all }) => all);
  const searching = words.trim() !== '';
  const found = searching ? guide.search(words) : guide.problems;
  if (!found.length) return <p className={styles.nothing}>Nothing with these words. Try fewer, or describe what you hear, smell or feel.</p>;
  const areas = [...new Set(found.map(({ area }) => area))].map((area) => ({ area, problems: found.filter((problem) => problem.area === area) }));
  const noticed = [
    { title: HEARD, findings: guide.findings.filter(({ from }) => from === 'recordings') },
    { title: SEEN, findings: guide.findings.filter(({ from }) => !from) },
  ].filter(({ findings }) => findings.length);
  return (
    <div className={styles.areas}>
      {!searching &&
        noticed.map(({ title, findings }) => (
          <Fold key={title} title={title} count={findings.length} open={folds.isOpen(title)} onToggle={() => folds.toggle(title)}>
            {findings.map((finding) => (
              <Row key={finding.id} onClick={() => onFinding(finding)} note={finding.level !== 'note' && finding.level} urgent={finding.level === 'urgent'}>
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
              <Row key={problem.id} onClick={() => onProblem(problem)} note={done > 0 && `${done} of ${problem.checks.length}`}>
                {problem.name}
              </Row>
            );
          })}
        </Fold>
      ))}
    </div>
  );
}
