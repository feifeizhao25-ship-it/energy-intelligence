import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../../services/api_service.dart';

/// EnergyIQ basemap. The provider and tile template are configuration, defaulting to OpenStreetMap.
const globalMapProvider = String.fromEnvironment('MAP_PROVIDER', defaultValue: 'openstreetmap');
const globalMapTileTemplate = String.fromEnvironment(
  'MAP_TILE_URL',
  defaultValue: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
);

const globalMapTileSize = 256.0;

({double x, double y}) globalWorldToTile(double lat, double lng, int zoom) {
  final n = math.pow(2, zoom).toDouble();
  final x = ((lng + 180) / 360) * n;
  final latRad = lat * math.pi / 180;
  final y = (1 - math.log(math.tan(latRad) + 1 / math.cos(latRad)) / math.pi) / 2 * n;
  return (x: x, y: y);
}

({double lat, double lng}) globalTileToWorld(double x, double y, int zoom) {
  final n = math.pow(2, zoom).toDouble();
  final lng = x / n * 360 - 180;
  final merc = math.pi * (1 - 2 * y / n);
  final lat = math.atan((math.exp(merc) - math.exp(-merc)) / 2) * 180 / math.pi;
  return (lat: lat, lng: lng);
}

({double lat, double lng}) globalMapShift(double lat, double lng, int zoom, double dx, double dy) {
  final origin = globalWorldToTile(lat, lng, zoom);
  return globalTileToWorld(origin.x - dx / globalMapTileSize, origin.y - dy / globalMapTileSize, zoom);
}

String globalTileUrl(int z, int x, int y) {
  return globalMapTileTemplate.replaceAll('{z}', '$z').replaceAll('{x}', '$x').replaceAll('{y}', '$y');
}

class MapPoint {
  const MapPoint({required this.id, required this.label, required this.lat, required this.lng});
  final String id;
  final String label;
  final double lat;
  final double lng;
}

MapPoint? _mapPointOf(Map<dynamic, dynamic> row, String fallbackId, String fallbackLabel) {
  final lat = row['lat'] ?? row['latitude'];
  final lng = row['lng'] ?? row['longitude'];
  if (lat is! num || lng is! num) return null;
  if (lat == 0 && lng == 0) return null;
  if (lat.abs() > 90 || lng.abs() > 180) return null;
  final label = '${row['name'] ?? ''}'.trim();
  return MapPoint(
    id: '${row['id'] ?? fallbackId}',
    label: label.isEmpty ? fallbackLabel : label,
    lat: lat.toDouble(),
    lng: lng.toDouble(),
  );
}

List<MapPoint> projectMapPoints(List<Map<String, dynamic>> rows) {
  final points = <MapPoint>[];
  for (final row in rows) {
    final project = _mapPointOf(row, '${points.length}', 'Untitled project');
    if (project != null) points.add(project);
    final stations = row['stations'];
    if (stations is! List) continue;
    for (final station in stations) {
      if (station is! Map) continue;
      final point = _mapPointOf(station, 'station-${points.length}', 'Untitled station');
      if (point != null) points.add(point);
    }
  }
  return points;
}

class InteractiveMap extends StatefulWidget {
  const InteractiveMap({super.key, this.onPick, this.tileBuilder, this.points = const []});

  final void Function(double lat, double lng)? onPick;
  final Widget Function(String url)? tileBuilder;
  final List<MapPoint> points;

  @override
  State<InteractiveMap> createState() => _InteractiveMapState();
}

class _InteractiveMapState extends State<InteractiveMap> {
  static const _width = 360.0;
  static const _height = 240.0;
  double _lat = 39.8;
  double _lng = -98.5;
  int _zoom = 4;

  void _move(double lat, double lng) {
    setState(() {
      _lat = lat.clamp(-85, 85);
      _lng = lng.clamp(-180, 180);
    });
    widget.onPick?.call(_lat, _lng);
  }

