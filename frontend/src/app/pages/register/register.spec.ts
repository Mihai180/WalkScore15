import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { provideRouter } from '@angular/router';
import { FormControl } from '@angular/forms';

import { passwordStrength, Register } from './register';

describe('Register', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [Register],
      providers: [provideRouter([]), provideHttpClient()],
    }).compileComponents();
  });

  it('requires a letter and a digit in the password', () => {
    expect(passwordStrength(new FormControl('parola123'))).toBeNull();
    expect(passwordStrength(new FormControl('faracifre'))).toEqual({ weak: true });
    expect(passwordStrength(new FormControl('12345678'))).toEqual({ weak: true });
  });

  it('shows validation messages instead of submitting an empty form', () => {
    const fixture = TestBed.createComponent(Register);
    fixture.detectChanges();
    const el = fixture.nativeElement as HTMLElement;
    el.querySelector('form')!.dispatchEvent(new Event('submit'));
    fixture.detectChanges();
    expect(el.querySelectorAll('.field-error').length).toBe(4);
  });
});
