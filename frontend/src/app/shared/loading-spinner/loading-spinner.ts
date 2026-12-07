import { Component, input } from '@angular/core';

@Component({
  selector: 'app-loading-spinner',
  styleUrl: './loading-spinner.css',
  templateUrl: './loading-spinner.html',
})
export class LoadingSpinner {
  readonly label = input('Se încarcă...');
}
