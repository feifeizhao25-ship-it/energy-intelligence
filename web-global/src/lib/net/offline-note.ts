export const OFFLINE_NOTE = 'You are offline. No saved price or project is shown from this device.';

export function offlineNote(online: boolean): string | null {
  return online ? null : OFFLINE_NOTE;
}
