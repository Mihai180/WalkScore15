import { NeighborhoodProperties } from '../../core/models';
import { NO_SCORE, rankNeighborhoods, scoreLevel, summarize } from './neighborhood-stats';

const n = (id: number, name: string, score: number | null): NeighborhoodProperties => ({ id, name, score, sample_count: 5 });
const ITEMS = [n(1, 'Titan', 76), n(2, 'Colentina', null), n(3, 'Floreasca', 88.4), n(4, 'Aviației', 75.6), n(5, 'Giurgiului', 18)];

describe('neighborhood stats', () => {
  it('assigns the documented levels, using the rounded score', () => {
    const labels = [0, 19.4, 19.5, 39, 40, 59, 60, 79.4, 79.5, 100].map((s) => scoreLevel(s).label);
    expect(labels).toEqual([
      'Foarte redusă', 'Foarte redusă', 'Redusă', 'Redusă', 'Moderată', 'Moderată', 'Bună', 'Bună', 'Foarte bună', 'Foarte bună',
    ]);
    expect(scoreLevel(null)).toBe(NO_SCORE);
  });

  it('ranks by score, sharing ties and leaving missing scores last', () => {
    expect(rankNeighborhoods(ITEMS).map((x) => [x.rank, x.name])).toEqual([
      [1, 'Floreasca'], [2, 'Aviației'], [2, 'Titan'], [4, 'Giurgiului'], [null, 'Colentina'],
    ]);
  });

  it('summarizes only neighborhoods with a score', () => {
    const s = summarize(ITEMS)!;
    expect([s.average, s.best.name, s.worst.name]).toEqual([65, 'Floreasca', 'Giurgiului']);
    expect(summarize([n(1, 'X', null)])).toBeNull();
  });
});
