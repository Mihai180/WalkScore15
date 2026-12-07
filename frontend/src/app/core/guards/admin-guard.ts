import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';

import { Auth } from '../services/auth';

export const adminGuard: CanActivateFn = () => {
  const auth = inject(Auth);
  if (auth.isAdmin()) return true;
  return inject(Router).createUrlTree([auth.isLoggedIn() ? '/harta' : '/autentificare']);
};
