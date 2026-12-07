import 'package:flutter/material.dart';

import '../../services/api_service.dart';
import '../../theme/app_theme.dart';
import 'resource_map.dart';

/// 资源评估页上的选点底图。瓦片状态来自 /api/v1/resource/map-tiles。
/// 没有密钥时只说明原因，不画假地图，也不把密钥写进页面。
class AssessmentMapPicker extends StatefulWidget {
  const AssessmentMapPicker({
    super.key,
    required this.latController,
    required this.lngController,
    this.statusLoader,
    this.tileBuilder,
  });

  final TextEditingController latController;
  final TextEditingController lngController;
  final Future<Map<String, dynamic>> Function()? statusLoader;
  final ResourceTileBuilder? tileBuilder;

  @override
  State<AssessmentMapPicker> createState() => _AssessmentMapPickerState();
}

class _AssessmentMapPickerState extends State<AssessmentMapPicker> {
  ResourceMapStatus? _status;
  String? _error;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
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
        _error = null;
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

  double get _lat => double.tryParse(widget.latController.text.trim()) ?? resourceMapDefaultLat;
  double get _lng => double.tryParse(widget.lngController.text.trim()) ?? resourceMapDefaultLng;

  @override
  Widget build(BuildContext context) {
    final status = _status;
    final notice = _error ?? (status == null || status.canDraw ? null : status.unavailableMessage);
    return Column(
      key: const Key('assessmentMap'),
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text('在地图上选点', style: Theme.of(context).textTheme.titleMedium),
        const SizedBox(height: 8),
        if (_loading)
          const LinearProgressIndicator()
        else if (notice != null)
          Text(notice, key: const Key('assessmentMapNotice'))
        else if (status != null)
          ResourceMapFrame(
            status: status,
            lat: _lat,
            lng: _lng,
            tileBuilder: widget.tileBuilder,
            onPick: (lat, lng) {
              widget.latController.text = lat.toStringAsFixed(4);
              widget.lngController.text = lng.toStringAsFixed(4);
              setState(() {});
            },
          ),
        const SizedBox(height: 8),
        Text(
          status?.approvalLabel ?? '审图号未配置',
          key: const Key('assessmentMapApproval'),
          style: TextStyle(color: context.eiMuted, fontSize: 12),
        ),
      ],
    );
  }
}
