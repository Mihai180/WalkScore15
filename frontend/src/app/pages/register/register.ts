import { HttpErrorResponse } from '@angular/common/http';
import { Component, inject, signal } from '@angular/core';
import { AbstractControl, FormBuilder, ReactiveFormsModule, ValidationErrors, Validators } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';

import { Auth } from '../../core/services/auth';
import { Notification } from '../../core/services/notification';

type Field = 'name' | 'email' | 'password' | 'confirm';

/** Parola: minimum 8 caractere, cel puțin o literă și o cifră (aceleași reguli ca în backend). */
export function passwordStrength(control: AbstractControl): ValidationErrors | null {
  const v = String(control.value ?? '');
  if (!v) return null;
  return /[A-Za-z]/.test(v) && /\d/.test(v) ? null : { weak: true };
}

function passwordsMatch(group: AbstractControl): ValidationErrors | null {
  const { password, confirm } = group.value as { password: string; confirm: string };
  return confirm && password !== confirm ? { mismatch: true } : null;
}

/** Formularul de înregistrare (F13). */
@Component({
  imports: [ReactiveFormsModule, RouterLink],
  selector: 'app-register',
  styleUrl: './register.css',
  templateUrl: './register.html',
})
export class Register {
  private readonly auth = inject(Auth);
  private readonly router = inject(Router);
  private readonly notify = inject(Notification);

  protected readonly submitting = signal(false);
  protected readonly serverError = signal<string | null>(null);
  protected readonly serverFieldErrors = signal<Partial<Record<Field, string>>>({});

  protected readonly form = inject(FormBuilder).nonNullable.group(
    {
      name: ['', [Validators.required, Validators.minLength(2), Validators.maxLength(100)]],
      email: ['', [Validators.required, Validators.email, Validators.maxLength(254)]],
      password: ['', [Validators.required, Validators.minLength(8), Validators.maxLength(72), passwordStrength]],
      confirm: ['', Validators.required],
    },
    { validators: passwordsMatch },
  );

  protected invalid(name: Field): boolean {
    const c = this.form.controls[name];
    const touched = c.touched || c.dirty;
    if (name === 'confirm' && touched && this.form.hasError('mismatch')) return true;
    return (c.invalid && touched) || !!this.serverFieldErrors()[name];
  }

  protected message(name: Field): string {
    const server = this.serverFieldErrors()[name];
    if (server) return server;
    const c = this.form.controls[name];
    if (c.hasError('required')) return 'Câmp obligatoriu.';
    switch (name) {
      case 'name':
        return 'Numele trebuie să aibă între 2 și 100 de caractere.';
      case 'email':
        return 'Adresa de e-mail nu este validă.';
      case 'password':
        return c.hasError('weak')
          ? 'Parola trebuie să conțină cel puțin o literă și o cifră.'
          : 'Parola trebuie să aibă între 8 și 72 de caractere.';
      case 'confirm':
        return 'Parolele nu coincid.';
    }
  }

  submit(): void {
    this.serverError.set(null);
    this.serverFieldErrors.set({});
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }
    const { name, email, password } = this.form.getRawValue();
    this.submitting.set(true);
    this.auth.register({ name: name.trim(), email, password }).subscribe({
      next: (res) => {
        this.notify.success(`Cont creat. Bine ați venit, ${res.user.name}!`);
        this.router.navigateByUrl('/harta');
      },
      error: (err: HttpErrorResponse) => {
        this.submitting.set(false);
        const body = err.error?.error;
        if (err.status === 400 || err.status === 409) {
          this.serverError.set(body?.message ?? 'Datele introduse nu sunt valide.');
          this.serverFieldErrors.set(body?.details ?? {});
        }
      },
    });
  }
}
