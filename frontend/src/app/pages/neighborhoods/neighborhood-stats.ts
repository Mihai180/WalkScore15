import { NeighborhoodProperties } from '../../core/models';

/** Clasele de accesibilitate și culorile din documentație („Calcularea scorurilor la nivel de cartier”). */
export interface ScoreLevel {
  min: number;
  max: number;
  label: string;
  color: string;
}

export const SCORE_LEVELS: ScoreLevel[] = [
  { min: 0, max: 19, label: 'Foarte redusă', color: '#b71c1c' },
  { min: 20, max: 39, label: 'Redusă', color: '#ef7d22' },
  { min: 40, max: 59, label: 'Moderată', color: '#f6d04d' },
  { min: 60, max: 79, label: 'Bună', color: '#8cc665' },
  { min: 80, max: 100, label: 'Foarte bună', color: '#1a6b3c' },
];

/** Cartierele fără rezultate valide sunt reprezentate separat, cu gri. */
export const NO_SCORE = { label: 'Fără date', color: '#9aa3ad' };

/** Încadrarea se face după scorul rotunjit, cel afișat. */
export function scoreLevel(score: number | null): { label: string; color: string } {
  if (score == null) return NO_SCORE;
  const rounded = Math.round(score);
  return SCORE_LEVELS.find((l) => rounded <= l.max) ?? SCORE_LEVELS[SCORE_LEVELS.length - 1];
}

export interface RankedNeighborhood extends NeighborhoodProperties {
  /** Locul în clasament; cartierele cu același scor afișat împart locul. */
  rank: number | null;
}

/** Clasament descrescător după scor; cartierele fără scor sunt la final, fără loc. */
export function rankNeighborhoods(items: NeighborhoodProperties[]): RankedNeighborhood[] {
  const byName = (a: NeighborhoodProperties, b: NeighborhoodProperties) => a.name.localeCompare(b.name, 'ro');
  const scored = items
    .filter((n) => n.score != null)
    .map((n) => ({ ...n, score: Math.round(n.score!) }))
    .sort((a, b) => b.score - a.score || byName(a, b));
  return [
    ...scored.map((n) => ({ ...n, rank: scored.findIndex((o) => o.score === n.score) + 1 })),
    ...items.filter((n) => n.score == null).sort(byName).map((n) => ({ ...n, rank: null })),
  ];
}

export interface ScoreSummary {
  average: number;
  best: NeighborhoodProperties;
  worst: NeighborhoodProperties;
}

export function summarize(items: NeighborhoodProperties[]): ScoreSummary | null {
  const scored = items.filter((n) => n.score != null).sort((a, b) => b.score! - a.score!);
  if (!scored.length) return null;
  return {
    average: Math.round(scored.reduce((sum, n) => sum + n.score!, 0) / scored.length),
    best: scored[0],
    worst: scored[scored.length - 1],
  };
}
