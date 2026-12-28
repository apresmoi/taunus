// GitHub Pages only hands out files. So every address of the website gets one, in each language: the app's own
// index.html, with what a search engine and those without scripts want to know about that address. 404.html is the same
// again, for the few addresses that are not known here.

import { existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import type { Plugin } from 'vite';
import { MOVED, pagesOf, wordsOutside } from '../src/app/pages.ts';
import { type Car, CONTENTS } from '../src/cars/types.ts';
import { listCars } from './cars.ts';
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
}

const LONGEST = 300; // letters of a description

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
      const draw = ({ path, title, about = '', text = [], same = path }: Page) =>
        shell
          .replace(`${base}icon.svg`, `${root}icon.svg`)
          .replace(/<html[^>]*>/, `<html lang="${lang === 'es' ? 'es-AR' : 'en'}">`)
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
          });
      const cars = listCars(web, lang);
      const pages = cars.flatMap((car) => pagesAbout(web, car, lang, say));
      const home: Page = { path: '', title: `Ford Taunus · ${say('3D car')}`, about: general };
      app.source = draw(home);
      for (const page of new Map(pages.map((one) => [one.path, one])).values()) {
        this.emitFile({ type: 'asset', fileName: `${page.path}/index.html`, source: draw(page) });
      }
      for (const fileName of [...(lang === 'es' ? Object.keys(MOVED) : []), '404.html']) this.emitFile({ type: 'asset', fileName, source: draw(home) });
    },
  };
}

function sayIn(web: string, lang: Lang): (text: string) => string {
  const words = lang === 'es' ? readWords(web) : {};
  return (text) => words[text] ?? text.split('|')[0];
}

/** Every address about a car: its pages, and what has an address of its own within them, such as a plan, a problem or a figure. */
function pagesAbout(web: string, car: Car, lang: Lang, say: (text: string) => string): Page[] {
  const { id, base, has } = car;
  const spanish = lang === 'es';
  const read = (file: string, of = id) => {
    const place = join(web, 'public/cars', of, file);
    const translated = place.replace(/\.json$/, '.es.json');
    return JSON.parse(readFileSync(spanish && existsSync(translated) ? translated : place, 'utf8'));
  };
  const named = ({ name, es }: { name: string; es?: string }) => (spanish && es ? es : name);
  const whose = `${car.name}, ${car.year}`;
  const pages: Page[] = pagesOf(car, say)
    .filter(({ at }) => !at)
    .flatMap(({ path, name, parts = [] }) => [{ path, name }, ...parts])
    .map(({ path, name }) => ({ path, title: path ? `${name} · ${whose}` : `${whose} · ${name}`, about: wordsOutside(say).about, same: base && [base, path].filter(Boolean).join('/') }));
  const add = (path: string, title: string, about?: string, text?: string[]) => pages.push({ path, title: `${title} · Ford Taunus`, about, text, same: base && `${base}/${path}` });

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
  return pages.map((page) => ({ ...page, path: [id, page.path].filter(Boolean).join('/') }));
}

function shortened(text: string): string {
  return text.length > LONGEST ? `${text.slice(0, text.lastIndexOf(' ', LONGEST))}…` : text;
}

function plain(text: string): string {
  return text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;');
}
