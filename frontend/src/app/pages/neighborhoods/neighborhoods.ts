import { AfterViewInit, Component, computed, ElementRef, inject, OnDestroy, signal, viewChild } from '@angular/core';
import esriConfig from '@arcgis/core/config';
import ArcGISMap from '@arcgis/core/Map';
import Graphic from '@arcgis/core/Graphic';
import GeoJSONLayer from '@arcgis/core/layers/GeoJSONLayer';
import LabelClass from '@arcgis/core/layers/support/LabelClass';
import ClassBreaksRenderer from '@arcgis/core/renderers/ClassBreaksRenderer';
import SimpleFillSymbol from '@arcgis/core/symbols/SimpleFillSymbol';
import MapView from '@arcgis/core/views/MapView';
import Expand from '@arcgis/core/widgets/Expand';
import Legend from '@arcgis/core/widgets/Legend';

import { environment } from '../../../environments/environment';
import { NeighborhoodCollection } from '../../core/models';
import { Api } from '../../core/services/api';
import { Notification } from '../../core/services/notification';
import { LoadingSpinner } from '../../shared/loading-spinner/loading-spinner';
import { NO_SCORE, rankNeighborhoods, SCORE_LEVELS, scoreLevel, summarize } from './neighborhood-stats';

export const MAX_COMPARED = 3;

const fill = (color: string) => new SimpleFillSymbol({ color, outline: { color: [255, 255, 255], width: 1.5 } });

function scoreRenderer(): ClassBreaksRenderer {
  return new ClassBreaksRenderer({
    // scorul rotunjit, ca încadrarea pe hartă să fie aceeași cu cea din listă
    valueExpression: 'IIf(IsEmpty($feature.score), null, Round($feature.score))',
    valueExpressionTitle: 'Nivel de accesibilitate',
    defaultSymbol: fill(NO_SCORE.color),
    defaultLabel: NO_SCORE.label,
    classBreakInfos: SCORE_LEVELS.map((l) => ({
      minValue: l.min,
      maxValue: l.max,
      label: `${l.min}–${l.max} · ${l.label}`,
      symbol: fill(l.color),
    })),
  });
}

function popupContent(graphic: Graphic): HTMLElement {
  const { score, sample_count } = graphic.attributes;
  const p = document.createElement('p');
  p.textContent =
    score == null
      ? 'Nu există rezultate valide pentru acest cartier.'
      : `Scor ${Math.round(score)} din 100 · accesibilitate ${scoreLevel(score).label.toLowerCase()} · ${sample_count} locații analizate`;
  return p;
}

/** Harta tematică a cartierelor (F25), clasamentul și compararea scorurilor (F26). */
@Component({
  imports: [LoadingSpinner],
  selector: 'app-neighborhoods',
  styleUrl: './neighborhoods.css',
  templateUrl: './neighborhoods.html',
})
export class Neighborhoods implements AfterViewInit, OnDestroy {
  private readonly api = inject(Api);
  private readonly notify = inject(Notification);
  private readonly mapEl = viewChild.required<ElementRef<HTMLDivElement>>('mapView');
  private view?: MapView;
  private layer?: GeoJSONLayer;
  private dataUrl?: string;

  protected readonly maxCompared = MAX_COMPARED;
  protected readonly levelOf = scoreLevel;
  protected readonly loading = signal(true);
  protected readonly failed = signal(false);
  protected readonly data = signal<NeighborhoodCollection | null>(null);
  private readonly items = computed(() => this.data()?.features.map((f) => f.properties) ?? []);
  protected readonly ranking = computed(() => rankNeighborhoods(this.items()));
  protected readonly summary = computed(() => summarize(this.items()));

  protected readonly comparedIds = signal<number[]>([]);
  protected readonly compared = computed(() => this.ranking().filter((n) => this.comparedIds().includes(n.id)));

  ngAfterViewInit(): void {
    if (environment.arcgisApiKey) esriConfig.apiKey = environment.arcgisApiKey;
    this.view = new MapView({
      container: this.mapEl().nativeElement,
      map: new ArcGISMap({ basemap: environment.arcgisApiKey ? 'arcgis/light-gray' : 'osm' }),
      center: [26.09, 44.437],
      zoom: 11,
      constraints: { minZoom: 10 },
    });
    this.view.when(undefined, () => this.notify.error('Harta nu a putut fi încărcată.'));
    this.load();
  }

