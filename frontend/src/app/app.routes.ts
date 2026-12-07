import { Routes } from '@angular/router';

import { adminGuard } from './core/guards/admin-guard';
import { authGuard } from './core/guards/auth-guard';

export const routes: Routes = [
  { path: '', pathMatch: 'full', redirectTo: 'harta' },
  { path: 'harta', title: 'Harta - WalkScore15', loadComponent: () => import('./pages/map/map').then((m) => m.MapPage) },
  { path: 'cartiere', title: 'Cartiere - WalkScore15', loadComponent: () => import('./pages/neighborhoods/neighborhoods').then((m) => m.Neighborhoods) },
  { path: 'favorite', title: 'Favorite - WalkScore15', canActivate: [authGuard], loadComponent: () => import('./pages/favorites/favorites').then((m) => m.Favorites) },
  { path: 'istoric', title: 'Istoric - WalkScore15', canActivate: [authGuard], loadComponent: () => import('./pages/history/history').then((m) => m.HistoryPage) },
  { path: 'autentificare', title: 'Autentificare - WalkScore15', loadComponent: () => import('./pages/login/login').then((m) => m.Login) },
  { path: 'inregistrare', title: 'Înregistrare - WalkScore15', loadComponent: () => import('./pages/register/register').then((m) => m.Register) },
  { path: 'admin', title: 'Administrare - WalkScore15', canActivate: [adminGuard], loadComponent: () => import('./pages/admin/admin').then((m) => m.Admin) },
  { path: '**', title: 'Pagină inexistentă - WalkScore15', loadComponent: () => import('./pages/not-found/not-found').then((m) => m.NotFound) },
];
