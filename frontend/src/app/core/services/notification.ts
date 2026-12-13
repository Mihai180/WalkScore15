import { Service, signal } from '@angular/core';

export type NotificationKind = 'success' | 'error' | 'info';

export interface AppNotification {
  id: number;
  kind: NotificationKind;
  message: string;
}

/** Mesaje de confirmare / eroare afișate global (F17). */
@Service()
export class Notification {
  private nextId = 1;
  readonly items = signal<AppNotification[]>([]);

  show(message: string, kind: NotificationKind = 'info', timeoutMs = 4000): void {
    const id = this.nextId++;
    this.items.update((list) => [...list, { id, kind, message }]);
    setTimeout(() => this.dismiss(id), timeoutMs);
  }

  success(message: string) { this.show(message, 'success'); }
  error(message: string) { this.show(message, 'error', 6000); }

  dismiss(id: number): void {
    this.items.update((list) => list.filter((n) => n.id !== id));
  }
}