  ngOnDestroy(): void {
    this.view?.destroy();
    if (this.dataUrl) URL.revokeObjectURL(this.dataUrl);
  }

  load(): void {
    this.loading.set(true);
    this.failed.set(false);
    this.api.neighborhoods().subscribe({
      next: (data) => {
        this.data.set(data);
        this.loading.set(false);
        this.showOnMap(data);
      },
      error: () => {
        this.failed.set(true);
        this.loading.set(false);
      },
    });
  }

  private showOnMap(data: NeighborhoodCollection): void {
    if (!this.view || this.view.destroyed || !data.features.length) return;
    // Harta folosește datele deja descărcate pentru listă, fără o a doua cerere
    this.dataUrl = URL.createObjectURL(new Blob([JSON.stringify(data)], { type: 'application/geo+json' }));
    this.layer = new GeoJSONLayer({
      url: this.dataUrl,
      title: 'Scorul cartierelor',
      geometryType: 'polygon',
      fields: [
        { name: 'id', type: 'integer' },
        { name: 'name', type: 'string' },
        { name: 'score', type: 'double' },
        { name: 'sample_count', type: 'integer' },
      ],
      outFields: ['*'],
      opacity: 0.8,
      renderer: scoreRenderer(),
      // Scorul e scris și ca text, ca harta să poată fi citită fără a deosebi culorile
      labelingInfo: [
        new LabelClass({
          labelExpressionInfo: {
            expression: "$feature.name + TextFormatting.NewLine + IIf(IsEmpty($feature.score), '–', Text(Round($feature.score)))",
          },
          symbol: { type: 'text', color: '#1d2430', haloColor: '#ffffff', haloSize: 1.5, font: { size: 9, weight: 'bold' } },
        }),
      ],
      popupTemplate: {
        title: '{name}',
        outFields: ['*'],
        content: (event: { graphic: Graphic }) => popupContent(event.graphic),
      },
    });
    this.view.map!.add(this.layer);
    this.view.ui.add(
      new Expand({
        view: this.view,
        content: new Legend({ view: this.view }),
        expanded: !window.matchMedia('(max-width: 768px)').matches,
        mode: 'floating',
        expandTooltip: 'Afișează legenda',
        collapseTooltip: 'Ascunde legenda',
      }),
      'top-right',
    );
    this.layer
      .when(() => this.view!.goTo(this.layer!.fullExtent!.clone().expand(1.05), { animate: false }))
      .catch(() => {
        if (!this.view?.destroyed) this.notify.error('Cartierele nu au putut fi afișate pe hartă.');
      });
  }

  /** Selectarea din clasament: centrează harta pe cartier și deschide pop-up-ul. */
  async focus(id: number): Promise<void> {
    if (!this.layer || !this.view) return;
    const query = this.layer.createQuery();
    query.where = `id = ${id}`;
    const feature = (await this.layer.queryFeatures(query)).features[0];
    if (!feature?.geometry) return;
    // pe telefon harta e deasupra listei
    this.mapEl().nativeElement.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
    await this.view.goTo(feature.geometry.extent!.clone().expand(2.5)).catch(() => undefined);
    this.view.openPopup({ features: [feature], location: feature.geometry.extent!.center }).catch(() => undefined);
  }

  // ------------------------------------------------------------------ F26: comparare

  isCompared(id: number): boolean {
    return this.comparedIds().includes(id);
  }

  toggleCompared(id: number, checked: boolean): void {
    this.comparedIds.update((ids) => {
      const rest = ids.filter((x) => x !== id);
      return checked && rest.length < MAX_COMPARED ? [...rest, id] : rest;
    });
  }

  /** Diferența față de media cartierelor, ex. „+12”. */
  protected difference(score: number): string {
    const d = score - this.summary()!.average;
    return d > 0 ? `+${d}` : d < 0 ? `−${-d}` : '0';
  }
}
