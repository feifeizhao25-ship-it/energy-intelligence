import 'dart:math' as math;

import 'package:flutter/material.dart';

/// 资源页底图状态。密钥不进这个对象。
class ResourceMapStatus {
  const ResourceMapStatus({
    required this.enabled,
    required this.provider,
    required this.reason,
    required this.template,
    required this.approvalLabel,
  });

  final bool enabled;
  final String provider;
  final String reason;
  final String template;
  final String approvalLabel;

  factory ResourceMapStatus.fromJson(Map<String, dynamic> json) {
    return ResourceMapStatus(
      enabled: json['enabled'] == true,
      provider: '${json['provider'] ?? ''}',
      reason: '${json['reason'] ?? ''}',
      template: '${json['template'] ?? ''}',
      approvalLabel: '${json['approval_label'] ?? '审图号未配置'}',
    );
  }

  String get unavailableMessage {
    if (reason == 'key-unset') return '地图未配置密钥，暂不显示底图';
    if (reason == 'osm-blocked') return '未使用开放街道图，底图已关闭';
    if (reason == 'not-cn') return '当前版本不显示国内底图';
    return '地图暂时不可用';
  }

  bool get canDraw => enabled && template.isNotEmpty;
}

const resourceMapTileSize = 256.0;
const resourceMapDefaultLat = 35.0;
const resourceMapDefaultLng = 105.0;

({double x, double y}) resourceWorldToTile(double lat, double lng, int zoom) {
  final n = math.pow(2, zoom).toDouble();
  final x = ((lng + 180) / 360) * n;
  final latRad = lat * math.pi / 180;
  final y = (1 - math.log(math.tan(latRad) + 1 / math.cos(latRad)) / math.pi) / 2 * n;
  return (x: x, y: y);
}

({double lat, double lng}) resourceTileToWorld(double x, double y, int zoom) {
  final n = math.pow(2, zoom).toDouble();
  final lng = x / n * 360 - 180;
  final merc = math.pi * (1 - 2 * y / n);
  final lat = math.atan((math.exp(merc) - math.exp(-merc)) / 2) * 180 / math.pi;
  return (lat: lat, lng: lng);
}

({double lat, double lng}) resourceShift(double lat, double lng, int zoom, double dx, double dy) {
  final origin = resourceWorldToTile(lat, lng, zoom);
  return resourceTileToWorld(origin.x - dx / resourceMapTileSize, origin.y - dy / resourceMapTileSize, zoom);
}

/// 用服务端模板拼瓦片地址。不把密钥写进地址。
String resourceTileUrl(String template, String provider, int z, int x, int y) {
  final quad = provider == 'amap' || provider == 'tencent';
  final sub = ((x + y) % (quad ? 4 : 8) + (provider == 'amap' ? 1 : 0)).toString();
  return template
      .replaceAll('{s}', sub)
      .replaceAll('{z}', '$z')
      .replaceAll('{x}', '$x')
      .replaceAll('{y}', '$y')
      .replaceAll('{key}', '');
}

typedef ResourceTileBuilder = Widget Function(String url);

