import { describe, expect, it } from 'vitest';

import {
  LIVE_REGION,
  formatArea,
  formatSpecificYield,
  formatTemperature,
  readDisplayUnits,
} from './displayUnits';

describe('EnergyIQ display units', () => {
  it('keeps the live region on the United States and US dollars', () => {
    expect(LIVE_REGION).toEqual({ id: 'US', label: 'United States', currency: 'USD' });
  });

  it('switches temperature and area without inventing a second currency', () => {
    expect(formatTemperature(25, 'C')).toBe('25 °C');
    expect(formatTemperature(25, 'F')).toBe('77 °F');
    expect(formatArea(100, 'm2')).toBe('100 m²');
    expect(formatArea(100, 'ft2')).toBe('1076.4 ft²');
  });

  it('states specific yield as kWh per kWp and refuses a zero array', () => {
    expect(formatSpecificYield(1500, 1.2)).toBe('1250 kWh/kWp');
    expect(formatSpecificYield(1500, 0)).toBe('kWh/kWp unavailable');
  });

  it('defaults a missing preference to Fahrenheit and square feet', () => {
    expect(readDisplayUnits(null)).toEqual({ temperature: 'F', area: 'ft2' });
    expect(readDisplayUnits({ temperature: 'C', area: 'm2' })).toEqual({ temperature: 'C', area: 'm2' });
  });
});
