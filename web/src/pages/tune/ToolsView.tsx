import { longDay } from '../../ui/words';
import { beside, figure, inShops, t } from '../../lang';
import { Link } from 'react-router';
import { useCar } from '../../cars/car';
import type { Catalogue, Offer, Step } from '../../data/tuning';
import { OutLink } from '../../ui/OutLink';
import { stateLabel, type Book, countReadySteps, missingTools, stepState, suggestNextTool } from './log';
import styles from './ToolsView.module.css';

const PRIORITY: Record<string, string> = {
  'use-existing': t('use existing'),
  'borrow-or-buy': t('borrow or buy'),
  'buy-first': t('buy first'),
  'borrow-or-shop': t('borrow or shop'),
  'buy-after-baseline': t('buy after baseline'),
  'later': t('later'),
};

const STOCK: Record<string, string> = {
  'out-of-stock': t('out of stock'),
  'listed': t('listed'),
  'in-stock': t('in stock'),
  'reference': t('reference'),
};

interface ToolsViewProps {
  catalogue: Catalogue;
  steps: Step[];
  book: Book;
  onOwnedChange: (owned: string[]) => void;
}

/** Tool checklist, readiness summary, next-tool recommendation and local offers. */
export function ToolsView({ catalogue, steps, book, onOwnedChange }: ToolsViewProps) {
  const car = useCar();
  const available = steps.filter((step) => !missingTools(book, step).length);
  const suggestion = suggestNextTool(book, steps, catalogue.tools);
  const bestListing = suggestion
    ? suggestion.tool.offers.find((offer) => offer.stock === 'in-stock') ?? suggestion.tool.offers[0]
    : undefined;

  const toggleTool = (toolId: string, owned: boolean) => {
    const remaining = book.owned.filter((id) => id !== toolId);
    onOwnedChange(owned ? [...remaining, toolId] : remaining);
  };

  return (
    <section className={styles.narrow}>
      <h1>{t('What I have')}</h1>
      <p className={styles.lead}>{t('Tick tools you can use or borrow. Check the safety steps before starting.')}</p>

      <div aria-live="polite">
        <div className={styles.suggestion}>
          <details>
            <summary>
              <strong>{countReadySteps(book, steps)}</strong>
            </summary>
            {available.map((step) => (
              <Link key={step.id} to={`/${car.id}/tune/${step.id}`}>
                {`${step.title} · ${stateLabel(stepState(book, step))}`}
              </Link>
            ))}
          </details>

          {suggestion ? (
            <>
              <p>
                {suggestion.steps.length === 1
                  ? t('{tool} adds 1 check.', { tool: inShops(suggestion.tool) })
                  : t('{tool} adds {n} checks.', { tool: inShops(suggestion.tool), n: figure(suggestion.steps.length) })}
              </p>
              <div className={styles.related}>
                {suggestion.steps.map((step) => (
                  <Link key={step.id} to={`/${car.id}/tune/${step.id}`}>
                    {step.title}
                  </Link>
                ))}
              </div>
              {bestListing ? <OfferItem offer={bestListing} /> : <p>{suggestion.tool.value}</p>}
            </>
          ) : (
            <p>{t('No single extra tool opens another pending step.')}</p>
          )}
        </div>
      </div>

      <details>
        <summary>{t('Buying advice · Prices checked {date}', { date: longDay(catalogue.checkedOn) })}</summary>
        {catalogue.notes.map((note) => (
          <p key={note}>{note}</p>
        ))}
      </details>

      {catalogue.tools.map((tool) => {
        const unlocked = steps.filter((step) => tool.unlocks.includes(step.id));
        return (
          <div key={tool.id} className={styles.tool}>
            <label className={styles.tick}>
              <input
                type="checkbox"
                checked={book.owned.includes(tool.id)}
                onChange={(event) => toggleTool(tool.id, event.target.checked)}
              />
              <span>
                {inShops(tool)}
                {beside(tool.other) && <small className="quiet">{tool.name}</small>}
              </span>
            </label>
            <details>
              <summary>{t('Details')}</summary>
              <p>{`${PRIORITY[tool.priority]} · ${tool.value}`}</p>
              <p>{tool.spec}</p>
              <p>{t('Avoid {what}', { what: tool.avoid })}</p>
              {tool.offers.map((offer) => (
                <OfferItem key={`${offer.shop}-${offer.name}-${offer.url}`} offer={offer} />
              ))}
              <div className={styles.related}>
                {unlocked.map((step) => (
                  <Link key={step.id} to={`/${car.id}/tune/${step.id}`}>
                    {step.title}
                  </Link>
                ))}
              </div>
            </details>
          </div>
        );
      })}
    </section>
  );
}

function OfferItem({ offer }: { offer: Offer }) {
  const formatPrice = (amount: number) => t('ARS {price}', { price: figure(amount) });
  const amount = offer.priceArs ? formatPrice(offer.priceArs) : t('Ask for price');
  const transfer = offer.transferArs ? ` · ${t('{price} by transfer', { price: formatPrice(offer.transferArs) })}` : '';

  return (
    <div className={styles.offer}>
      <OutLink to={offer.url}>{`${offer.shop} · ${amount} ↗`}</OutLink>
      <p className="quiet">{`${offer.name} · ${STOCK[offer.stock]}${transfer}`}</p>
      <p>{offer.note}</p>
    </div>
  );
}
