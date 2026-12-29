import { poiDetails, poiPopupContent, poiSymbol } from './poi-display';

describe('poi display', () => {
  it('uses a distinct color and shape for each category', () => {
    const symbols = [1, 2, 3, 4, 5].map(poiSymbol);
    expect(new Set(symbols.map((s) => s.color)).size).toBe(5);
    expect(new Set(symbols.map((s) => s.path)).size).toBe(5);
  });

  it('falls back to a neutral symbol for an unknown category', () => {
    expect(poiSymbol(99).path).toBeTruthy();
    expect([1, 2, 3, 4, 5].map((id) => poiSymbol(id).color)).not.toContain(poiSymbol(99).color);
  });

  it('describes a point, including a missing address', () => {
    expect(poiDetails({ category_id: 4, category: 'Sănătate', address: null, source: 'osm' })).toEqual([
      { label: 'Categorie', value: 'Sănătate' },
      { label: 'Adresă', value: 'Adresă indisponibilă' },
      { label: 'Sursă', value: 'OpenStreetMap' },
    ]);
    expect(poiDetails({ category_id: 1, category: 'Educație', address: 'Str. Lungă 5' })).toHaveLength(2);
  });

  it('renders values as text, not HTML', () => {
    const el = poiPopupContent({ category_id: 2, category: 'Comerț', address: '<img src=x onerror=alert(1)>' });
    expect(el.querySelector('img')).toBeNull();
    expect(el.textContent).toContain('<img src=x');
  });
});
