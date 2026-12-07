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

class ResourceMapFrame extends StatefulWidget {
  const ResourceMapFrame({
    super.key,
    required this.status,
    required this.lat,
    required this.lng,
    this.tileBuilder,
    this.onPick,
    this.zoom = 6,
  });

  final ResourceMapStatus status;
  final double lat;
  final double lng;
  final ResourceTileBuilder? tileBuilder;
  final void Function(double lat, double lng)? onPick;
  final int zoom;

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
