// The panel that leads through a diagnosis: the list of problems, and one problem with its checks.

import { make, makeButton } from './dom';
import { Folds } from './folds';
import type { Check, Finding, Guide, GuidePart, Problem, Results, Verdict } from './guide';
import { sources } from './sources';

const SEEN = 'Seen in your photos';
const DAY = new Intl.DateTimeFormat('en-GB', { day: 'numeric', month: 'short' });

export class GuidePanel {
  /** The parts under suspicion have changed, and the one being checked now. */
  onSuspects: (suspects: GuidePart[], current: GuidePart | null) => void = () => {};
  /** Something from the photos was chosen, or the panel went back to the list. */
  onFinding: (finding: Finding | null) => void = () => {};
  onPart: (part: GuidePart) => void = () => {};
  /** The list of problems is there again. */
  onList: () => void = () => {};
  /** Something of the page's own to show with a problem, such as a recording of it. */
  extraFor: (problem: Problem) => Node | null = () => null;
  /** What explains a problem, to unfold before the checks. */
  backgroundOf: (problem: Problem) => Node[] = () => [];

  private search = '';
  private scrolled = 0;
  /** What onSuspects was last told, for telling it again. */
  private suspected: [GuidePart[], GuidePart | null] = [[], null];
  private readonly folds = new Folds(SEEN);

  constructor(
    private readonly panel: HTMLElement,
    private readonly guide: Guide,
    private readonly results: Results,
  ) {}

  // All problems

  showList() {
    const field = make('input');
    field.type = 'search';
    field.placeholder = 'What do you notice?';
    field.setAttribute('aria-label', 'Search the problems');
    field.value = this.search;
    const list = make('div');
    const fill = () => {
      this.search = field.value;
      list.replaceChildren(...this.groups(field.value.trim()));
    };
    field.addEventListener('input', fill);
    fill();
    this.panel.replaceChildren(field, list, make('p', 'quiet note', this.guide.note));
    this.panel.scrollTop = this.scrolled;
    this.onFinding(null);
    this.suspect([], null);
    this.onList();
  }

  private groups(words: string): Node[] {
    const { problems, findings } = this.guide;
    const found = words ? this.guide.search(words) : problems;
    if (!found.length) return [make('p', 'quiet', 'Nothing with these words. Try fewer, or describe what you hear, smell or feel.')];
    const areas = [...new Set(found.map(({ area }) => area))].map((area) => {
      const rows = found.filter((problem) => problem.area === area).map((problem) => this.problemRow(problem));
      return this.folds.group(area, rows, Boolean(words)); // all that a search has found is unfolded
    });
    if (words || !findings.length) return areas;
    return [this.folds.group(SEEN, findings.map((finding) => this.findingRow(finding))), ...areas];
  }

  private problemRow(problem: Problem): HTMLElement {
    const done = this.results.count(problem);
    const row = makeButton('row', () => this.open(() => this.showProblem(problem)), make('span', '', problem.name));
    if (done) row.append(make('small', '', `${done} of ${problem.checks.length}`));
    return row;
  }

  private findingRow(finding: Finding): HTMLElement {
    const row = makeButton('row', () => this.open(() => this.showFinding(finding)), make('span', '', finding.title));
    if (finding.level !== 'note') row.append(make('small', finding.level, finding.level));
    return row;
  }

  /** Goes from the list to something in it. */
  private open(show: () => void) {
    this.scrolled = this.panel.scrollTop;
    show();
    this.panel.scrollTop = 0;
  }

  private back(): HTMLElement {
    return makeButton('back', () => this.showList(), '‹ All problems');
  }

  // Something seen in the photos

  showFinding(finding: Finding) {
    const picture = make('img');
    picture.src = `${this.guide.folder}findings/${finding.picture}`;
    picture.alt = '';
    const doubt = { certain: '', likely: 'Likely, but the photos alone do not prove it.', unsure: 'Not sure: the photos only hint at it.' };
    this.panel.replaceChildren(
      this.back(),
      make('h2', '', finding.title),
      make('p', 'quiet', doubt[finding.sure]),
      picture,
      make('h4', '', 'What the photos show'),
      make('p', '', finding.seen),
      make('h4', '', 'Why it matters'),
      make('p', '', finding.matters),
      make('h4', '', 'How to check'),
      make('p', '', finding.check),
    );
    this.onFinding(finding);
  }

