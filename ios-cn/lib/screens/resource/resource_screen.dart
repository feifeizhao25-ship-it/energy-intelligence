import 'package:flutter/material.dart';
import '../../services/api_service.dart';
import '../../theme/app_theme.dart';
import '../../widgets/photo_widgets.dart';
import 'compare_screen.dart';
import 'resource_map.dart';
import 'site_assessment_panel.dart';
import 'solar_resource_screen.dart';
import 'wind_resource_screen.dart';

class ResourceScreen extends StatefulWidget {
  const ResourceScreen({
    super.key,
    this.mapStatusLoader,
    this.tileBuilder,
    this.assessor,
    this.geocoder,
    this.layersLoader,
    this.projectsLoader,
  });

  final Future<Map<String, dynamic>> Function()? mapStatusLoader;
  final ResourceTileBuilder? tileBuilder;
  final Future<Map<String, dynamic>> Function(double lat, double lng)? assessor;
  final Future<Map<String, dynamic>> Function(String address)? geocoder;
  final Future<Map<String, dynamic>> Function()? layersLoader;
  final Future<List<Map<String, dynamic>>> Function()? projectsLoader;

  @override
  State<ResourceScreen> createState() => _ResourceScreenState();
}

class _ResourceScreenState extends State<ResourceScreen> {
  final _latController = TextEditingController();
  final _lngController = TextEditingController();
  final _searchController = TextEditingController();
  ResourceMapStatus? _status;
  String? _loadError;
  bool _loading = true;
  bool _assessing = false;
  bool _searching = false;
  Map<String, dynamic>? _assessment;
  String? _assessError;
  String? _searchNote;
  String _layer = 'solar';
  List<ResourceLayerPoint> _layerPoints = const [];
  List<ResourceProjectMarker> _projectMarkers = const [];
  double _ghiMin = 0;
  double _ghiMax = 1;
  double _windMin = 0;
  double _windMax = 1;
  String _layerNote = '参考级数据，非现场勘测';

  @override
  void initState() {
    super.initState();
    _loadMap();
    _loadLayers();
    _loadProjects();
  }

