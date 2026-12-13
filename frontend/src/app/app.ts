import { Component } from '@angular/core';
import { RouterOutlet } from '@angular/router';

import { Navbar } from './layout/navbar/navbar';
import { Notifications } from './shared/notifications/notifications';

@Component({
  imports: [RouterOutlet, Navbar, Notifications],
  selector: 'app-root',
  styleUrl: './app.css',
  templateUrl: './app.html',
})
export class App {}
