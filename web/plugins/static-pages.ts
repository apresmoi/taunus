// GitHub Pages only hands out files. So every address of the website gets one, in each language: the app's own
// index.html, with what a search engine and those without scripts want to know about that address, and with all that the
// page is going to need, so that a browser fetches it at once and not one after the other. The few addresses that are not
// known here get 404.html, of which GitHub Pages wants a single one for the whole website.

import { existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import type { Plugin } from 'vite';
import { isInStudio, MOVED, pagesOf, wordsOutside } from '../src/app/pages.ts';
import { type Car, CONTENTS } from '../src/cars/types.ts';
import type { Family } from '../src/data/family.ts';
import { listCars } from './cars.ts';
import { marksOf } from './marks.ts';
import { type Lang, readWords } from './words.ts';

interface Page {
  /** After the website's own address, without a stroke at either end. */
  path: string;
  title: string;
  about?: string;
  /** More to read, for those without scripts. */
  text?: string[];
  /** Where the same is said, if that is the address to remember. */
  same?: string;
  /** The car that it shows in 3D, if it does. */
  shows?: Car;
}

const LONGEST = 300; // letters of a description
/** It is no page itself, but goes on with the app in the language of the address. */
const onward = (root: string, says: string[]) => `<!doctype html>
<html>
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
    <title>Ford Taunus</title>
    <link rel="icon" href="${root}icon.svg" />
    <script>
      fetch(location.pathname.startsWith('${root}en/') ? '${root}en/' : '${root}').then((page) => page.text()).then((page) => {
        document.open();
        document.write(page);
        document.close();
      });
    </script>
  </head>
  <body>
    <noscript>${says.map((one) => `<p>${plain(one)}</p>`).join('')}</noscript>
  </body>
</html>
`;

/** The address of the website with its languages needs `SITE`, such as https://apresmoi.github.io, to be complete. */
export function staticPages(lang: Lang): Plugin {
  let [web, base] = ['', '/'];
  return {
    name: 'taunus:static-pages',
    apply: 'build',
    enforce: 'post',
    configResolved(config) {
      [web, base] = [config.root, config.base];
    },
    generateBundle(_, bundle) {
      const app = bundle['index.html'];
      if (app?.type !== 'asset') throw new Error('The build has no index.html');
      const shell = String(app.source);
      const say = sayIn(web, lang);
      const { about: general, needsScripts } = wordsOutside(say);
      const root = lang === 'es' ? base : base.replace(/en\/$/, '');
      const addressOf = (path: string, one: Lang) => `${process.env.SITE ?? ''}${root}${one === 'en' ? 'en/' : ''}${path && `${path}/`}`;
      const marks = marksOf(join(web, 'public'));
      const needs = (page: Page) => [...codeFor(page, bundle).map((file) => `<link rel="modulepreload" crossorigin href="${base}${file}">`), ...filesFor(page, web, lang).map((file) => `<link rel="preload" as="fetch" crossorigin href="${root}${file}${marks[file] ? `?${marks[file]}` : ''}">`)];
      const draw = (page: Page) => {
        const { path, title, about = '', text = [], same = path } = page;
        return shell
          .replace(`${base}icon.svg`, `${root}icon.svg`)
          .replace(/<html[^>]*>/, `<html lang="${lang === 'es' ? 'es-AR' : 'en'}"${page.shows ? ' data-studio' : ''}>`)
          .replace(/<title>.*?<\/title>/, () =>
            [
              `<title>${plain(title)}</title>`,
              about && `<meta name="description" content="${plain(shortened(about))}" />`,
              process.env.SITE && `<link rel="canonical" href="${addressOf(same, lang)}" />`,
              process.env.SITE && `<link rel="alternate" hreflang="es-AR" href="${addressOf(same, 'es')}" />`,
              process.env.SITE && `<link rel="alternate" hreflang="en" href="${addressOf(same, 'en')}" />`,
            ].filter(Boolean).join('\n    '))
          .replace('<div id="app"></div>', () => {
            const read = [`<h1>${plain(title)}</h1>`, ...[about, ...text].filter(Boolean).map((one) => `<p>${plain(one)}</p>`)].join('');
            return `<div id="app"></div>\n    <noscript>${read}<p>${plain(needsScripts)}</p></noscript>`;
          })
          .replace(/\n\s*<\/head>/, (end) => needs(page).map((one) => `\n    ${one}`).join('') + end);
      };
      const cars = listCars(web, lang);
      const family: Family = JSON.parse(readFileSync(join(web, 'public/family.json'), 'utf8'));
      const names = family.lines.map((line) => line.name).join(', ');
      const pages = cars.flatMap((car) => pagesAbout(web, car, lang, say, family));
      const home: Page = { path: '', title: `Ford ${names} · ${say('3D car')}`, about: general, shows: cars.length === 1 || cars[0].first ? cars[0] : undefined };
      app.source = draw(home);
      for (const page of new Map(pages.map((one) => [one.path, one])).values()) {
        this.emitFile({ type: 'asset', fileName: `${page.path}/index.html`, source: draw(page) });
      }
      if (lang !== 'es') return;
      for (const fileName of Object.keys(MOVED)) this.emitFile({ type: 'asset', fileName, source: draw(home) });
      this.emitFile({ type: 'asset', fileName: '404.html', source: onward(root, [say, sayIn(web, 'en')].map((words) => wordsOutside(words).needsScripts)) });
    },
  };
}

/** The code of a page, beside what every page has. */
function codeFor({ path, shows }: Page, bundle: Record<string, { type: string }>): string[] {
  const chunks = Object.values(bundle).filter(({ type }) => type === 'chunk') as unknown as { fileName: string; facadeModuleId: string | null; imports: string[]; isEntry: boolean }[];
  const [, about = ''] = path.split('/');
  const own = shows ? ['src/pages/car/index.ts', ...(about === 'models' ? ['src/pages/car/showroom/Showroom.tsx'] : []), ...(about === 'versus' ? ['src/pages/car/versus/Versus.tsx'] : [])] : [`src/pages/${about}/index.ts`];
  const known = new Set<string>(chunks.filter(({ isEntry }) => isEntry).flatMap(({ fileName, imports }) => [fileName, ...imports]));
  const wanted: string[] = [];
  const take = (name: string) => {
    if (known.has(name)) return;
    known.add(name);
    wanted.push(name);
    chunks.find(({ fileName }) => fileName === name)?.imports.forEach(take);
  };
  chunks.filter(({ facadeModuleId }) => own.some((file) => facadeModuleId?.endsWith(file))).forEach(({ fileName }) => take(fileName));
  return wanted;
}

/** The files without which one can't see the page, or the car in it. */
function filesFor({ path, shows: car }: Page, web: string, lang: Lang): string[] {
  const family = lang === 'es' ? 'family.es.json' : 'family.json';
  if (!car) return [family];
  const folder = `cars/${car.id}/${car.has.ownModels ? 'private/models' : 'models'}`;
  const isShowroom = path.split('/')[1] === 'models';
  const folders = [folder, ...(car.base ? [`cars/${car.base}/models`] : []), ...(isShowroom && car.first ? [`cars/${car.id}/models/sold`] : [])];
  return [
    family,
    ...folders.flatMap((one) => ['models.json', 'shapes.json', 'far-first.mesh'].map((file) => `${one}/${file}`)),
    `${folder}/sight.json`,
    ...(car.has.plans ? [`${folder}/apart.json`] : []),
  ].filter((file) => existsSync(join(web, 'public', file)));
}

function sayIn(web: string, lang: Lang): (text: string) => string {
  const words = lang === 'es' ? readWords(web) : {};
  return (text) => words[text] ?? text.split('|')[0];
}

/** Every address about a car: its pages, and what has an address of its own within them, such as a plan, a problem or a figure. */
function pagesAbout(web: string, car: Car, lang: Lang, say: (text: string) => string, family: Family): Page[] {
  const { id, base, has } = car;
  const spanish = lang === 'es';
  const read = (file: string, of = id) => {
    const place = join(web, 'public/cars', of, file);
    const translated = place.replace(/\.json$/, '.es.json');
    return JSON.parse(readFileSync(spanish && existsSync(translated) ? translated : place, 'utf8'));
  };
  const named = ({ name, es }: { name: string; es?: string }) => (spanish && es ? es : name);
  const group = family.versions.find((one) => one.car === id)?.group;
  const line = family.lines.find((one) => one.id === family.groups.find((entry) => entry.id === group)?.line);
  const aboutCar = line ? (spanish ? line.text_es : line.text) : wordsOutside(say).about;
  const whose = `${car.name}, ${car.year}`;
  const range = family.lines.map((one) => `${one.name} ${one.years}. ${spanish ? one.text_es : one.text}`).join(' ');
  const pages: Page[] = pagesOf(car, say)
    .filter(({ at }) => !at)
    .flatMap(({ path, name, parts = [] }) => [{ path, name }, ...parts])
    .map(({ path, name }) => ({
      path,
      title: path === 'models' ? `${say('Models')} · Ford ${family.lines.map((one) => one.name).join(', ')}` : path ? `${name} · ${whose}` : `${whose} · ${name}`,
      about: path === 'models' ? range : aboutCar,
      same: base && [base, path].filter(Boolean).join('/'),
    }));
  const add = (path: string, title: string, about?: string, text?: string[]) => pages.push({ path, title: `${title} · Ford ${line?.name ?? car.name}`, about, text, same: base && `${base}/${path}` });

  if (has.tuning) {
    const program = read(CONTENTS.tuning, base);
    add('tune', `${say('Tune-up')} · ${say('2.3 SP · Two-barrel Solex')}`, program.intro[0], program.stages.map((stage: { title: string }) => stage.title));
    for (const { steps } of program.stages) for (const { id: step, title, why, instructions, care } of steps) add(`tune/${step}`, title, why, [...instructions, care].filter(Boolean));
  }
  if (has.plans) {
    const { plans, units, parts } = read(has.ownModels ? 'private/models/apart.json' : CONTENTS.plans);
    const names = new Map<string, string>(read(has.ownModels ? CONTENTS.ownModels : CONTENTS.models).parts.map((part: { group: string; node: string; name: string }) => [`${part.group}:${part.node}`, named(part)]));
    for (const plan of plans) add(`plans/${plan.id}`, named(plan), units.filter((unit: { plan: string }) => unit.plan === plan.id).map(named).join(', '));
    for (const unit of units) {
      const own = Object.keys(parts).filter((key) => parts[key].unit === unit.id);
      add(`plans/${unit.plan}/${unit.id}`, named(unit), [...new Set(own.map((key) => names.get(key)).filter(Boolean))].join(', '));
    }
  }
  if (has.guide) {
    for (const problem of read(CONTENTS.guide, base).problems) {
      const { stop, first, checks } = problem;
      const text = checks.flatMap((check: Record<string, string> & { do: string[] }) => [check.name, check.do.join(' '), check.good, check.bad, check.fix, check.care]);
      add(`diagnose/${problem.id}`, named(problem), first, [stop, ...text].filter(Boolean));
    }
  }
  if (has.answers) {
    for (const answer of read(CONTENTS.answers).specs) {
      add(`data/${answer.id}`, named(answer), answer.lines.map((line: Record<string, string>) => `${line.what}: ${[line.value, line.for].filter(Boolean).join(', ')}`).join('. '), [answer.say, answer.doubt].filter(Boolean));
    }
  }
  if (has.mine) for (const { id: finding, title } of read(CONTENTS.mine).findings) add(`diagnose/seen/${finding}`, title);
  if (has.alignment) {
    const { lines, changes } = read(CONTENTS.alignment);
    for (const thing of [...lines, ...changes]) add(`compare/${thing.id}`, thing.title ?? thing.name);
  }
  return pages.map((page) => ({ ...page, path: [id, page.path].filter(Boolean).join('/'), ...(isInStudio(page.path) && { shows: car }) }));
}

function shortened(text: string): string {
  return text.length > LONGEST ? `${text.slice(0, text.lastIndexOf(' ', LONGEST))}…` : text;
}

function plain(text: string): string {
  return text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;');
}
