import 'package:flutter/material.dart';

import '../../services/api_service.dart';
import '../../theme/app_theme.dart';
import '../resource/resource_map.dart';

bool projectHasSavedLocation(double lat, double lng) {
  if (lat == 0 && lng == 0) return false;
  return lat.abs() <= 90 && lng.abs() <= 180;
}

/// 项目详情里的位置图。没有坐标就空着。底图状态来自 /api/v1/resource/map-tiles。
class ProjectLocationMap extends StatefulWidget {
  const ProjectLocationMap({super.key, required this.lat, required this.lng, this.statusLoader, this.tileBuilder});

  final double lat;
  final double lng;
  final Future<Map<String, dynamic>> Function()? statusLoader;
  final ResourceTileBuilder? tileBuilder;

  @override
  State<ProjectLocationMap> createState() => _ProjectLocationMapState();
}

class _ProjectLocationMapState extends State<ProjectLocationMap> {
  ResourceMapStatus? _status;
  String? _error;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    if (!projectHasSavedLocation(widget.lat, widget.lng)) {
      setState(() => _loading = false);
      return;
    }
    if (widget.statusLoader == null && !ApiService.hasBaseUrl) {
      if (!mounted) return;
      setState(() {
        _error = '地图配置暂时不可用';
        _loading = false;
      });
      return;
    }
    try {
      final raw = await (widget.statusLoader ?? ApiService.getMapTiles)();
      if (!mounted) return;
      setState(() {
        _status = ResourceMapStatus.fromJson(raw);
        _loading = false;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _error = '地图配置暂时不可用';
        _loading = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    if (!projectHasSavedLocation(widget.lat, widget.lng)) {
      return const Text('这个项目还没有坐标。填写经纬度后才会显示位置图。', key: Key('projectLocationEmpty'));
    }
    final status = _status;
    final notice = _error ?? (status == null || status.canDraw ? null : status.unavailableMessage);
    return Column(
      key: const Key('projectLocationMap'),
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text('位置图'),
        const SizedBox(height: 8),
        if (_loading)
          const LinearProgressIndicator()
        else if (notice != null)
          Text(notice, key: const Key('projectLocationNotice'))
        else if (status != null)
          ResourceMapFrame(
            status: status,
            lat: widget.lat,
            lng: widget.lng,
            tileBuilder: widget.tileBuilder,
          ),
        const SizedBox(height: 8),
        Text(status?.approvalLabel ?? '审图号未配置', key: const Key('projectLocationApproval'), style: TextStyle(color: context.eiMuted, fontSize: 12)),
      ],
    );
  }
}
