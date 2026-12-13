import { Component, inject } from '@angular/core';

import { Notification } from '../../core/services/notification';

@Component({
  selector: 'app-notifications',
  styleUrl: './notifications.css',
  templateUrl: './notifications.html',
})
export class Notifications {
  protected readonly notifications = inject(Notification);
}
