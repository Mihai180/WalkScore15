/** Simbolurile (F21) și conținutul pop-up-ului (F22) pentru punctele de interes.
 *  Fără dependențe ArcGIS: aceeași definiție e folosită pe hartă, în legendă și în lista de filtre. */

export interface PoiSymbol {
  color: string;
  /** Contur SVG într-un pătrat de 16×16. */
  path: string;
}

/** Formă și culoare distincte, ca simbolurile să poată fi deosebite și fără culoare. */
const POI_SYMBOLS: Record<number, PoiSymbol> = {
  1: { color: '#1565c0', path: 'M8 1 L15 15 L1 15 Z' }, // Educație – triunghi
  2: { color: '#e67700', path: 'M2 2 L14 2 L14 14 L2 14 Z' }, // Comerț – pătrat
  3: { color: '#2e7d32', path: 'M8 1 A7 7 0 1 1 8 15 A7 7 0 1 1 8 1 Z' }, // Recreere – cerc
  4: { color: '#d32f2f', path: 'M5 1 L11 1 L11 5 L15 5 L15 11 L11 11 L11 15 L5 15 L5 11 L1 11 L1 5 L5 5 Z' }, // Sănătate – cruce
  5: { color: '#6a1b9a', path: 'M8 0 L16 8 L8 16 L0 8 Z' }, // Transport public – romb
};

const DEFAULT_SYMBOL: PoiSymbol = { color: '#5f6b7a', path: 'M8 3 A5 5 0 1 1 8 13 A5 5 0 1 1 8 3 Z' };

const SOURCE_LABELS: Record<string, string> = {
  osm: 'OpenStreetMap',
  admin: 'Adăugat de administrator',
  seed: 'Date de test',
};

export function poiSymbol(categoryId: number): PoiSymbol {
  return POI_SYMBOLS[categoryId] ?? DEFAULT_SYMBOL;
}

export interface PoiAttributes {
  category_id: number;
  category: string;
  address?: string | null;
  source?: string | null;
}

export function poiDetails(poi: PoiAttributes): { label: string; value: string }[] {
  const details = [
    { label: 'Categorie', value: poi.category },
    { label: 'Adresă', value: poi.address?.trim() || 'Adresă indisponibilă' },
  ];
  if (poi.source) details.push({ label: 'Sursă', value: SOURCE_LABELS[poi.source] ?? poi.source });
  return details;
}

/** Conținutul pop-up-ului. Valorile sunt puse ca text (nu HTML), deoarece provin din surse externe. */
export function poiPopupContent(poi: PoiAttributes): HTMLElement {
  const list = document.createElement('dl');
  list.className = 'poi-popup';
  list.style.setProperty('--poi-color', poiSymbol(poi.category_id).color);
  for (const { label, value } of poiDetails(poi)) {
    const dt = document.createElement('dt');
    dt.textContent = label;
    const dd = document.createElement('dd');
    dd.textContent = value;
    list.append(dt, dd);
  }
  return list;
}
