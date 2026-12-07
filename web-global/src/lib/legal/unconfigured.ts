export const LEGAL_CONFIGURED = false;
export const COOKIE_LEGAL_BANNER_ENABLED = false;

export const LEGAL_PAGES = {
  privacy: {
    path: '/privacy',
    title: 'Privacy',
    body: 'A privacy policy is not configured. This page does not state one.',
  },
  terms: {
    path: '/terms',
    title: 'Terms',
    body: 'Terms of use are not configured. This page does not state them.',
  },
  cookies: {
    path: '/cookies',
    title: 'Cookies',
    body: 'Cookie legal text is not configured. The choice bar is only a browser preference.',
  },
} as const;
