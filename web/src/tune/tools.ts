import { make, makeLink } from '../dom';
import type { Log } from './log';
import { link, type Catalogue, type Offer } from './program';

function offer(o: Offer) {
  const price = (amount: number) => 'ARS ' + amount.toLocaleString('es-AR');
  const amount = o.priceArs ? price(o.priceArs) : 'Ask for price';
  const transfer = o.transferArs ? ' · ' + price(o.transferArs) + ' by transfer' : '';
  return make('div', 'offer', makeLink(o.url, o.shop + ' · ' + amount + ' ↗'),
    make('p', 'quiet', o.name + ' · ' + o.stock.replaceAll('-', ' ') + transfer), make('p', '', o.note));
}

export function count(log: Log) {
  const ready = log.steps.filter(s => !log.missing(s).length).length;
  return `Tools for ${ready} of ${log.steps.length} steps`;
}

function suggestion(log: Log) {
  const ranked = log.tools.filter(t => !log.data.owned.includes(t.id)).map(tool => {
    const steps = log.steps.filter(s => {
      const missing = log.missing(s);
      return missing.length === 1 && missing[0] === tool.id && !['Good', 'Skipped'].includes(log.state(s));
    });
    return { tool, steps };
  }).sort((a, b) => b.steps.length - a.steps.length);
  const available = log.steps.filter(s => !log.missing(s).length);
  const box = make('div', 'suggestion', make('details', '',
    make('summary', '', make('strong', '', count(log))),
    ...available.map(s => link(s.id, s.title + ' · ' + log.state(s)))));
  const best = ranked[0];
  if (!best?.steps.length) {
    box.append(make('p', '', 'No single extra tool opens another pending step.'));
    return box;
  }
  const { tool, steps } = best;
  box.append(make('p', '', tool.es + ' adds ' + steps.length + (steps.length === 1 ? ' check.' : ' checks.')),
    make('div', 'related', ...steps.map(s => link(s.id, s.title))));
  const listing = tool.offers.find(o => o.stock === 'in-stock') ?? tool.offers[0];
  if (listing) box.append(offer(listing));
  else box.append(make('p', '', tool.value));
  return box;
}

export function inventory(catalogue: Catalogue, log: Log, refresh: () => void) {
  const next = make('div', '', suggestion(log));
  next.setAttribute('aria-live', 'polite');
  const page = make('section', 'narrow', make('h1', '', 'What I have'),
    make('p', '', 'Tick tools you can use or borrow. Check the safety steps before starting.'),
    next, make('details', '', make('summary', '', 'Buying advice · Prices checked ' + catalogue.checkedOn),
      ...catalogue.notes.map(n => make('p', '', n))));
  for (const tool of catalogue.tools) {
    const check = make('input');
    check.type = 'checkbox';
    check.checked = log.data.owned.includes(tool.id);
    check.onchange = () => {
      const owned = log.data.owned.filter(id => id !== tool.id);
      if (check.checked) owned.push(tool.id);
      log.data.owned = owned;
      log.save();
      next.replaceChildren(suggestion(log));
      refresh();
    };
    const details = make('details', '', make('summary', '', 'Details'),
      make('p', '', tool.priority.replaceAll('-', ' ') + ' · ' + tool.value),
      make('p', '', tool.spec), make('p', '', 'Avoid ', tool.avoid),
      ...tool.offers.map(offer),
      make('div', 'related', ...log.steps.filter(s => tool.unlocks.includes(s.id)).map(s => link(s.id, s.title))));
    page.append(make('div', 'tool', make('label', 'tick', check,
      make('span', '', tool.es, make('small', 'quiet', tool.name))), details));
  }
  return page;
}
