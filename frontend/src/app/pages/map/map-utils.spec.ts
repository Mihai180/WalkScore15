import { categoryFilter, inBucharest } from './map-utils';

describe('map helpers', () => {
  it('builds the category filter expression', () => {
    expect(categoryFilter([1, 3])).toBe('category_id IN (1,3)');
    expect(categoryFilter([])).toBe('1=0');
  });

  it('checks that a location is in Bucharest', () => {
    expect(inBucharest(26.1025, 44.4355)).toBe(true);
    expect(inBucharest(25.59, 45.65)).toBe(false);
  });
});