List<({String url, double left, double top})> resourceTileLayout({
  required String template,
  required String provider,
  required double lat,
  required double lng,
  int zoom = 6,
  double width = 320,
  double height = 180,
}) {
  final origin = resourceWorldToTile(lat, lng, zoom);
  final n = 1 << zoom;
  final minX = (origin.x - width / 2 / resourceMapTileSize).floor();
  final maxX = (origin.x + width / 2 / resourceMapTileSize).floor();
  final minY = (origin.y - height / 2 / resourceMapTileSize).floor();
  final maxY = (origin.y + height / 2 / resourceMapTileSize).floor();
  final tiles = <({String url, double left, double top})>[];
  for (var y = minY; y <= maxY; y++) {
    if (y < 0 || y >= n) continue;
    for (var x = minX; x <= maxX; x++) {
      final wrapped = ((x % n) + n) % n;
      tiles.add((
        url: resourceTileUrl(template, provider, zoom, wrapped, y),
        left: width / 2 + (x - origin.x) * resourceMapTileSize,
        top: height / 2 + (y - origin.y) * resourceMapTileSize,
      ));
    }
  }
  return tiles;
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

/// 0,0 视为没填坐标，不在图上造一个点。项目和其电站分开标。
List<MapPoint> projectMapPoints(List<Map<String, dynamic>> rows) {
  final points = <MapPoint>[];
  for (final row in rows) {
    final project = _mapPointOf(row, '${points.length}', '未命名项目');
    if (project != null) points.add(project);
    final stations = row['stations'];
    if (stations is! List) continue;
    for (final station in stations) {
      if (station is! Map) continue;
      final point = _mapPointOf(station, 'station-${points.length}', '未命名电站');
      if (point != null) points.add(point);
    }
  }
  return points;
}

({double left, double top}) resourceMarkerOffset({
  required double centerLat,
  required double centerLng,
  required double lat,
  required double lng,
  required int zoom,
  required double width,
  required double height,
}) {
  final origin = resourceWorldToTile(centerLat, centerLng, zoom);
  final point = resourceWorldToTile(lat, lng, zoom);
  return (
    left: width / 2 + (point.x - origin.x) * resourceMapTileSize,
    top: height / 2 + (point.y - origin.y) * resourceMapTileSize,
  );
}

class ResourceMapFrame extends StatefulWidget {
  const ResourceMapFrame({
    super.key,
    required this.status,
    required this.lat,
    required this.lng,
    this.tileBuilder,
    this.onPick,
    this.zoom = 6,
    this.points = const [],
  });

  final ResourceMapStatus status;
  final double lat;
  final double lng;
  final ResourceTileBuilder? tileBuilder;
  final void Function(double lat, double lng)? onPick;
  final int zoom;
  final List<MapPoint> points;

  @override
  State<ResourceMapFrame> createState() => _ResourceMapFrameState();
}

class _ResourceMapFrameState extends State<ResourceMapFrame> {
  static const _width = 320.0;
  static const _height = 220.0;
  late double _lat;
  late double _lng;
  late int _zoom;

  @override
  void initState() {
    super.initState();
    _lat = widget.lat;
    _lng = widget.lng;
    _zoom = widget.zoom;
  }

  @override
  void didUpdateWidget(ResourceMapFrame oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.lat != widget.lat || oldWidget.lng != widget.lng) {
      _lat = widget.lat;
      _lng = widget.lng;
    }
  }

  void _moveTo(double lat, double lng) {
    setState(() {
      _lat = lat.clamp(-85, 85);
      _lng = lng.clamp(-180, 180);
    });
    widget.onPick?.call(_lat, _lng);
  }

  void _panBy(double dx, double dy) {
    final next = resourceShift(_lat, _lng, _zoom, dx, dy);
    _moveTo(next.lat, next.lng);
  }

  void _pickAt(Offset local) {
    final dx = local.dx - _width / 2;
    final dy = local.dy - _height / 2;
    final next = resourceShift(_lat, _lng, _zoom, -dx, -dy);
    _moveTo(next.lat, next.lng);
  }

  @override
  Widget build(BuildContext context) {
    final tiles = resourceTileLayout(
      template: widget.status.template,
      provider: widget.status.provider,
      lat: _lat,
      lng: _lng,
      zoom: _zoom,
      width: _width,
      height: _height,
    );
    return SizedBox(
      key: const Key('resourceMapFrame'),
      width: double.infinity,
      height: _height,
      child: ClipRect(
        child: Stack(
          children: [
            GestureDetector(
                key: const Key('resourceMapGesture'),
                onPanUpdate: (details) => _panBy(details.delta.dx, details.delta.dy),
                onTapUp: (details) => _pickAt(details.localPosition),
                child: Stack(
                  children: [
                    for (final tile in tiles)
                      Positioned(
                        left: tile.left,
                        top: tile.top,
                        width: resourceMapTileSize,
                        height: resourceMapTileSize,
                        child: widget.tileBuilder?.call(tile.url) ??
                            Image.network(
                              tile.url,
                              width: resourceMapTileSize,
                              height: resourceMapTileSize,
                              fit: BoxFit.cover,
                              errorBuilder: (_, _, _) => const ColoredBox(color: Color(0xFFE2E8F0)),
                            ),
                      ),
                    const Positioned(
                      left: _width / 2 - 6,
                      top: _height / 2 - 6,
                      child: IgnorePointer(
                        child: Icon(Icons.location_on, key: Key('resourceMapMarker'), color: Color(0xFFE11D48)),
                      ),
                    ),
                    for (final point in widget.points)
                      _pointMarker(point),
                  ],
                ),
            ),
            Positioned(
              right: 8,
              top: 8,
              child: Column(
                children: [
                  _zoomButton(Icons.add, '放大', () => setState(() => _zoom = math.min(12, _zoom + 1))),
                  const SizedBox(height: 6),
                  _zoomButton(Icons.remove, '缩小', () => setState(() => _zoom = math.max(3, _zoom - 1))),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _pointMarker(MapPoint point) {
    final spot = resourceMarkerOffset(
      centerLat: _lat,
      centerLng: _lng,
      lat: point.lat,
      lng: point.lng,
      zoom: _zoom,
      width: _width,
      height: _height,
    );
    return Positioned(
      left: spot.left - 6,
      top: spot.top - 6,
      child: Tooltip(
        message: point.label,
        child: Container(
          key: Key('projectPoint-${point.id}'),
          width: 12,
          height: 12,
          decoration: BoxDecoration(color: const Color(0xFF0F766E), shape: BoxShape.circle, border: Border.all(color: Colors.white, width: 2)),
        ),
      ),
    );
  }

  Widget _zoomButton(IconData icon, String tip, VoidCallback onPressed) {
    return Material(
      color: Colors.white,
      elevation: 1,
      child: IconButton(
        tooltip: tip,
        iconSize: 18,
        constraints: const BoxConstraints(minWidth: 36, minHeight: 36),
        onPressed: onPressed,
        icon: Icon(icon),
      ),
    );
  }
}
