'use client';

import { useEffect, useState } from 'react';
import GlobalShell from '@/components/GlobalShell';
import { OsmMap } from '@/components/osm-map';
import { projectMapPoints, type ProjectPoint } from '@/lib/project-points';

export default function MapPage() {
  const [picked, setPicked] = useState<{ lat: number; lng: number } | null>(null);
  const [markers, setMarkers] = useState<ProjectPoint[]>([]);
  useEffect(() => {
    let cancelled = false;
    fetch('/api/v1/projects')
      .then((response) => (response.ok ? response.json() : { data: [] }))
      .then((body) => {
        if (!cancelled) setMarkers(projectMapPoints(Array.isArray(body?.data) ? body.data : []));
      })
      .catch(() => {
        if (!cancelled) setMarkers([]);
      });
    return () => { cancelled = true; };
  }, []);
  return (
    <GlobalShell title="Map" breadcrumb={['EnergyIQ', 'Map']}>
      <p className="mb-3 text-sm" data-testid="project-spread-count">
        {markers.length > 0 ? `${markers.length} saved locations` : 'No saved project coordinates yet.'}
      </p>
      <OsmMap onPick={setPicked} markers={markers} />
      <p className="mt-3 text-sm">{picked ? `Selected ${picked.lat.toFixed(4)}, ${picked.lng.toFixed(4)}` : 'Click the map to select a site.'}</p>
    </GlobalShell>
  );
}
