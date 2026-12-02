export const COOKIE_CHOICE_KEY = 'energyiq.cookie-choice';

export type CookieChoice = 'necessary' | 'optional';

export function readCookieChoice(storage: Pick<Storage, 'getItem'> | null): CookieChoice | null {
  const value = storage?.getItem(COOKIE_CHOICE_KEY);
  return value === 'necessary' || value === 'optional' ? value : null;
}

export function writeCookieChoice(storage: Pick<Storage, 'setItem'>, choice: CookieChoice): void {
  storage.setItem(COOKIE_CHOICE_KEY, choice);
}
