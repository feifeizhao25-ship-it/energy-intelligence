import { projectMapPoints } from './project-points';

describe('project points', () => {
  it('drops projects without a saved coordinate', () => {
    expect(projectMapPoints([
      { id: 'a', name: 'East', lat: 39.8, lng: -98.5 },
      { id: 'b', name: 'Unset', lat: 0, lng: 0, stations: [{ id: 's1', name: 'Unit 1', latitude: 40.1, longitude: -105.2 }] },
    ])).toEqual([
      { id: 'a', label: 'East', lat: 39.8, lng: -98.5 },
      { id: 's1', label: 'Unit 1', lat: 40.1, lng: -105.2 },
    ]);
  });
});