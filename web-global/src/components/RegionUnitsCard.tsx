'use client';

import { useEffect, useState } from 'react';
import { Card } from '@energy-intelligence/ui-web';

import {
  DEFAULT_DISPLAY_UNITS,
  LIVE_REGION,
  formatArea,
  formatSpecificYield,
  formatTemperature,
  readDisplayUnits,
  type AreaUnit,
  type TemperatureUnit,
} from '@/lib/settings/displayUnits';

const STORAGE_KEY = 'energyiq.display-units.v1';

export default function RegionUnitsCard() {
  const [temperature, setTemperature] = useState<TemperatureUnit>(DEFAULT_DISPLAY_UNITS.temperature);
  const [area, setArea] = useState<AreaUnit>(DEFAULT_DISPLAY_UNITS.area);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    try {
      const parsed = JSON.parse(window.localStorage.getItem(STORAGE_KEY) || 'null');
      const units = readDisplayUnits(parsed);
      setTemperature(units.temperature);
      setArea(units.area);
    } catch {
      // Keep the US defaults.
    }
    setReady(true);
  }, []);

  useEffect(() => {
    if (!ready) return;
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify({ temperature, area }));
  }, [ready, temperature, area]);

  return (
    <Card title="Region and units" padding="lg">
      <div className="space-y-3">
        <label className="block text-[12px] font-medium text-[var(--text-secondary)]" htmlFor="settings-region">
          Region
          <select id="settings-region" value={LIVE_REGION.id} disabled className="mt-1 h-9 w-full max-w-[280px] rounded-[var(--radius-md)] border border-[var(--border-default)] bg-[var(--bg-primary)] px-3 text-[14px]">
            <option value="US">{LIVE_REGION.label}</option>
          </select>
        </label>
        <p className="text-[12px] text-[var(--text-tertiary)]">
          Prices stay in {LIVE_REGION.currency}. Other markets are not enabled, and their incentive rules are not shown here.
        </p>
        <label className="block text-[12px] font-medium text-[var(--text-secondary)]" htmlFor="settings-temperature">
          Temperature
          <select id="settings-temperature" value={temperature} onChange={(event) => setTemperature(event.target.value === 'C' ? 'C' : 'F')} className="mt-1 h-9 w-full max-w-[280px] rounded-[var(--radius-md)] border border-[var(--border-default)] bg-[var(--bg-primary)] px-3 text-[14px]">
            <option value="F">Fahrenheit (°F)</option>
            <option value="C">Celsius (°C)</option>
          </select>
        </label>
        <label className="block text-[12px] font-medium text-[var(--text-secondary)]" htmlFor="settings-area">
          Area
          <select id="settings-area" value={area} onChange={(event) => setArea(event.target.value === 'm2' ? 'm2' : 'ft2')} className="mt-1 h-9 w-full max-w-[280px] rounded-[var(--radius-md)] border border-[var(--border-default)] bg-[var(--bg-primary)] px-3 text-[14px]">
            <option value="ft2">Square feet (ft²)</option>
            <option value="m2">Square meters (m²)</option>
          </select>
        </label>
        <p className="text-[13px] text-[var(--text-primary)]">
          Sample site: {formatTemperature(25, temperature)}, {formatArea(100, area)}, {formatSpecificYield(1500, 1.2)}.
        </p>
      </div>
    </Card>
  );
}
