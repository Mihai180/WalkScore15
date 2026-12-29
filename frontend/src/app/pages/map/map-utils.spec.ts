import { categoryFilter, inBucharest, locationFromParams } from './map-utils';

describe('map helpers', () => {
  it('builds the category filter expression', () => {
    expect(categoryFilter([1, 3])).toBe('category_id IN (1,3)');
    expect(categoryFilter([])).toBe('1=0');
  });

  it('checks that a location is in Bucharest', () => {
    expect(inBucharest(26.1025, 44.4355)).toBe(true);
    expect(inBucharest(25.59, 45.65)).toBe(false);
  });

  it('reads a location from the URL, ignoring invalid ones', () => {
    const read = (query: string) => locationFromParams(new URLSearchParams(query));
    expect(read('lat=44.4355&lon=26.1025&adresa=Universitate')).toEqual({ lat: 44.4355, lon: 26.1025, address: 'Universitate' });
    expect(read('')).toBeNull();
    expect(read('lat=abc&lon=26.1')).toBeNull();
    expect(read('lat=46.77&lon=23.6')).toBeNull();
  });
});
