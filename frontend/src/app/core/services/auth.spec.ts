import { isExpired } from './auth';

function token(payload: object): string {
  const b64 = (o: object) => btoa(JSON.stringify(o)).replace(/=+$/, '').replace(/\+/g, '-').replace(/\//g, '_');
  return `${b64({ alg: 'HS256', typ: 'JWT' })}.${b64(payload)}.semnatura`;
}

describe('isExpired', () => {
  const now = Date.UTC(2026, 11, 13, 12, 0, 0);

  it('accepts a token that expires in the future', () => {
    expect(isExpired(token({ sub: 'u1', exp: now / 1000 + 3600 }), now)).toBe(false);
  });

  it('rejects an expired token', () => {
    expect(isExpired(token({ sub: 'u1', exp: now / 1000 - 1 }), now)).toBe(true);
  });

  it('treats a malformed token as expired', () => {
    expect(isExpired('nu-e-jwt', now)).toBe(true);
  });
});
