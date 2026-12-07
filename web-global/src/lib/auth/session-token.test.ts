import { describe, expect, it } from 'vitest';
import { accessFromRefreshBody, refreshRequestPath, shouldRefreshRequest } from './session-token';

describe('session refresh', () => {
  it('refreshes an expired access token and ignores a failed login', () => {
    expect(shouldRefreshRequest(401, '/api/v1/users/me', true)).toBe(true);
    expect(shouldRefreshRequest(401, '/api/v1/auth/login', true)).toBe(false);
    expect(accessFromRefreshBody({ data: { access_token: 'new' } })).toBe('new');
    expect(refreshRequestPath('a b')).toContain('a%20b');
  });
});
