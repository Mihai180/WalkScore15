import { HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { Router } from '@angular/router';
import { catchError, throwError } from 'rxjs';

import { Auth } from '../services/auth';
import { Notification } from '../services/notification';

/** Tratarea centralizată a erorilor HTTP (401 -> logout, 403/5xx -> mesaj). */
export const errorInterceptor: HttpInterceptorFn = (req, next) => {
  const auth = inject(Auth);
  const notify = inject(Notification);
  const router = inject(Router);

  return next(req).pipe(
    catchError((err: HttpErrorResponse) => {
      const message: string | undefined = err.error?.error?.message;
      if (err.status === 0) {
        notify.error('Serverul nu poate fi contactat.');
      } else if (err.status === 401 && auth.isLoggedIn()) {
        auth.logout();
        notify.error('Sesiunea a expirat. Autentificați-vă din nou.');
        router.navigate(['/autentificare']);
      } else if (err.status === 403) {
        notify.error(message ?? 'Acces interzis.');
      } else if (err.status >= 500) {
        notify.error(message ?? 'A apărut o eroare. Încercați din nou.');
      }
      return throwError(() => err);
    }),
  );
};
