import { HttpErrorResponse } from '@angular/common/http';
import { AfterViewInit, Component, ElementRef, inject, OnDestroy, OnInit, signal, viewChild } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, RouterLink } from '@angular/router';
import esriConfig from '@arcgis/core/config';
import Graphic from '@arcgis/core/Graphic';
import ArcGISMap from '@arcgis/core/Map';
import Point from '@arcgis/core/geometry/Point';
import GeoJSONLayer from '@arcgis/core/layers/GeoJSONLayer';
import GraphicsLayer from '@arcgis/core/layers/GraphicsLayer';
import UniqueValueRenderer from '@arcgis/core/renderers/UniqueValueRenderer';
import SimpleMarkerSymbol from '@arcgis/core/symbols/SimpleMarkerSymbol';
import MapView from '@arcgis/core/views/MapView';
import Expand from '@arcgis/core/widgets/Expand';
import Legend from '@arcgis/core/widgets/Legend';

import { environment } from '../../../environments/environment';
import { Category, GeocodeCandidate } from '../../core/models';
import { Api } from '../../core/services/api';
import { Auth } from '../../core/services/auth';
import { Notification } from '../../core/services/notification';
import { LoadingSpinner } from '../../shared/loading-spinner/loading-spinner';
import { categoryFilter, inBucharest, locationFromParams } from './map-utils';
import { poiPopupContent, poiSymbol } from './poi-display';

const BUCHAREST_CENTER: [number, number] = [26.1025, 44.4268];

function poiMarker(categoryId: number): SimpleMarkerSymbol {
  const { color, path } = poiSymbol(categoryId);
  return new SimpleMarkerSymbol({ style: 'path', path, color, size: 10, outline: { color: [255, 255, 255], width: 0.75 } });
}

/** Simbol propriu fiecărei categorii (F21); simbolurile cresc odată cu nivelul de zoom. */
function poiRenderer(categories: Category[]): UniqueValueRenderer {
  return new UniqueValueRenderer({
    field: 'category_id',
    legendOptions: { title: 'Categorie' },
    // simbol neutru doar până la încărcarea categoriilor
    defaultSymbol: categories.length ? null : poiMarker(0),
    uniqueValueInfos: categories.map((c) => ({ value: c.id, label: c.name, symbol: poiMarker(c.id) })),
    visualVariables: [
      {
        type: 'size',
        valueExpression: '$view.scale',
        legendOptions: { showLegend: false },
        stops: [
          { value: 5_000, size: 16 },
          { value: 20_000, size: 11 },
          { value: 80_000, size: 7 },
          { value: 300_000, size: 4 },
        ],
      },
    ],
  });
}

export interface SelectedLocation {
  lon: number;
  lat: number;
  address: string | null;
}

/** Harta interactivă (F01), selectarea locației (F02), filtrarea punctelor de interes (F03),
 *  căutarea adreselor și marcarea locației (F05), simboluri pe categorii (F21) și pop-up-uri (F22),
 *  salvarea locației la favorite (F28). Analiza și scorul: T06. */
@Component({
  imports: [FormsModule, LoadingSpinner, RouterLink],
  selector: 'app-map',
  styleUrl: './map.css',
  templateUrl: './map.html',
})
export class MapPage implements OnInit, AfterViewInit, OnDestroy {
  private readonly api = inject(Api);
  private readonly notify = inject(Notification);
  private readonly route = inject(ActivatedRoute);
  protected readonly auth = inject(Auth);
  private readonly mapEl = viewChild.required<ElementRef<HTMLDivElement>>('mapView');
  private view?: MapView;

  protected readonly loading = signal(true);
  protected readonly selected = signal<SelectedLocation | null>(null);

  // Căutare adresă (F05)
  protected query = '';
  protected readonly searching = signal(false);
  protected readonly searchError = signal<string | null>(null);
  protected readonly candidates = signal<GeocodeCandidate[]>([]);

  // Salvare la favorite (F28)
  protected favoriteName = '';
  protected readonly savingFavorite = signal(false);
  protected readonly favoriteSaved = signal(false);
  protected readonly favoriteError = signal<string | null>(null);

  // Filtrare categorii (F03)
  protected readonly categories = signal<Category[]>([]);
  protected readonly activeCategories = signal<Set<number>>(new Set());

  readonly selectionLayer = new GraphicsLayer({ title: 'Locația selectată', listMode: 'hide' });
  readonly poiLayer = new GeoJSONLayer({
    title: 'Puncte de interes',
    url: `${this.api.baseUrl}/pois`,
    outFields: ['*'],
    renderer: poiRenderer([]),
    popupTemplate: {
      title: '{name}',
      outFields: ['*'],
      content: (event: { graphic: Graphic }) => poiPopupContent(event.graphic.attributes),
    },
  });

  ngOnInit(): void {
    this.api.categories().subscribe({
      next: (cats) => {
        this.categories.set(cats);
        this.activeCategories.set(new Set(cats.map((c) => c.id)));
        this.poiLayer.renderer = poiRenderer(cats);
      },
      error: () => this.notify.error('Categoriile nu au putut fi încărcate.'),
    });
  }

