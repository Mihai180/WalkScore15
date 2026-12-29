import { DatePipe } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
import { Component, inject, OnInit, signal } from '@angular/core';
import { RouterLink } from '@angular/router';

import { Favorite } from '../../core/models';
import { Api } from '../../core/services/api';
import { Notification } from '../../core/services/notification';
import { LoadingSpinner } from '../../shared/loading-spinner/loading-spinner';

/** Locațiile favorite ale utilizatorului: listă, deschidere pe hartă, ștergere (F28). */
@Component({
  imports: [DatePipe, LoadingSpinner, RouterLink],
  selector: 'app-favorites',
  styleUrl: './favorites.css',
  templateUrl: './favorites.html',
})
export class Favorites implements OnInit {
  private readonly api = inject(Api);
  private readonly notify = inject(Notification);

  protected readonly loading = signal(true);
  protected readonly failed = signal(false);
  protected readonly favorites = signal<Favorite[]>([]);
  /** Favoritul pentru care se cere confirmarea ștergerii. */
  protected readonly confirming = signal<string | null>(null);
  protected readonly deleting = signal(false);

  ngOnInit(): void {
    this.load();
  }

  load(): void {
    this.loading.set(true);
    this.failed.set(false);
    this.api.favorites().subscribe({
      next: (list) => {
        this.favorites.set(list);
        this.loading.set(false);
      },
      error: () => {
        this.failed.set(true);
        this.loading.set(false);
      },
    });
  }

  remove(favorite: Favorite): void {
    this.deleting.set(true);
    this.api.deleteFavorite(favorite.id).subscribe({
      next: () => {
        this.drop(favorite.id);
        this.notify.success(`„${favorite.name}” a fost ștearsă din favorite.`);
      },
      error: (err: HttpErrorResponse) => {
        // 404: ștearsă deja (ex. din alt tab)
        if (err.status === 404) this.drop(favorite.id);
        else this.deleting.set(false);
      },
    });
  }

  private drop(id: string): void {
    this.favorites.update((list) => list.filter((f) => f.id !== id));
    this.confirming.set(null);
    this.deleting.set(false);
  }
}
