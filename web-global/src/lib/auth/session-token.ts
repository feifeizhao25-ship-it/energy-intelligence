export const ACCESS_KEY = 'auth_token';
export const REFRESH_KEY = 'refresh_token';

export function shouldRefreshRequest(status: number, endpoint: string, hadAccess: boolean): boolean {
  return status === 401 && hadAccess && !endpoint.includes('/auth/');
}

export function refreshRequestPath(refresh: string): string {
  return `/api/v1/auth/refresh?refresh_token=${encodeURIComponent(refresh)}`;
}

export function accessFromRefreshBody(body: unknown): string | null {
  if (!body || typeof body !== 'object') return null;
  const data = (body as { data?: { access_token?: unknown } }).data;
  return typeof data?.access_token === 'string' ? data.access_token : null;
}
