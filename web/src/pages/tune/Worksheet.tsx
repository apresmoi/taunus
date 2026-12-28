import { inShops, t } from '../../lang';
import type { Catalogue, Program, Step } from '../../data/tuning';
import { type Book, missingTools, stepState } from './log';
import { engineState, slotsOf, stepNumber } from './readings';
import { SafetyWarnings } from './SafetyWarnings';
import styles from './Worksheet.module.css';

interface WorksheetProps {
  program: Program;
  catalogue: Catalogue;
  steps: Step[];
  book: Book;
}

/** Print-only workshop sheet listing pending steps that can be done with the owned tools. */
export function Worksheet({ program, catalogue, steps, book }: WorksheetProps) {
  const printable = steps.filter(
    (step) => !missingTools(book, step).length && !['Good', 'Skipped'].includes(stepState(book, step)),
  );
  const toolName = (id: string) => inShops(catalogue.tools.find((tool) => tool.id === id)!);

  return (
    <section className={styles.paper}>
      <h1>{t('Taunus 2.3 SP · Date ______________')}</h1>
      <p>{program.intro[1]}</p>
      {printable.length === 0 ? (
        <p>{t('No pending checks with these tools.')}</p>
      ) : (
        printable.map((step) => (
          <section key={step.id}>
            <h2>{`${stepNumber(steps, step)} · ${step.title}`}</h2>
            <p>{t('Engine {state} · {tools}', { state: engineState(step), tools: step.tools.map(toolName).join(', ') })}</p>
            <SafetyWarnings book={book} steps={steps} step={step} />
            {step.care && <strong>{step.care}</strong>}
            <ol>
              {step.instructions.map((text) => (
                <li key={text}>{text}</li>
              ))}
            </ol>
            {step.readings.map((reading) => (
              <p key={reading.id} className={styles.writing}>
                {`${reading.name}  ${' __________ '.repeat(slotsOf(reading))}${reading.unit}`}
              </p>
            ))}
            <p className={styles.writing}>
              {t('Notes')} ___________________________________________________________________
            </p>
          </section>
        ))
      )}
    </section>
  );
}
