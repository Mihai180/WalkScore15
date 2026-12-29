/** Funcții ajutătoare pentru harta interactivă (fără dependențe ArcGIS, testabile separat). */

// Aceeași încadrare ca BUCHAREST_BBOX din backend (validarea locației)
export const BUCHAREST_BBOX = { minLon: 25.96, minLat: 44.33, maxLon: 26.24, maxLat: 44.55 };

/** Expresia de filtrare a stratului de puncte de interes după categorii (F03). */
export function categoryFilter(selectedIds: number[]): string {
  return selectedIds.length ? `category_id IN (${selectedIds.join(',')})` : '1=0';
}

/** Locația primită prin URL (`/harta?lat=..&lon=..&adresa=..`), ex. din pagina de favorite. */
export function locationFromParams(params: { get(name: string): string | null }) {
  const lat = parseFloat(params.get('lat') ?? '');
  const lon = parseFloat(params.get('lon') ?? '');
  return inBucharest(lon, lat) ? { lon, lat, address: params.get('adresa') } : null;
}

export function inBucharest(lon: number, lat: number): boolean {
  const b = BUCHAREST_BBOX;
  return lon >= b.minLon && lon <= b.maxLon && lat >= b.minLat && lat <= b.maxLat;
}
