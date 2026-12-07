import 'package:flutter/material.dart';
import '../../services/api_service.dart';
import '../../theme/app_theme.dart';
import '../../widgets/photo_widgets.dart';
import 'compare_screen.dart';
import 'project_spread_screen.dart';
import 'resource_map.dart';
import 'solar_resource_screen.dart';
import 'wind_resource_screen.dart';

class ResourceScreen extends StatefulWidget {
  const ResourceScreen({super.key, this.mapStatusLoader, this.tileBuilder});

  /// 测试注入底图状态。正式界面走接口。
  final Future<Map<String, dynamic>> Function()? mapStatusLoader;
  final ResourceTileBuilder? tileBuilder;

  @override
  State<ResourceScreen> createState() => _ResourceScreenState();
}

class _ResourceScreenState extends State<ResourceScreen> {
  final _latController = TextEditingController();
  final _lngController = TextEditingController();
  ResourceMapStatus? _status;
  String? _loadError;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _loadMap();
  }

  @override
  void dispose() {
    _latController.dispose();
    _lngController.dispose();
    super.dispose();
  }

  Future<void> _loadMap() async {
    if (widget.mapStatusLoader == null && !ApiService.hasBaseUrl) {
      if (!mounted) return;
      setState(() {
        _loadError = '地图配置暂时不可用';
        _loading = false;
      });
      return;
    }
    try {
      final raw = await (widget.mapStatusLoader ?? ApiService.getMapTiles)();
      if (!mounted) return;
      setState(() {
        _status = ResourceMapStatus.fromJson(raw);
        _loadError = null;
        _loading = false;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _loadError = '地图配置暂时不可用';
        _loading = false;
      });
    }
  }

  double get _lat => double.tryParse(_latController.text.trim()) ?? resourceMapDefaultLat;
  double get _lng => double.tryParse(_lngController.text.trim()) ?? resourceMapDefaultLng;

  @override
  Widget build(BuildContext context) {
    final status = _status;
    return Scaffold(
      appBar: AppBar(title: const Text('资源评估')),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('新能源资源潜力评估', style: Theme.of(context).textTheme.headlineSmall),
            const SizedBox(height: 8),
            Text(
              '通过精准的资源评估为项目开发提供科学依据',
              style: TextStyle(color: context.eiMuted, fontSize: 14, height: 1.5),
            ),
            const SizedBox(height: 16),
            _mapCard(context, status),
            const SizedBox(height: 24),
            _buildResourceCard(
              context,
              asset: 'assets/images/en_res_solar.webp',
              title: '光伏资源',
              subtitle: '太阳辐照评估与预测',
              icon: Icons.wb_sunny,
              onTap: () {
                Navigator.of(context).push(
                  MaterialPageRoute(builder: (_) => const SolarResourceScreen()),
                );
              },
            ),
            const SizedBox(height: 16),
            _buildResourceCard(
              context,
              asset: 'assets/images/en_res_wind.webp',
              title: '风资源',
              subtitle: '风速与风能密度评估',
              icon: Icons.cloud,
              onTap: () {
                Navigator.of(context).push(
                  MaterialPageRoute(builder: (_) => const WindResourceScreen()),
                );
              },
            ),
            const SizedBox(height: 16),
            _buildResourceCard(
              context,
              asset: 'assets/images/en_res_compare.webp',
              title: '多站址对比',
              subtitle: '最多10个站址横向评估',
              icon: Icons.compare_arrows,
              onTap: () {
                Navigator.of(context).push(
                  MaterialPageRoute(builder: (_) => const CompareScreen()),
                );
              },
            ),
          ],
        ),
      ),
    );
  }

  Widget _mapCard(BuildContext context, ResourceMapStatus? status) {
    final notice = _loadError ?? (status == null || status.canDraw ? null : status.unavailableMessage);
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('地图', style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: 12),
            TextField(
              key: const Key('resourceLat'),
              controller: _latController,
              decoration: const InputDecoration(
                labelText: '纬度',
                prefixIcon: Icon(Icons.location_on),
              ),
              keyboardType: const TextInputType.numberWithOptions(decimal: true, signed: true),
              onChanged: (_) => setState(() {}),
            ),
            const SizedBox(height: 12),
            TextField(
              key: const Key('resourceLng'),
              controller: _lngController,
              decoration: const InputDecoration(
                labelText: '经度',
                prefixIcon: Icon(Icons.location_on),
              ),
              keyboardType: const TextInputType.numberWithOptions(decimal: true, signed: true),
              onChanged: (_) => setState(() {}),
            ),
            const SizedBox(height: 12),
            if (_loading)
              const Padding(
                padding: EdgeInsets.symmetric(vertical: 8),
                child: LinearProgressIndicator(),
              )
            else if (notice != null)
              Text(notice, key: const Key('resourceMapNotice'))
            else if (status != null && status.canDraw)
              ResourceMapFrame(
                status: status,
                lat: _lat,
                lng: _lng,
                tileBuilder: widget.tileBuilder,
                onPick: (lat, lng) {
                  _latController.text = lat.toStringAsFixed(4);
                  _lngController.text = lng.toStringAsFixed(4);
                  setState(() {});
                },
              ),
            const SizedBox(height: 8),
            Align(
              alignment: Alignment.centerLeft,
              child: TextButton.icon(
                key: const Key('openProjectSpread'),
                onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const ProjectSpreadScreen())),
                icon: const Icon(Icons.scatter_plot_outlined),
                label: const Text('项目分布'),
              ),
            ),
            Text(
              status?.approvalLabel ?? '审图号未配置',
              key: const Key('resourceMapApproval'),
              style: TextStyle(color: context.eiMuted, fontSize: 12),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildResourceCard(
    BuildContext context, {
    required String asset,
    required String title,
    required String subtitle,
    required IconData icon,
    required VoidCallback onTap,
  }) {
    return EnPhotoCard(asset: asset, title: title, subtitle: subtitle, icon: icon, onTap: onTap);
  }
}