  ngAfterViewInit(): void {
    if (environment.arcgisApiKey) esriConfig.apiKey = environment.arcgisApiKey;

    const map = new ArcGISMap({
      basemap: environment.arcgisApiKey ? 'arcgis/streets' : 'osm',
      layers: [this.poiLayer, this.selectionLayer],
    });

    this.view = new MapView({
      container: this.mapEl().nativeElement,
      map,
      center: BUCHAREST_CENTER,
      zoom: 12,
      constraints: { minZoom: 10 },
    });
    // Pe ecrane mici legenda pornește închisă, ca să nu acopere harta
    this.view.ui.add(
      new Expand({
        view: this.view,
        content: new Legend({ view: this.view }),
        expanded: !window.matchMedia('(max-width: 768px)').matches,
        mode: 'floating',
        expandTooltip: 'Afișează legenda',
        collapseTooltip: 'Ascunde legenda',
      }),
      'bottom-left',
    );

    // F02: selectare directă pe hartă (clicul pe un punct de interes deschide doar pop-up-ul)
    this.view.on('click', async (e) => {
      const hit = await this.view!.hitTest(e, { include: [this.poiLayer] });
      if (hit.results.length) return;
      const p = e.mapPoint;
      if (p?.longitude == null || p.latitude == null) return;
      if (!inBucharest(p.longitude, p.latitude)) {
        this.notify.error('Locație invalidă: selectați un punct din București.');
        return;
      }
      this.candidates.set([]);
      this.selectLocation({ lon: p.longitude, lat: p.latitude, address: null }, false);
    });
    this.view.when(
      () => {
        this.loading.set(false);
        const location = locationFromParams(this.route.snapshot.queryParamMap);
        if (location) this.selectLocation(location, true);
      },
      () => {
        this.loading.set(false);
        this.notify.error('Harta nu a putut fi încărcată.');
      },
    );
  }

  ngOnDestroy(): void {
    this.view?.destroy();
  }

  // ------------------------------------------------------------------ F05: căutare adresă

  search(): void {
    const address = this.query.trim();
    this.searchError.set(null);
    this.candidates.set([]);
    if (address.length < 3) {
      this.searchError.set('Introduceți o adresă (minimum 3 caractere).');
      return;
    }
    this.searching.set(true);
    this.api.geocode(address).subscribe({
      next: (results) => {
        this.searching.set(false);
        if (results.length === 1) this.chooseCandidate(results[0]);
        else this.candidates.set(results);
      },
      error: (err: HttpErrorResponse) => {
        this.searching.set(false);
        if (err.status === 404 || err.status === 400) {
          this.searchError.set(err.error?.error?.message ?? 'Adresa nu a fost găsită.');
        } else if (err.status >= 500) {
          this.searchError.set('Serviciul de geocodificare nu este disponibil momentan.');
        }
      },
    });
  }

  chooseCandidate(c: GeocodeCandidate): void {
    this.candidates.set([]);
    this.query = c.address;
    this.selectLocation({ lon: c.lon, lat: c.lat, address: c.address }, true);
  }

  // ------------------------------------------------------------------ F02: locația selectată

  private selectLocation(location: SelectedLocation, zoom: boolean): void {
    this.selected.set(location);
    this.favoriteName = '';
    this.favoriteSaved.set(false);
    this.favoriteError.set(null);
    this.selectionLayer.removeAll();
    this.selectionLayer.add(
      new Graphic({
        geometry: new Point({ longitude: location.lon, latitude: location.lat }),
        symbol: new SimpleMarkerSymbol({
          style: 'circle',
          color: [198, 40, 40, 0.95],
          size: 14,
          outline: { color: [255, 255, 255], width: 2 },
        }),
        attributes: { address: location.address },
      }),
    );
    if (zoom) this.view?.goTo({ center: [location.lon, location.lat], zoom: 16 }).catch(() => undefined);
  }

  clearSelection(): void {
    this.selected.set(null);
    this.selectionLayer.removeAll();
  }

  // ------------------------------------------------------------------ F28: salvare la favorite

  /** Pagina la care se revine după autentificare, cu aceeași locație selectată. */
  protected returnUrl(s: SelectedLocation): string {
    const params = new URLSearchParams({ lat: `${s.lat}`, lon: `${s.lon}` });
    if (s.address) params.set('adresa', s.address);
    return `/harta?${params}`;
  }

  saveFavorite(): void {
    const location = this.selected();
    if (!location || this.savingFavorite()) return;
    const name = this.favoriteName.trim();
    if (!name) {
      this.favoriteError.set('Introduceți un nume pentru locație.');
      return;
    }
    this.favoriteError.set(null);
    this.savingFavorite.set(true);
    this.api.addFavorite({ name, ...location }).subscribe({
      next: () => {
        this.savingFavorite.set(false);
        this.notify.success(`„${name}” a fost salvată la favorite.`);
        // între timp putea fi selectată altă locație
        if (this.selected() === location) this.favoriteSaved.set(true);
      },
      error: (err: HttpErrorResponse) => {
        this.savingFavorite.set(false);
        if (this.selected() === location && (err.status === 400 || err.status === 409)) {
          this.favoriteError.set(err.error?.error?.message ?? 'Locația nu a putut fi salvată.');
        }
      },
    });
  }

  // ------------------------------------------------------------------ F03: filtrare categorii

  protected readonly symbolOf = poiSymbol;

  isActive(id: number): boolean {
    return this.activeCategories().has(id);
  }

  toggleCategory(id: number, checked: boolean): void {
    const next = new Set(this.activeCategories());
    if (checked) next.add(id);
    else next.delete(id);
    this.activeCategories.set(next);
    this.poiLayer.definitionExpression = categoryFilter([...next].sort((a, b) => a - b));
  }

  setAllCategories(checked: boolean): void {
    const next = new Set(checked ? this.categories().map((c) => c.id) : []);
    this.activeCategories.set(next);
    this.poiLayer.definitionExpression = categoryFilter([...next]);
  }
}
