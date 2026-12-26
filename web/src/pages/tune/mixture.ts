// Pure mixture-table formatting and fuel-jet sizing estimates.

import type { Limit } from '../../data/tuning';
import { parseDecimal } from './readings';

export function formatLambdaTarget(limit: Limit): string {
  return limit.min && limit.max ? `${limit.min.toFixed(2)}–${limit.max.toFixed(2)}` : 'No target';
}

export function estimateJetChange(oldText: string, measuredText: string, targetText: string): string {
  const oldDiameter = parseDecimal(oldText);
  const measured = parseDecimal(measuredText);
  const target = parseDecimal(targetText);
  if (![oldDiameter, measured, target].every((number) => Number.isFinite(number) && number > 0)) {
    return 'Enter three positive numbers.';
  }
  const factor = measured / target;
  const diameter = oldDiameter * Math.sqrt(factor);
  const formatChange = (ratio: number) => `${ratio > 1 ? '+' : ''}${((ratio - 1) * 100).toFixed(1)}%`;
  return `Fuel flow ${formatChange(factor)} · Diameter ${formatChange(Math.sqrt(factor))} → ${diameter.toFixed(3)} mm`;
}