  @override
  Widget build(BuildContext context) {
    final origin = globalWorldToTile(_lat, _lng, _zoom);
    final n = 1 << _zoom;
    final minX = (origin.x - _width / 2 / globalMapTileSize).floor();
    final maxX = (origin.x + _width / 2 / globalMapTileSize).floor();
    final minY = (origin.y - _height / 2 / globalMapTileSize).floor();
    final maxY = (origin.y + _height / 2 / globalMapTileSize).floor();
    final tiles = <({String url, double left, double top})>[];
    for (var y = minY; y <= maxY; y++) {
      if (y < 0 || y >= n) continue;
      for (var x = minX; x <= maxX; x++) {
        final wrapped = ((x % n) + n) % n;
        tiles.add((
          url: globalTileUrl(_zoom, wrapped, y),
          left: _width / 2 + (x - origin.x) * globalMapTileSize,
          top: _height / 2 + (y - origin.y) * globalMapTileSize,
        ));
      }
    }
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text('Basemap: $globalMapProvider'),
        const SizedBox(height: 8),
        SizedBox(
          key: const Key('interactiveMap'),
          width: double.infinity,
          height: _height,
          child: ClipRect(
            child: GestureDetector(
              key: const Key('interactiveMapGesture'),
              onPanUpdate: (details) {
                final next = globalMapShift(_lat, _lng, _zoom, details.delta.dx, details.delta.dy);
                _move(next.lat, next.lng);
              },
              onTapUp: (details) {
                final dx = details.localPosition.dx - _width / 2;
                final dy = details.localPosition.dy - _height / 2;
                final next = globalMapShift(_lat, _lng, _zoom, -dx, -dy);
                _move(next.lat, next.lng);
              },
              child: Stack(
                children: [
                  for (final tile in tiles)
                    Positioned(
                      left: tile.left,
                      top: tile.top,
                      width: globalMapTileSize,
                      height: globalMapTileSize,
                      child: widget.tileBuilder?.call(tile.url) ??
                          Image.network(
                            tile.url,
                            width: globalMapTileSize,
                            height: globalMapTileSize,
                            fit: BoxFit.cover,
                            errorBuilder: (_, _, _) => const ColoredBox(color: Color(0xFFE2E8F0)),
                          ),
                    ),
                  const Positioned(left: _width / 2 - 8, top: _height / 2 - 16, child: Icon(Icons.location_on, color: Color(0xFFE11D48))),
                  for (final point in widget.points)
                    Positioned(
                      left: _width / 2 + (globalWorldToTile(point.lat, point.lng, _zoom).x - origin.x) * globalMapTileSize - 6,
                      top: _height / 2 + (globalWorldToTile(point.lat, point.lng, _zoom).y - origin.y) * globalMapTileSize - 6,
                      child: Container(
                        key: Key('projectPoint-${point.id}'),
                        width: 12,
                        height: 12,
                        decoration: BoxDecoration(color: const Color(0xFF0F766E), shape: BoxShape.circle, border: Border.all(color: Colors.white, width: 2)),
                      ),
                    ),
                ],
              ),
            ),
          ),
        ),
        Text('${_lat.toStringAsFixed(4)}, ${_lng.toStringAsFixed(4)}', key: const Key('mapCoordinates')),
      ],
    );
  }
}

class ProjectMapScreen extends StatefulWidget {
  const ProjectMapScreen({super.key, this.loader, this.tileBuilder});

  final Future<List<Map<String, dynamic>>> Function()? loader;
  final Widget Function(String url)? tileBuilder;

  @override
  State<ProjectMapScreen> createState() => _ProjectMapScreenState();
}

class _ProjectMapScreenState extends State<ProjectMapScreen> {
  List<MapPoint> _points = const [];
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final rows = await (widget.loader ?? ApiService.getProjects)();
      if (!mounted) return;
      setState(() {
        _points = projectMapPoints(rows);
        _loading = false;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    if (_loading) {
      return const Scaffold(body: Center(child: CircularProgressIndicator()));
    }
    return MapScreen(points: _points, tileBuilder: widget.tileBuilder);
  }
}

class MapScreen extends StatelessWidget {
  const MapScreen({super.key, this.tileBuilder, this.points = const []});
  final Widget Function(String url)? tileBuilder;
  final List<MapPoint> points;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Map')),
      body: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              points.isEmpty ? 'No saved project coordinates yet.' : '${points.length} saved locations',
              key: const Key('projectSpreadNote'),
            ),
            const SizedBox(height: 8),
            InteractiveMap(
              tileBuilder: tileBuilder,
              points: points,
            ),
          ],
        ),
      ),
    );
  }
}
