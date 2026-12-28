// Pure mixture-table formatting and fuel-jet sizing estimates.

import { figure, t } from '../../lang';
import type { Limit } from '../../data/tuning';
import { parseDecimal } from './readings';

export function formatLambdaTarget(limit: Limit): string {
  return limit.min && limit.max ? `${figure(limit.min, 2)}–${figure(limit.max, 2)}` : t('No target');
}

export function estimateJetChange(oldText: string, measuredText: string, targetText: string): string {
  const oldDiameter = parseDecimal(oldText);
  const measured = parseDecimal(measuredText);
  const target = parseDecimal(targetText);
  if (![oldDiameter, measured, target].every((number) => Number.isFinite(number) && number > 0)) {
    return t('Enter three positive numbers.');
  }
  const factor = measured / target;
  const diameter = oldDiameter * Math.sqrt(factor);
  const formatChange = (ratio: number) => `${ratio > 1 ? '+' : ''}${figure((ratio - 1) * 100, 1)}%`;
  return t('Fuel flow {flow} · Diameter {change} → {diameter} mm', {
    flow: formatChange(factor),
    change: formatChange(Math.sqrt(factor)),
    diameter: figure(diameter, 3),
  });
}
