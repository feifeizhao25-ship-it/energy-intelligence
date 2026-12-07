import { describe, expect, it } from 'vitest';
import { OFFLINE_NOTE, offlineNote } from './offline-note';

describe('offline note', () => {
  it('says nothing is shown when the device is offline', () => {
    expect(offlineNote(false)).toBe(OFFLINE_NOTE);
    expect(OFFLINE_NOTE).not.toMatch(/[\u3400-\u9fff]|\d/);
  });

  it('stays quiet while online', () => {
    expect(offlineNote(true)).toBeNull();
  });
});
