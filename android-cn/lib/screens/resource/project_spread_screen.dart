import 'package:flutter/material.dart';

import '../../services/api_service.dart';
import 'resource_map.dart';

/// 只把已保存经纬度的项目画在底图上。没有坐标就空着，不造电站。
class ProjectSpreadScreen extends StatefulWidget {
  const ProjectSpreadScreen({super.key, this.loader, this.statusLoader, this.tileBuilder});

  final Future<List<Map<String, dynamic>>> Function()? loader;
  final Future<Map<String, dynamic>> Function()? statusLoader;
  final ResourceTileBuilder? tileBuilder;

  @override
  State<ProjectSpreadScreen> createState() => _ProjectSpreadScreenState();
}

class _ProjectSpreadScreenState extends State<ProjectSpreadScreen> {
  ResourceMapStatus? _status;
  List<MapPoint> _points = const [];
  String? _note;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final raw = await (widget.statusLoader ?? ApiService.getMapTiles)();
      final rows = await (widget.loader ?? ApiService.getProjects)();
      if (!mounted) return;
      final points = projectMapPoints(rows);
      setState(() {
        _status = ResourceMapStatus.fromJson(raw);
        _points = points;
        _note = points.isEmpty ? '还没有带坐标的项目。填写经纬度后才会出现在这张图上。' : null;
        _loading = false;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _note = '项目分布暂时不可用';
        _loading = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final status = _status;
    return Scaffold(
      appBar: AppBar(title: const Text('项目分布')),
      body: Padding(
        padding: const EdgeInsets.all(16),
        child: _loading
            ? const Center(child: CircularProgressIndicator())
            : Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  if (_note != null) Text(_note!, key: const Key('projectSpreadNote')),
                  if (status != null && status.canDraw && _points.isNotEmpty) ...[
                    const SizedBox(height: 12),
                    ResourceMapFrame(
                      status: status,
                      lat: _points.first.lat,
                      lng: _points.first.lng,
                      points: _points,
                      tileBuilder: widget.tileBuilder,
                    ),
                    const SizedBox(height: 8),
                    Text('${_points.length} 个已保存位置', key: const Key('projectSpreadCount')),
                  ],
                ],
              ),
      ),
    );
  }
}
