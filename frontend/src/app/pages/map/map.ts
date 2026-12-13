import { AfterViewInit, Component, ElementRef, inject, OnDestroy, signal, viewChild } from '@angular/core';
import esriConfig from '@arcgis/core/config';
import ArcGISMap from '@arcgis/core/Map';
import MapView from '@arcgis/core/views/MapView';
import GeoJSONLayer from '@arcgis/core/layers/GeoJSONLayer';
import GraphicsLayer from '@arcgis/core/layers/GraphicsLayer';
import Legend from '@arcgis/core/widgets/Legend';

import { environment } from '../../../environments/environment';
import { Api } from '../../core/services/api';
import { LoadingSpinner } from '../../shared/loading-spinner/loading-spinner';

const BUCHAREST_CENTER: [number, number] = [26.1025, 44.4268];

/** Harta interactivă a Bucureștiului (F01). Selectare/analiză: F02-F10 (M2). */
@Component({
  imports: [LoadingSpinner],
  selector: 'app-map',
  styleUrl: './map.css',
  templateUrl: './map.html',
})
export class MapPage implements AfterViewInit, OnDestroy {
  private readonly api = inject(Api);
  private readonly mapEl = viewChild.required<ElementRef<HTMLDivElement>>('mapView');
  private view?: MapView;

  protected readonly loading = signal(true);
  protected readonly selected = signal<{ lon: number; lat: number } | null>(null);
  readonly selectionLayer = new GraphicsLayer({ title: 'Locația selectată' });

  ngAfterViewInit(): void {
    if (environment.arcgisApiKey) esriConfig.apiKey = environment.arcgisApiKey;

    const poiLayer = new GeoJSONLayer({
      title: 'Puncte de interes',
      url: `${this.api.baseUrl}/pois`,
      outFields: ['*'],
      popupTemplate: { title: '{name}', content: '{category}<br>{address}' },
    });

    const map = new ArcGISMap({
      basemap: environment.arcgisApiKey ? 'arcgis/streets' : 'osm',
      layers: [poiLayer, this.selectionLayer],
    });

    this.view = new MapView({
      container: this.mapEl().nativeElement,
      map,
      center: BUCHAREST_CENTER,
      zoom: 12,
      constraints: { minZoom: 10 },
    });
    this.view.ui.add(new Legend({ view: this.view }), 'bottom-left');

    this.view.on('click', (e) => {
      const p = e.mapPoint;
      if (p?.longitude != null && p.latitude != null) this.selected.set({ lon: p.longitude, lat: p.latitude });
    });
    this.view.when(() => this.loading.set(false), () => this.loading.set(false));
  }

  ngOnDestroy(): void {
    this.view?.destroy();
  }
}
