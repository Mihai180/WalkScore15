import { HttpClient, HttpParams } from '@angular/common/http';
import { inject, Service } from '@angular/core';
import { Observable } from 'rxjs';

import { environment } from '../../../environments/environment';
import { AuthResponse, Category, Favorite, GeocodeCandidate, LoginRequest, NeighborhoodCollection, NewFavorite, PoiCollection, RegisterRequest, User } from '../models';

/** Punct unic de acces către REST API-ul Flask. */
@Service()
export class Api {
  private readonly http = inject(HttpClient);
  readonly baseUrl = environment.apiUrl;

  get<T>(path: string, params?: Record<string, string | number>): Observable<T> {
    return this.http.get<T>(`${this.baseUrl}${path}`, { params: new HttpParams({ fromObject: params ?? {} }) });
  }

  post<T>(path: string, body: unknown): Observable<T> {
    return this.http.post<T>(`${this.baseUrl}${path}`, body);
  }

  put<T>(path: string, body: unknown): Observable<T> {
    return this.http.put<T>(`${this.baseUrl}${path}`, body);
  }

  delete<T>(path: string): Observable<T> {
    return this.http.delete<T>(`${this.baseUrl}${path}`);
  }

  health() {
    return this.get<{ api: string; database: string; postgis: string | null }>('/health');
  }

  categories() {
    return this.get<Category[]>('/categories');
  }

  pois(categoryIds?: number[]) {
    return this.get<PoiCollection>('/pois', categoryIds?.length ? { category: categoryIds.join(',') } : undefined);
  }

  login(body: LoginRequest) {
    return this.post<AuthResponse>('/auth/login', body);
  }

  register(body: RegisterRequest) {
    return this.post<AuthResponse>('/auth/register', body);
  }

  me() {
    return this.get<User>('/auth/me');
  }

  geocode(address: string) {
    return this.get<GeocodeCandidate[]>('/geocode', { address });
  }

  /** Date de test, în formatul GET /api/neighborhoods; se înlocuiesc cu endpoint-ul la T16. */
  neighborhoods() {
    return this.http.get<NeighborhoodCollection>('data/neighborhoods.test.geojson');
  }

  favorites() {
    return this.get<Favorite[]>('/favorites');
  }

  addFavorite(body: NewFavorite) {
    return this.post<Favorite>('/favorites', body);
  }

  deleteFavorite(id: string) {
    return this.delete<void>(`/favorites/${id}`);
  }
}
