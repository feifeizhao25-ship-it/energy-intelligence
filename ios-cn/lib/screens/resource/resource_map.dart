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
    this.tms = false,
  });

  final bool enabled;
  final String provider;
  final String reason;
  final String template;
  final String approvalLabel;
  final bool tms;

  static String _approvalLabel(Map<String, dynamic> json) {
    final label = '${json['approval_label'] ?? ''}'.trim();
    if (label.isNotEmpty) return label;
    final no = '${json['approval_no'] ?? json['approvalNo'] ?? ''}'.trim();
    return no.isEmpty ? '审图号未配置' : '审图号 $no';
  }

  factory ResourceMapStatus.fromJson(Map<String, dynamic> json) {
    final provider = '${json['provider'] ?? ''}';
    final scheme = '${json['scheme'] ?? ''}';
    return ResourceMapStatus(
      enabled: json['enabled'] == true,
      provider: provider,
      reason: '${json['reason'] ?? ''}',
      template: '${json['template'] ?? ''}',
      approvalLabel: _approvalLabel(json),
      tms: json['tms'] == true || scheme == 'tms' || provider == 'tencent',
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
  final lat = (math.atan(_sinh(math.pi * (1 - 2 * y / n))) * 180) / math.pi;
  return (lat: lat, lng: lng);
}

double _sinh(double value) => (math.exp(value) - math.exp(-value)) / 2;

({double lat, double lng}) resourceShift(double lat, double lng, int zoom, double dx, double dy) {
  final origin = resourceWorldToTile(lat, lng, zoom);
  return resourceTileToWorld(origin.x - dx / resourceMapTileSize, origin.y - dy / resourceMapTileSize, zoom);
}

({double x, double y}) resourceLatLngToPixel({
  required double centerLat,
  required double centerLng,
  required int zoom,
  required double width,
  required double height,
  required double lat,
  required double lng,
}) {
  final origin = resourceWorldToTile(centerLat, centerLng, zoom);
  final point = resourceWorldToTile(lat, lng, zoom);
  return (
    x: width / 2 + (point.x - origin.x) * resourceMapTileSize,
    y: height / 2 + (point.y - origin.y) * resourceMapTileSize,
  );
}

/// 腾讯 TMS：屏幕按 XYZ 铺瓦片，请求时把 y 翻到南原点。
int resourceTileRequestY(String provider, int z, int y, {bool tms = false}) {
  if (tms || provider == 'tencent') return (1 << z) - 1 - y;
  return y;
}

/// 用服务端模板拼瓦片地址。不把密钥写进地址。
String resourceTileUrl(String template, String provider, int z, int x, int y, {bool tms = false}) {
  final tileY = resourceTileRequestY(provider, z, y, tms: tms);
  final quad = provider == 'amap' || provider == 'tencent';
  final sub = ((x + tileY) % (quad ? 4 : 8) + (provider == 'amap' ? 1 : 0)).toString();
  return template
      .replaceAll('{s}', sub)
      .replaceAll('{z}', '$z')
      .replaceAll('{x}', '$x')
      .replaceAll('{y}', '$tileY')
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
  double height = 280,
  bool tms = false,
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
        url: resourceTileUrl(template, provider, zoom, wrapped, y, tms: tms),
        left: width / 2 + (x - origin.x) * resourceMapTileSize,
        top: height / 2 + (y - origin.y) * resourceMapTileSize,
      ));
    }
  }
  return tiles;
}

class ResourceLayerPoint {
  const ResourceLayerPoint({
    required this.lat,
    required this.lng,
    required this.ghiAnnual,
    required this.meanWind100m,
    required this.label,
  });

  final double lat;
  final double lng;
  final double ghiAnnual;
  final double meanWind100m;
  final String label;
}

class ResourceProjectMarker {
  const ResourceProjectMarker({required this.lat, required this.lng, required this.name});
  final double lat;
  final double lng;
  final String name;
}

class ResourceMapFrame extends StatefulWidget {
  const ResourceMapFrame({
    super.key,
    required this.status,
    required this.lat,
    required this.lng,
    this.tileBuilder,
    this.onPick,
    this.layerPoints = const [],
    this.projectMarkers = const [],
    this.resourceLayer = 'solar',
    this.ghiMin = 0,
    this.ghiMax = 1,
    this.windMin = 0,
    this.windMax = 1,
  });

  final ResourceMapStatus status;
  final double lat;
  final double lng;
  final ResourceTileBuilder? tileBuilder;
  final void Function(double lat, double lng)? onPick;
  final List<ResourceLayerPoint> layerPoints;
  final List<ResourceProjectMarker> projectMarkers;
  final String resourceLayer;
  final double ghiMin;
  final double ghiMax;
  final double windMin;
  final double windMax;

  @override
  State<ResourceMapFrame> createState() => _ResourceMapFrameState();
}

class _ResourceMapFrameState extends State<ResourceMapFrame> {
  late double _viewLat;
  late double _viewLng;
  late double _pickLat;
  late double _pickLng;
  int _zoom = 6;
  double _scaleStartZoom = 6;
  bool _moved = false;

