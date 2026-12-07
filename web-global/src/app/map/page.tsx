'use client';

import { useState } from 'react';
import GlobalShell from '@/components/GlobalShell';
import { OsmMap } from '@/components/osm-map';

export default function MapPage() {
  const [picked, setPicked] = useState<{ lat: number; lng: number } | null>(null);
  return (
    <GlobalShell title="Map" breadcrumb={['EnergyIQ', 'Map']}>
      <p className="mb-3 text-sm" data-testid="region-shade-note">Regional boundaries are not configured. This edition does not color regions from an unverified outline.</p>
      <OsmMap onPick={setPicked} />
      <p className="mt-3 text-sm">{picked ? `Selected ${picked.lat.toFixed(4)}, ${picked.lng.toFixed(4)}` : 'Click the map to select a site.'}</p>
    </GlobalShell>
  );
}