  @override
  void dispose() {
    _latController.dispose();
    _lngController.dispose();
    _searchController.dispose();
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

  Future<void> _loadLayers() async {
    if (widget.layersLoader == null && !ApiService.hasBaseUrl) return;
    try {
      final raw = await (widget.layersLoader ?? ApiService.getResourceLayers)();
      final points = <ResourceLayerPoint>[];
      for (final row in (raw['points'] as List? ?? const [])) {
        if (row is! Map) continue;
        final lat = (row['lat'] as num?)?.toDouble();
        final lng = (row['lng'] as num?)?.toDouble();
        if (lat == null || lng == null) continue;
        points.add(ResourceLayerPoint(
          lat: lat,
          lng: lng,
          ghiAnnual: (row['ghi_annual'] as num?)?.toDouble() ?? 0,
          meanWind100m: (row['mean_wind_100m'] as num?)?.toDouble() ?? 0,
          label: '${row['province'] ?? ''}${row['city'] ?? ''}',
        ));
      }
      if (!mounted) return;
      setState(() {
        _layerPoints = points;
        _ghiMin = (raw['ghi_min'] as num?)?.toDouble() ?? 0;
        _ghiMax = (raw['ghi_max'] as num?)?.toDouble() ?? 1;
        _windMin = (raw['wind_min'] as num?)?.toDouble() ?? 0;
        _windMax = (raw['wind_max'] as num?)?.toDouble() ?? 1;
        _layerNote = '${raw['survey_note'] ?? '参考级数据，非现场勘测'}。来源：省级离线气候样本';
      });
    } catch (_) {}
  }

  Future<void> _loadProjects() async {
    if (widget.projectsLoader == null && !ApiService.hasBaseUrl) return;
    try {
      final rows = await (widget.projectsLoader ?? ApiService.getProjectMarkers)();
      final markers = <ResourceProjectMarker>[];
      for (final row in rows) {
        final lat = (row['lat'] as num?)?.toDouble() ?? (row['latitude'] as num?)?.toDouble();
        final lng = (row['lng'] as num?)?.toDouble() ?? (row['longitude'] as num?)?.toDouble();
        if (lat == null || lng == null) continue;
        if (lat.abs() < 1e-9 && lng.abs() < 1e-9) continue;
        markers.add(ResourceProjectMarker(lat: lat, lng: lng, name: '${row['name'] ?? '已保存项目'}'));
      }
      if (!mounted) return;
      setState(() => _projectMarkers = markers);
    } catch (_) {}
  }

  double get _lat => double.tryParse(_latController.text.trim()) ?? resourceMapDefaultLat;
  double get _lng => double.tryParse(_lngController.text.trim()) ?? resourceMapDefaultLng;

  void _applyPick(double lat, double lng) {
    _latController.text = lat.toStringAsFixed(4);
    _lngController.text = lng.toStringAsFixed(4);
    setState(() {});
  }

  Future<void> _search() async {
    final query = _searchController.text.trim();
    if (query.isEmpty) {
      setState(() => _searchNote = '请输入地点或「纬度,经度」');
      return;
    }
    final parts = query.split(RegExp(r'[,，]')).map((part) => part.trim()).toList();
    if (parts.length == 2) {
      final lat = double.tryParse(parts[0]);
      final lng = double.tryParse(parts[1]);
      if (lat != null && lng != null && lat.abs() <= 90 && lng.abs() <= 180) {
        _applyPick(lat, lng);
        setState(() => _searchNote = '已按经纬度定位');
        return;
      }
    }
    if (widget.geocoder == null && !ApiService.hasBaseUrl) {
      setState(() => _searchNote = '地点搜索暂时不可用，请直接填写经纬度');
      return;
    }
    setState(() {
      _searching = true;
      _searchNote = null;
    });
    try {
      final hit = await (widget.geocoder ?? ApiService.geocodePlace)(query);
      final lat = (hit['lat'] as num?)?.toDouble();
      final lng = (hit['lng'] as num?)?.toDouble();
      if (lat == null || lng == null) {
        throw Exception('未找到该地点');
      }
      if (!mounted) return;
      _applyPick(lat, lng);
      setState(() {
        _searching = false;
        _searchNote = '${hit['name'] ?? query}';
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _searching = false;
        _searchNote = '未找到该地点，请换一个更完整的地址或填写经纬度';
      });
    }
  }

  Future<void> _assess() async {
    final lat = double.tryParse(_latController.text.trim());
    final lng = double.tryParse(_lngController.text.trim());
    if (lat == null || lng == null) {
      setState(() => _assessError = '请先填写经纬度或在地图上确认选点');
      return;
    }
    setState(() {
      _assessing = true;
      _assessError = null;
    });
    try {
      final data = await (widget.assessor ??
          ((double a, double b) => ApiService.assessSite(lat: a, lng: b)))(lat, lng);
      if (!mounted) return;
      setState(() {
        _assessment = data;
        _assessing = false;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _assessError = '选址初评没有完成';
        _assessing = false;
      });
    }
  }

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
              '地图选点后可生成选址辅助初评。初评结果仅供参考，不构成投资建议或现场勘测结论。',
              style: TextStyle(color: context.eiMuted, fontSize: 14, height: 1.5),
            ),
            const SizedBox(height: 16),
            const EnBanner(
              asset: 'assets/images/energy_map_card.jpg',
              caption: '能源地图与选址洞察',
              chips: [(Icons.map_outlined, '省级样本'), (Icons.insights_outlined, '辅助初评')],
              height: 156,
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
            Text('地图选址', style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: 12),
            TextField(
              key: const Key('resourcePlaceSearch'),
              controller: _searchController,
              decoration: InputDecoration(
                labelText: '搜索地点',
                hintText: '城市、地址或纬度,经度',
                suffixIcon: IconButton(
                  key: const Key('resourcePlaceSearchButton'),
                  tooltip: '搜索地点',
                  onPressed: _searching ? null : _search,
                  icon: const Icon(Icons.search),
                ),
              ),
              textInputAction: TextInputAction.search,
              onSubmitted: (_) => _search(),
            ),
            if (_searchNote != null) Padding(padding: const EdgeInsets.only(top: 8), child: Text(_searchNote!, key: const Key('resourceSearchNote'))),
            const SizedBox(height: 12),
            Wrap(
              spacing: 8,
              children: [
                ChoiceChip(
                  key: const Key('resourceLayerSolar'),
                  label: const Text('辐照图层'),
                  selected: _layer == 'solar',
                  onSelected: (_) => setState(() => _layer = 'solar'),
                ),
                ChoiceChip(
                  key: const Key('resourceLayerWind'),
                  label: const Text('风速图层'),
                  selected: _layer == 'wind',
                  onSelected: (_) => setState(() => _layer = 'wind'),
                ),
              ],
            ),
            const SizedBox(height: 8),
            Text(_layerNote, key: const Key('resourceLayerNote'), style: TextStyle(color: context.eiMuted, fontSize: 12)),
            const SizedBox(height: 8),
            const Text('电网接入与用地：暂无合规数据源', key: Key('resourceGridLandNotice')),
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
                layerPoints: _layerPoints,
                projectMarkers: _projectMarkers,
                resourceLayer: _layer,
                ghiMin: _ghiMin,
                ghiMax: _ghiMax,
                windMin: _windMin,
                windMax: _windMax,
                onPick: _applyPick,
              ),
            const SizedBox(height: 8),
            Text(
              status?.approvalLabel ?? '审图号未配置',
              key: const Key('resourceMapApproval'),
              style: TextStyle(color: context.eiMuted, fontSize: 12),
            ),
            const SizedBox(height: 12),
            FilledButton(
              key: const Key('siteAssessButton'),
              onPressed: _assessing ? null : _assess,
              child: Text(_assessing ? '正在生成初评' : '生成选址辅助初评'),
            ),
            if (_assessError != null) Padding(padding: const EdgeInsets.only(top: 8), child: Text(_assessError!)),
            if (_assessment != null)
              Padding(
                padding: const EdgeInsets.only(top: 12),
                child: SiteAssessmentPanel(
                  data: _assessment!,
                  savedProjects: _projectMarkers
                      .map((item) => {'name': item.name, 'lat': item.lat, 'lng': item.lng})
                      .toList(),
                ),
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
