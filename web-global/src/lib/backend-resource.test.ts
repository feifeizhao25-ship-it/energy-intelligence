import { describe, expect, it } from 'vitest';
import { resourceFromBackend, shownResource } from './backend-resource';

describe('backend resource fields', () => {
  it('reads snake_case values and leaves missing fields blank', () => {
    const solar = resourceFromBackend({ ghi: 1290.7, score: 33.8, gb_grade: 'C' });
    expect(solar.ghi).toBe(1290.7);
    expect(solar.grade).toBe('C');
    expect(shownResource(solar.meanSpeed)).toBe('—');
    const wind = resourceFromBackend({ mean_speed: 6.04, score: 31.9, gb_grade: 2 });
    expect(wind.meanSpeed).toBe(6.04);
    expect(wind.grade).toBe('2');
  });
});