  @override
  void initState() {
    super.initState();
    _viewLat = widget.lat;
    _viewLng = widget.lng;
    _pickLat = widget.lat;
    _pickLng = widget.lng;
  }

  @override
  void didUpdateWidget(ResourceMapFrame oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.lat != widget.lat || oldWidget.lng != widget.lng) {
      _viewLat = widget.lat;
      _viewLng = widget.lng;
      _pickLat = widget.lat;
      _pickLng = widget.lng;
    }
  }

  void _setView(double lat, double lng) {
    setState(() {
      _viewLat = lat.clamp(-85, 85);
      _viewLng = lng.clamp(-180, 180);
    });
  }

  void _pickAt(Offset local, Size size) {
    final dx = local.dx - size.width / 2;
    final dy = local.dy - size.height / 2;
    final next = resourceShift(_viewLat, _viewLng, _zoom, -dx, -dy);
    setState(() {
      _pickLat = next.lat.clamp(-85, 85);
      _pickLng = next.lng.clamp(-180, 180);
    });
    widget.onPick?.call(_pickLat, _pickLng);
  }

  Color _layerColor(double value, double min, double max) {
    final t = max <= min ? 0.5 : ((value - min) / (max - min)).clamp(0.0, 1.0);
    return Color.lerp(const Color(0xFF38BDF8), const Color(0xFFEA580C), t)!.withValues(alpha: 0.7);
  }

  @override
  Widget build(BuildContext context) {
    return LayoutBuilder(
      builder: (context, constraints) {
        final width = constraints.maxWidth.isFinite ? constraints.maxWidth : 320.0;
        const height = 280.0;
        final tiles = resourceTileLayout(
          template: widget.status.template,
          provider: widget.status.provider,
          lat: _viewLat,
          lng: _viewLng,
          zoom: _zoom,
          width: width,
          height: height,
          tms: widget.status.tms,
        );
        final marker = resourceLatLngToPixel(
          centerLat: _viewLat,
          centerLng: _viewLng,
          zoom: _zoom,
          width: width,
          height: height,
          lat: _pickLat,
          lng: _pickLng,
        );
        return SizedBox(
          key: const Key('resourceMapFrame'),
          width: double.infinity,
          height: height,
          child: ClipRect(
            child: Stack(
              children: [
                GestureDetector(
                  key: const Key('resourceMapGesture'),
                  onScaleStart: (_) {
                    _moved = false;
                    _scaleStartZoom = _zoom.toDouble();
                  },
                  onScaleUpdate: (details) {
                    if (details.pointerCount >= 2) {
                      final next = (_scaleStartZoom + math.log(details.scale) / math.ln2).round().clamp(3, 12);
                      if (next != _zoom) setState(() => _zoom = next);
                      _moved = true;
                      return;
                    }
                    if (details.focalPointDelta.distance < 0.4) return;
                    _moved = true;
                    final next = resourceShift(_viewLat, _viewLng, _zoom, details.focalPointDelta.dx, details.focalPointDelta.dy);
                    _setView(next.lat, next.lng);
                  },
                  onTapUp: (details) {
                    if (_moved) return;
                    _pickAt(details.localPosition, Size(width, height));
                  },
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
                      for (final point in widget.layerPoints)
                        _layerDot(point, width, height),
                      for (final project in widget.projectMarkers)
                        _projectDot(project, width, height),
                      Positioned(
                        left: marker.x - 8,
                        top: marker.y - 8,
                        child: const IgnorePointer(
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
      },
    );
  }

  Widget _layerDot(ResourceLayerPoint point, double width, double height) {
    final pixel = resourceLatLngToPixel(
      centerLat: _viewLat,
      centerLng: _viewLng,
      zoom: _zoom,
      width: width,
      height: height,
      lat: point.lat,
      lng: point.lng,
    );
    final wind = widget.resourceLayer == 'wind';
    final value = wind ? point.meanWind100m : point.ghiAnnual;
    final color = wind ? _layerColor(value, widget.windMin, widget.windMax) : _layerColor(value, widget.ghiMin, widget.ghiMax);
    return Positioned(
      left: pixel.x - 10,
      top: pixel.y - 10,
      child: IgnorePointer(
        child: Tooltip(
          message: point.label,
          child: Container(
            key: const Key('resourceLayerPoint'),
            width: 20,
            height: 20,
            decoration: BoxDecoration(color: color, shape: BoxShape.circle, border: Border.all(color: Colors.white)),
          ),
        ),
      ),
    );
  }

  Widget _projectDot(ResourceProjectMarker project, double width, double height) {
    final pixel = resourceLatLngToPixel(
      centerLat: _viewLat,
      centerLng: _viewLng,
      zoom: _zoom,
      width: width,
      height: height,
      lat: project.lat,
      lng: project.lng,
    );
    return Positioned(
      left: pixel.x - 5,
      top: pixel.y - 5,
      child: IgnorePointer(
        child: Tooltip(
          message: project.name,
          child: Container(
            key: const Key('resourceProjectMarker'),
            width: 10,
            height: 10,
            decoration: BoxDecoration(color: const Color(0xFF0284C7), border: Border.all(color: Colors.white)),
          ),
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
