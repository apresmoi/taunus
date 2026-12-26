import { make, makeButton } from '../dom';
import { Guide } from '../guide';
import { sources } from '../sources';
import { entry, Log } from './log';
import { mixture } from './mixture';
import { engine, link, slots, type Catalogue, type Program, type Step } from './program';
import { readings } from './readings';
import { count, inventory } from './tools';

const files = import.meta.env.BASE_URL;
const main = document.querySelector('main')!;
const side = document.querySelector('aside')!;
const paper = document.querySelector('#paper')!;
const narrow = matchMedia('(max-width: 850px)');

async function load(name: string) {
  const response = await fetch(files + 'tuning/' + name + '.json');
  if (!response.ok) throw new Error(response.statusText);
  return response.json();
}

function start(program: Program, catalogue: Catalogue, guide: Guide) {
  const steps = program.stages.flatMap(stage => stage.steps);
  const log = new Log(steps, catalogue.tools);
  const tool = (id: string) => catalogue.tools.find(t => t.id === id)!;
  const number = (s: Step) => String(steps.indexOf(s) + 1).padStart(2, '0');
  let current: Step | undefined;

  function index() {
    const next = log.next();
    const done = steps.filter(s => log.state(s) === 'Good').length;
    const progress = make('progress');
    progress.max = steps.length;
    progress.value = done;
    progress.setAttribute('aria-label', 'Steps marked good');
    const header = make('header', '', make('h2', '', 'Engine tune', make('small', '', done + ' / ' + steps.length + ' good')),
      progress, link('tools-owned', count(log) + ' ›'));
    if (next && next !== current) header.append(link(next.id, 'Next · ' + next.title + ' ›'));
    const menu = make('div', 'stages');
    for (const stage of program.stages) {
      menu.append(make('h3', '', stage.title));
      for (const s of stage.steps) {
        const state = log.state(s);
        const item = link(s.id, '');
        item.className = 'step';
        item.dataset.state = state;
        if (s === current) item.setAttribute('aria-current', 'step');
        const label = s === next ? 'Next · ' + state : state;
        item.append(make('span', 'index', number(s)), make('span', '', s.title,
          make('small', '', label + (s.optional ? ' · Optional' : '') + (log.data.drafts[s.id] ? ' · Draft' : ''))));
        menu.append(item);
      }
    }
    const top = side.querySelector('.stages')?.scrollTop ?? 0;
    side.replaceChildren(header, menu);
    menu.scrollTop = top;
  }

  function safety(s: Step) {
    const warnings = make('div', 'warnings');
    for (const other of steps) {
      const stop = log.stopped(other);
      if (stop) warnings.append(make('p', 'caution', 'Stop · ', link(other.id, other.title), '. ', stop.next));
    }
    const pending = log.pending(s);
    if (pending.length) warnings.append(make('div', 'before', 'Check first',
      ...pending.map(other => link(other.id, other.title + ' ›'))));
    return warnings;
  }

  function showStep(s: Step, justSaved = false) {
    const stage = program.stages.find(group => group.steps.includes(s))!;
    const missing = log.missing(s);
    const instructions = make('section', 'procedure');
    const warnings = safety(s);
    const gear = make('div', 'gear', make('strong', '', 'Engine ' + engine(s)), link('tools-owned', s.tools.map(id => tool(id).es).join(' · ') + ' ›'));
    if (missing.length) gear.append(make('p', 'missing', 'Missing · ' + missing.map(id => tool(id).es).join(', ')));
    instructions.append(gear, warnings);
    if (s.care) instructions.append(make('p', 'caution', s.care));
    const photo = { 'fuel-safety': 'fuel-hose-cracked', preflight: 'oil-cap-breather-missing',
      'oil-pressure': 'oil-gauge-unwired', 'battery-voltage': 'battery-plus-bare', 'voltage-drop': 'battery-minus-strands' }[s.id];
    const finding = photo && guide.findings.find(f => f.id === photo);
    if (finding) {
      const img = make('img');
      img.alt = finding.title;
      img.src = guide.folder + 'findings/' + finding.picture;
      instructions.append(make('figure', '', img, make('figcaption', '', finding.title)));
    }
    instructions.append(make('ol', '', ...s.instructions.map(t => make('li', '', t))),
      make('p', 'reference', ...sources(s.sources)));
    if (['road-test', 'jets-and-power', 'wideband-install', 'vacuum-idle'].includes(s.id)) {
      instructions.append(link('mixture', 'Mixture table and jet calculator ›'));
    }
    instructions.append(make('details', '', make('summary', '', 'About this tune'),
      ...program.intro.map(text => make('p', '', text))));
    const next = log.next();
    if (justSaved || log.data.history.some(a => a.step === s.id)) {
      const banner = make('div', 'saved', (justSaved ? 'Saved · ' : '') + log.state(s));
      if (next && next !== s) banner.append(link(next.id, 'Next · ' + next.title + ' ›'));
      else banner.append(link('log', 'View readings ›'));
      main.append(banner);
    }
    const form = readings(s, guide, program.mixture, log, () => {
      index();
      warnings.replaceChildren(...safety(s).childNodes);
    }, () => {
      // Keep the completed check in view even if we arrived via the default "next" step.
      history.replaceState(null, '', '#' + s.id);
      show(true);
    });
    const jump = makeButton('jump', () => {
      form.focus({ preventScroll: true });
      form.scrollIntoView({ block: 'start' });
    }, 'Enter readings ↓');
    form.tabIndex = -1;
    gear.append(jump);
    main.append(make('div', 'eyebrow', 'Step ' + number(s) + ' / ' + steps.length + ' · ' + stage.title + (s.optional ? ' · Optional' : '')),
      make('h1', '', s.title), make('p', 'why', s.why), make('div', 'columns', instructions, form));
  }

  function logbook() {
    const file = make('input');
    file.type = 'file';
    file.accept = 'application/json,.json';
    file.hidden = true;
    const message = make('p');
    message.setAttribute('role', 'status');
    file.onchange = async () => {
      const selected = file.files?.[0];
      if (!selected) return;
      try {
        log.restore(await selected.text());
        show();
        main.querySelector('[role="status"]')!.textContent = 'File loaded.';
      } catch {
        message.textContent = 'Could not load this file. Choose a Taunus readings file.';
      }
      file.value = '';
    };
    const page = make('section', 'narrow', make('h1', '', 'Readings'),
      make('p', '', 'Saved in this browser. Loading a file adds readings and uses its tool list.'),
      make('div', 'actions', makeButton('', () => log.download(), 'Save file'), makeButton('', () => file.click(), 'Load file'),
        makeButton('', () => window.print(), 'Print steps')), message, file);
    const drafts = Object.values(log.data.drafts);
    const all = [...drafts, ...log.data.history].sort((a, b) => Date.parse(b.date) - Date.parse(a.date));
    if (!all.length) page.append(make('p', 'quiet', 'No checks recorded yet.'));
    for (const a of all) {
      const s = steps.find(s => s.id === a.step)!;
      page.append(make('h3', '', link(s.id, s.title + ' ›')), entry(s, a, drafts.includes(a)));
    }
    return page;
  }

  function show(justSaved = false) {
    const id = location.hash.slice(1);
    // The calculator is an anchor on the mixture page. Keep any numbers already entered.
    if (id === 'calculator' && main.querySelector('#calculator')) {
      main.querySelector('#calculator')!.scrollIntoView();
      return;
    }
    const list = id === 'steps' && narrow.matches;
    const section = ['tools-owned', 'mixture', 'log'].includes(id) ? id : id === 'calculator' ? 'mixture' : 'steps';
    current = section === 'steps' && !list ? steps.find(s => s.id === id) ?? log.next() ?? steps[0] : undefined;
    document.body.classList.toggle('show-list', list);
    for (const a of document.querySelectorAll<HTMLAnchorElement>('#sections a')) {
      if (a.hash === '#' + section) a.setAttribute('aria-current', 'page');
      else a.removeAttribute('aria-current');
    }
    main.replaceChildren();
    index();
    if (current) showStep(current, justSaved);
    if (section === 'tools-owned') main.append(inventory(catalogue, log, index));
    if (section === 'mixture') main.append(mixture(program.mixture));
    if (section === 'log') main.append(logbook());
    if (list) side.querySelector('a')?.focus({ preventScroll: true });
    else if (location.hash) main.focus({ preventScroll: true });
    main.scrollTop = 0;
    side.querySelector('[aria-current]')?.scrollIntoView({ block: 'nearest' });
    if (id === 'calculator') document.querySelector('#calculator')?.scrollIntoView();
  }

  function worksheet() {
    paper.replaceChildren(make('h1', '', 'Taunus 2.3 SP · Date ______________'), make('p', '', program.intro[1]));
    for (const s of steps) {
      if (log.missing(s).length || ['Good', 'Skipped'].includes(log.state(s))) continue;
      const block = make('section', '', make('h2', '', number(s) + ' · ' + s.title),
        make('p', '', 'Engine ' + engine(s) + ' · ' + s.tools.map(id => tool(id).es).join(', ')), safety(s));
      if (s.care) block.append(make('strong', '', s.care));
      block.append(make('ol', '', ...s.instructions.map(t => make('li', '', t))));
      for (const r of s.readings) block.append(make('p', 'writing', r.name + '  ' + ' __________ '.repeat(slots(r)) + r.unit));
      block.append(make('p', 'writing', 'Notes ___________________________________________________________________'));
      paper.append(block);
    }
    if (!paper.querySelector('section')) paper.append(make('p', '', 'No pending checks with these tools.'));
  }

  document.querySelector<HTMLButtonElement>('#print')!.onclick = () => window.print();
  window.addEventListener('beforeprint', worksheet);
  window.addEventListener('hashchange', () => show());
  narrow.addEventListener('change', () => show());
  document.body.dataset.state = 'ready';
  show();
}

document.querySelector<HTMLButtonElement>('#retry')!.onclick = () => location.reload();
Promise.all([load('program'), load('tools'), Guide.load(files + 'guide/')])
  .then(([program, tools, guide]) => start(program, tools, guide))
  .catch(error => {
    console.error(error);
    document.body.dataset.state = 'failed';
    document.querySelector('#status p')!.textContent = 'Could not open the tuning guide.';
  });
