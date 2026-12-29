import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';

import { Favorites } from './favorites';

const HOME = { id: 'a1', name: 'Acasă', address: 'Piața Romană', lon: 26.0977, lat: 44.444, created_at: '2026-12-29T10:00:00Z' };

describe('Favorites', () => {
  let fixture: ComponentFixture<Favorites>;
  let http: HttpTestingController;
  let el: HTMLElement;

  const button = (text: string) => [...el.querySelectorAll('button')].find((b) => b.textContent?.trim() === text)!;

  beforeEach(() => {
    TestBed.configureTestingModule({
      imports: [Favorites],
      providers: [provideRouter([]), provideHttpClient(), provideHttpClientTesting()],
    });
    fixture = TestBed.createComponent(Favorites);
    http = TestBed.inject(HttpTestingController);
    el = fixture.nativeElement;
    fixture.detectChanges();
  });

  it('lists favorites with a link to the map', () => {
    http.expectOne((r) => r.url.endsWith('/favorites')).flush([HOME]);
    fixture.detectChanges();
    expect(el.textContent).toContain('Acasă');
    expect(el.querySelector('.map-link')!.getAttribute('href')).toContain('lat=44.444&lon=26.0977');
  });

  it('deletes only after confirmation', () => {
    http.expectOne((r) => r.url.endsWith('/favorites')).flush([HOME]);
    fixture.detectChanges();
    button('Șterge').click();
    fixture.detectChanges();
    http.expectNone((r) => r.method === 'DELETE');
    button('Da, șterge').click();
    http.expectOne((r) => r.method === 'DELETE' && r.url.endsWith('/favorites/a1')).flush(null);
    fixture.detectChanges();
    expect(el.textContent).toContain('Nu aveți locații salvate');
  });

  it('offers a retry when loading fails', () => {
    http.expectOne((r) => r.url.endsWith('/favorites')).flush(null, { status: 503, statusText: 'x' });
    fixture.detectChanges();
    expect(button('Reîncearcă')).toBeTruthy();
    expect(el.textContent).not.toContain('Nu aveți locații salvate');
  });
});
