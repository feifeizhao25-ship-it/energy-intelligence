import 'dart:math' as math;

import 'package:flutter/material.dart';

/// 资源页底图状态。密钥不进这个对象。审图号只显示接口返回的原文，空则不显示号码。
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
    final raw = '${json['approval_label'] ?? ''}'.trim();
    return ResourceMapStatus(
      enabled: json['enabled'] == true,
      provider: '${json['provider'] ?? ''}',
      reason: '${json['reason'] ?? ''}',
      template: '${json['template'] ?? ''}',
      approvalLabel: raw.isEmpty ? '审图号未配置' : raw,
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

class ResourceMapFrame extends StatelessWidget {
  const ResourceMapFrame({
    super.key,
    required this.status,
    required this.lat,
    required this.lng,
    this.tileBuilder,
  });

  final ResourceMapStatus status;
  final double lat;
  final double lng;
  final ResourceTileBuilder? tileBuilder;

  @override
  Widget build(BuildContext context) {
    const width = 320.0;
    const height = 180.0;
    final tiles = resourceTileLayout(
      template: status.template,
      provider: status.provider,
      lat: lat,
      lng: lng,
      width: width,
      height: height,
    );
    return SizedBox(
      key: const Key('resourceMapFrame'),
      width: double.infinity,
      height: height,
      child: ClipRect(
        child: Stack(
          children: [
            for (final tile in tiles)
              Positioned(
                left: tile.left,
                top: tile.top,
                width: resourceMapTileSize,
                height: resourceMapTileSize,
                child: tileBuilder?.call(tile.url) ??
                    Image.network(
                      tile.url,
                      width: resourceMapTileSize,
                      height: resourceMapTileSize,
                      fit: BoxFit.cover,
                      errorBuilder: (_, _, _) => const SizedBox.shrink(),
                    ),
              ),
          ],
        ),
      ),
    );
  }
}
