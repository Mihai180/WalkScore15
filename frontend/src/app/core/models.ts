export type Role = 'user' | 'admin';

export interface User {
  id: string;
  name: string;
  email: string;
  role: Role;
}

export interface Category {
  id: number;
  name: string;
  weight: number;
  target_count: number;
  poi_count?: number;
}

export interface PoiProperties {
  id: number;
  name: string;
  address: string | null;
  category_id: number;
  category: string;
  source: string | null;
}

export interface PoiCollection {
  type: 'FeatureCollection';
  features: { type: 'Feature'; id: number; geometry: { type: 'Point'; coordinates: [number, number] }; properties: PoiProperties }[];
}

export interface AuthResponse {
  access_token: string;
  user: User;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface RegisterRequest extends LoginRequest {
  name: string;
}

export interface GeocodeCandidate {
  address: string;
  score: number;
  lon: number;
  lat: number;
  city: string | null;
}

export interface NewFavorite {
  name: string;
  address: string | null;
  lon: number;
  lat: number;
}

export interface Favorite extends NewFavorite {
  id: string;
  created_at: string;
}

export interface ApiError {
  error: { status: number; code: string; message: string; details?: unknown };
}
