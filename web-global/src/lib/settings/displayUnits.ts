/** Display preferences for the international workspace. Prices stay in USD. */

export type TemperatureUnit = 'F' | 'C';
export type AreaUnit = 'ft2' | 'm2';

export interface DisplayUnits {
  temperature: TemperatureUnit;
  area: AreaUnit;
}

export const DEFAULT_DISPLAY_UNITS: DisplayUnits = {
  temperature: 'F',
  area: 'ft2',
};

export const LIVE_REGION = {
  id: 'US',
  label: 'United States',
  currency: 'USD',
} as const;

const FT2_PER_M2 = 10.76391041671;

export function fahrenheitFromCelsius(celsius: number): number {
  return (celsius * 9) / 5 + 32;
}

export function squareFeetFromMeters(squareMeters: number): number {
  return squareMeters * FT2_PER_M2;
}

export function formatTemperature(celsius: number, unit: TemperatureUnit): string {
  const value = unit === 'C' ? celsius : fahrenheitFromCelsius(celsius);
  const rounded = Math.round(value * 10) / 10;
  return unit === 'C' ? `${rounded} °C` : `${rounded} °F`;
}

export function formatArea(squareMeters: number, unit: AreaUnit): string {
  const value = unit === 'm2' ? squareMeters : squareFeetFromMeters(squareMeters);
  const rounded = Math.round(value * 10) / 10;
  return unit === 'm2' ? `${rounded} m²` : `${rounded} ft²`;
}

/** Specific yield. kWp of zero is not turned into a number. */
export function formatSpecificYield(kilowattHours: number, kilowattPeak: number): string {
  if (!(kilowattPeak > 0)) return 'kWh/kWp unavailable';
  const yieldPerPeak = Math.round((kilowattHours / kilowattPeak) * 10) / 10;
  return `${yieldPerPeak} kWh/kWp`;
}

export function readDisplayUnits(raw: unknown): DisplayUnits {
  const record = raw && typeof raw === 'object' ? raw as { temperature?: unknown; area?: unknown } : {};
  return {
    temperature: record.temperature === 'C' ? 'C' : 'F',
    area: record.area === 'm2' ? 'm2' : 'ft2',
  };
}