  // One problem

  showProblem(problem: Problem) {
    const checks = make('ol', 'checks');
    const content: Node[] = [this.back(), make('h2', '', problem.name), make('p', 'quiet', problem.es)];
    if (problem.stop) content.push(make('p', 'stop', problem.stop));
    const extra = this.extraFor(problem);
    if (extra) content.push(extra);
    content.push(make('p', '', problem.first), ...this.backgroundOf(problem), checks);
    this.panel.replaceChildren(...content);
    this.fillChecks(problem, checks, null);
    this.onFinding(null);
    this.tellSuspects(problem, null);
  }

  private fillChecks(problem: Problem, list: HTMLElement, current: Check | null) {
    const { results } = this;
    const turnTo = (check: Check | null) => {
      this.fillChecks(problem, list, check);
      this.tellSuspects(problem, check);
      list.querySelector('[aria-expanded="true"]')?.parentElement!.scrollIntoView({ block: 'nearest' });
    };
    const judge = (check: Check, verdict: Verdict) => {
      results.set(problem, check, verdict);
      const after = problem.checks.slice(problem.checks.indexOf(check) + 1);
      const next = after.find((other) => !results.of(problem, other));
      turnTo(verdict === 'bad' ? check : (next ?? null));
    };

    const rows = problem.checks.map((check) => {
      const result = results.of(problem, check);
      const open = check === current;
      const title = makeButton(
        'check',
        () => turnTo(open ? null : check),
        make('span', '', check.name),
        make('small', '', this.guide.part(check.part).name + (result ? ` · ${inWords(result.on)}` : '')),
      );
      title.setAttribute('aria-expanded', String(open));
      const row = make('li', result?.verdict, title);
      if (open) row.append(this.details(problem, check, (verdict) => judge(check, verdict)));
      return row;
    });
    list.replaceChildren(...rows);

    const verdicts = problem.checks.map((check) => results.of(problem, check)?.verdict);
    if (verdicts.every((verdict) => verdict === 'good')) {
      list.append(make('p', 'quiet', 'All of these are fine. Repeat the checks you were least sure of, or pick another problem that fits.'));
    }
    if (verdicts.some(Boolean)) {
      const again = makeButton('again', () => {
        results.clear(problem);
        turnTo(null);
      }, 'Start over');
      list.append(again);
    }
  }

  private details(problem: Problem, check: Check, judge: (verdict: Verdict) => void): HTMLElement {
    const part = this.guide.part(check.part);
    const verdict = this.results.of(problem, check)?.verdict;
    const answer = (kind: Verdict, label: string, text: string) => {
      const button = makeButton(kind, () => judge(kind), make('b', '', label), ' ', text);
      button.setAttribute('aria-pressed', String(verdict === kind));
      return button;
    };
    const details = make(
      'div',
      'details',
      makeButton('part', () => this.onPart(part), make('b', '', part.name), ` (${part.es}). ${part.where}`),
      make('ol', 'steps', ...check.do.map((step) => make('li', '', step))),
    );
    if (check.care) details.append(make('p', 'care', check.care));
    details.append(answer('good', 'Fine.', check.good), answer('bad', 'Not right.', check.bad));
    if (check.fix && verdict === 'bad') details.append(make('p', 'fix', make('b', '', 'What to do. '), check.fix));
    details.append(make('p', 'sources', 'From ', ...sources(check.source)));
    return details;
  }

  private tellSuspects(problem: Problem, current: Check | null) {
    const left = problem.checks.filter((check) => this.results.of(problem, check)?.verdict !== 'good');
    const suspects = [...new Set(left.map((check) => this.guide.part(check.part)))];
    this.suspect(suspects, current && this.guide.part(current.part));
  }

  private suspect(...suspected: [GuidePart[], GuidePart | null]) {
    this.suspected = suspected;
    this.onSuspects(...suspected);
  }

  /** Says again what is under suspicion, after the page has shown something else. */
  repeat() {
    this.onSuspects(...this.suspected);
  }
}

/** A day like 2026-12-24 as 24 Dec. */
function inWords(day: string): string {
  return DAY.format(new Date(`${day}T12:00`));
}
