import '../../widgets/photo_widgets.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import '../../theme/app_theme.dart';
import '../../theme/system_ui.dart';
import '../../services/api_service.dart';
import '../../widgets/personal_home_section.dart';
import '../../widgets/ei_wide.dart';
import '../../widgets/ei_nav_rail.dart';
import 'personal_home_binding.dart';
import '../resource/resource_screen.dart';
import '../finance/finance_screen.dart';
import '../ai_assistant/ai_assistant_screen.dart';
import '../projects/projects_screen.dart';

class DashboardScreen extends StatefulWidget {
  const DashboardScreen({super.key, this.embedded = false});

  /// True when MainNavigation already provides the side rail, so this screen must not add a second one.
  final bool embedded;
  @override
  State<DashboardScreen> createState() => _DashboardScreenState();
}

class _DashboardScreenState extends State<DashboardScreen> {
  int _selectedIndex = 0;
  List<Map<String, dynamic>> _projects = const [];
  String? _error;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final projects = await ApiService.getProjects();
      if (mounted) setState(() => _projects = projects);
    } on ApiException catch (error) {
      if (mounted) setState(() => _error = error.message);
    } catch (_) {
      if (mounted) setState(() => _error = '首页数据暂时不可用');
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  double get _capacity => _projects.fold(0, (sum, project) {
    final value =
        project['capacity_mw'] ?? project['capacityMw'] ?? project['capacity'];
    return sum + (value is num ? value.toDouble() : 0);
  });

  @override
  Widget build(BuildContext context) {
    final screens = [
      _home(),
      const ProjectsScreen(),
      const ResourceScreen(),
      const FinanceScreen(),
      const AiAssistantScreen(),
    ];
    // Desktop / tablet (>= 600 dp): side rail + a capped content column instead of the phone bottom bar. This is the
    // screen the login actually lands on ('/dashboard'), so the rail has to live here (live check 2026-11-04).
    if (!widget.embedded && MediaQuery.sizeOf(context).width >= 600) {
      return PopScope(
        canPop: false,
        child: AnnotatedRegion<SystemUiOverlayStyle>(
          value: eiOverlayForBrightness(Theme.of(context).brightness),
          child: Scaffold(
            body: Row(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                EiNavRail(
                  dests: const [
                    EiNavDest(Icons.home_outlined, Icons.home, '首页'),
                    EiNavDest(Icons.folder_outlined, Icons.folder, '项目'),
                    EiNavDest(Icons.terrain_outlined, Icons.terrain, '资源'),
                    EiNavDest(Icons.calculate_outlined, Icons.calculate, '计算'),
                    EiNavDest(Icons.smart_toy_outlined, Icons.smart_toy, 'AI助手'),
                  ],
                  index: _selectedIndex,
                  onSelect: (i) => setState(() => _selectedIndex = i),
                ),
                Expanded(child: EiContentFrame(child: IndexedStack(index: _selectedIndex, children: screens))),
              ],
            ),
          ),
        ),
      );
    }
    return PopScope(
      canPop: false,
      child: AnnotatedRegion<SystemUiOverlayStyle>(
        value: eiOverlayForBrightness(Theme.of(context).brightness),
        child: Scaffold(
          body: IndexedStack(index: _selectedIndex, children: screens),
          bottomNavigationBar: widget.embedded
              ? null
              : BottomNavigationBar(
                  currentIndex: _selectedIndex,
                  onTap: (index) => setState(() => _selectedIndex = index),
                  type: BottomNavigationBarType.fixed,
                  items: const [
                    BottomNavigationBarItem(
                      icon: Icon(Icons.home_outlined),
                      label: '首页',
                    ),
                    BottomNavigationBarItem(
                      icon: Icon(Icons.folder_outlined),
                      label: '项目',
                    ),
                    BottomNavigationBarItem(
                      icon: Icon(Icons.terrain_outlined),
                      label: '资源',
                    ),
                    BottomNavigationBarItem(
                      icon: Icon(Icons.calculate_outlined),
                      label: '计算',
                    ),
                    BottomNavigationBarItem(
                      icon: Icon(Icons.smart_toy_outlined),
                      label: 'AI助手',
                    ),
                  ],
                ),
        ),
      ),
    );
  }

  Widget _home() => RefreshIndicator(
    onRefresh: _load,
    child: ListView(
      padding: const EdgeInsets.fromLTRB(16, 52, 16, 24),
      children: [
        Row(
          children: [
            const Icon(Icons.bolt, color: AppTheme.primaryColor, size: 30),
            const SizedBox(width: 8),
            const Expanded(
              child: Text(
                '新能源智库',
                style: TextStyle(fontSize: 24, fontWeight: FontWeight.w800),
              ),
            ),
            IconButton(
              tooltip: '设置',
              icon: const Icon(Icons.account_circle_outlined),
              onPressed: () => Navigator.of(context).pushNamed('/settings'),
            ),
          ],
        ),
        const SizedBox(height: 6),
        Text(
          '仅展示当前账号中经过验证的项目数据',
          style: TextStyle(color: context.eiMuted),
        ),
        const SizedBox(height: 20),
        const EnBanner(
          asset: 'assets/images/energy_hero_banner.jpg',
          caption: '光伏、风电、储能项目统一管理',
          chips: [
            (Icons.wb_sunny_outlined, '光伏'),
            (Icons.air, '风电'),
            (Icons.battery_charging_full, '储能'),
          ],
        ),
        const SizedBox(height: 12),
        EnPhotoCard(
          asset: 'assets/images/energy_map_card.jpg',
          title: '能源地图',
          subtitle: '省级资源样本与选址初评',
          icon: Icons.map_outlined,
          aspectRatio: 4 / 3,
          onTap: () => Navigator.of(context).pushNamed('/resource'),
        ),
        const SizedBox(height: 12),
        EnPhotoCard(
          asset: 'assets/images/energy_library_cover.jpg',
          title: '研究资料库',
          subtitle: '只展示已审核政策与文献',
          icon: Icons.menu_book_outlined,
          onTap: () => Navigator.of(context).pushNamed('/library'),
        ),
        const SizedBox(height: 12),
        const EnBanner(
          asset: 'assets/images/energy_role_home.jpg',
          caption: '按角色进入测算、地图与资料库',
        ),
        const SizedBox(height: 12),
        EnPhotoCard(
          asset: 'assets/images/energy_role_map_insights.jpg',
          title: '地图洞察',
          subtitle: '从角色首页进入资源与选址',
          icon: Icons.travel_explore,
          aspectRatio: 4 / 3,
          onTap: () => Navigator.of(context).pushNamed('/resource'),
        ),
        const SizedBox(height: 12),
        EnPhotoCard(
          asset: 'assets/images/energy_role_library.jpg',
          title: '资料库入口',
          subtitle: '从角色首页进入已审核资料',
          icon: Icons.local_library_outlined,
          onTap: () => Navigator.of(context).pushNamed('/library'),
        ),
        const SizedBox(height: 16),
        EiTwoColumn(
          left: PersonalHomeSection(margin: EdgeInsets.zero, api: PersonalHomeBinding.api(), strings: PersonalHomeBinding.strings, onOpen: (c) => PersonalHomeBinding.open(context, c)),
          right: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          if (_loading)
            const Center(
              child: Padding(
                padding: EdgeInsets.all(48),
                child: CircularProgressIndicator(),
              ),
            )
          else if (_error != null)
            _Status(
              icon: Icons.cloud_off_outlined,
              title: '数据加载失败',
              detail: _error!,
              action: _load,
            )
          else ...[
            Row(
              children: [
                Expanded(
                  child: _Metric(
                    title: '项目数量',
                    value: _projects.length.toString(),
                    icon: Icons.folder_outlined,
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: _Metric(
                    title: '装机容量',
                    value: _capacity == 0
                        ? '未填写'
                        : '${_capacity.toStringAsFixed(1)} MW',
                    icon: Icons.bolt,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 16),
            if (_projects.isEmpty)
              EnEmptyState(
                asset: 'assets/images/energy_empty_dashboard_projects.jpg',
                title: '还没有项目',
                message: '新账号可以从测算或资源地图开始，保存后就会出现在这里。',
                actionLabel: '去新建项目',
                actionKey: const Key('dashboard-empty-projects-cta'),
                onAction: () => Navigator.of(context).pushNamed('/projects'),
              )
            else
              const _Status(
                icon: Icons.monitor_heart_outlined,
                title: '运行指标待接入',
                detail: '接入经过授权的监控系统与物联网数据后，才会展示发电量、收益、碳减排、健康度和告警。',
              ),
          ],
          ]),
        ),
      ],
    ),
  );
}

class _Metric extends StatelessWidget {
  final String title;
  final String value;
  final IconData icon;
  const _Metric({required this.title, required this.value, required this.icon});
  @override
  Widget build(BuildContext context) => Card(
    child: Padding(
      padding: const EdgeInsets.all(18),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(icon, color: AppTheme.primaryColor),
          const SizedBox(height: 16),
          Text(
            value,
            style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w800),
          ),
          Text(title, style: TextStyle(color: context.eiMuted)),
        ],
      ),
    ),
  );
}

class _Status extends StatelessWidget {
  final IconData icon;
  final String title;
  final String detail;
  final Future<void> Function()? action;
  const _Status({
    required this.icon,
    required this.title,
    required this.detail,
    this.action,
  });
  @override
  Widget build(BuildContext context) => Card(
    child: Padding(
      padding: const EdgeInsets.all(18),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(icon, color: context.eiMuted),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  title,
                  style: const TextStyle(fontWeight: FontWeight.w700),
                ),
                const SizedBox(height: 4),
                Text(detail, style: TextStyle(color: context.eiMuted)),
                if (action != null)
                  TextButton(onPressed: action, child: const Text('重试')),
              ],
            ),
          ),
        ],
      ),
    ),
  );
}
