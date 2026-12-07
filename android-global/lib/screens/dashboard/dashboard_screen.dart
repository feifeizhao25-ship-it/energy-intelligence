import 'package:flutter/material.dart';
import '../../widgets/photo_widgets.dart';
import '../../theme/app_theme.dart';
import '../../services/api_service.dart';
import '../../widgets/personal_home_section.dart';
import '../../widgets/ei_wide.dart';
import 'personal_home_binding.dart';

class DashboardScreen extends StatefulWidget {
  const DashboardScreen({super.key});
  @override
  State<DashboardScreen> createState() => _DashboardScreenState();
}

class _DashboardScreenState extends State<DashboardScreen> {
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
      if (mounted) {
        setState(() => _error = 'Dashboard data is temporarily unavailable.');
      }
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
    return Scaffold(
      appBar: AppBar(
        title: const Row(
          children: [
            Icon(Icons.bolt, color: AppTheme.primary),
            SizedBox(width: 8),
            Text('Energy Intelligence'),
          ],
        ),
        actions: [
          IconButton(
            key: const Key('openSettings'),
            tooltip: 'Settings',
            icon: const Icon(Icons.account_circle_outlined),
            onPressed: () => Navigator.of(context).pushNamed('/settings'),
          ),
        ],
      ),
      body: RefreshIndicator(
        onRefresh: _load,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            const EnPhotoBanner(
              asset: 'assets/images/eg_hero_solar.webp',
              title: 'Portfolio overview',
              subtitle: 'Only verified account and project data are shown.',
            ),
            const SizedBox(height: 20),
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
                _StatusCard(
                  icon: Icons.cloud_off_outlined,
                  title: 'Data unavailable',
                  detail: _error!,
                  action: _load,
                )
              else ...[
                Row(
                  children: [
                    Expanded(
                      child: _Metric(
                        title: 'Projects',
                        value: _projects.length.toString(),
                        icon: Icons.folder_outlined,
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: _Metric(
                        title: 'Capacity',
                        value: _capacity == 0
                            ? 'Not provided'
                            : '${_capacity.toStringAsFixed(1)} MW',
                        icon: Icons.bolt,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 16),
                const _StatusCard(
                  icon: Icons.monitor_heart_outlined,
                  title: 'Operations metrics',
                  detail:
                      'Connect verified telemetry to display generation, revenue, carbon impact, health and alerts.',
                ),
              ],
              ]),
            ),
            const SizedBox(height: 28),
            const Text(
              'Quick actions',
              style: TextStyle(fontSize: 18, fontWeight: FontWeight.w700),
            ),
            const SizedBox(height: 12),
            Wrap(
              spacing: 12,
              runSpacing: 12,
              children: [
                _Action(
                  icon: Icons.folder_outlined,
                  label: 'Projects',
                  route: '/projects',
                ),
                _Action(
                  icon: Icons.map_outlined,
                  label: 'Map',
                  route: '/map',
                ),
                _Action(
                  icon: Icons.location_on_outlined,
                  label: 'Assess site',
                  route: '/resource',
                ),
                _Action(
                  icon: Icons.calculate_outlined,
                  label: 'Finance',
                  route: '/finance',
                ),
                _Action(
                  icon: Icons.auto_awesome_outlined,
                  label: 'AI assistant',
                  route: '/ai',
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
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
          Icon(icon, color: AppTheme.primary),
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

class _StatusCard extends StatelessWidget {
  final IconData icon;
  final String title;
  final String detail;
  final Future<void> Function()? action;
  const _StatusCard({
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
                  TextButton(onPressed: action, child: const Text('Try again')),
              ],
            ),
          ),
        ],
      ),
    ),
  );
}

class _Action extends StatelessWidget {
  final IconData icon;
  final String label;
  final String route;
  const _Action({required this.icon, required this.label, required this.route});

  static const _photos = {
    '/projects': 'eg_sites',
    '/resource': 'eg_panels',
    '/finance': 'eg_city',
    '/ai': 'eg_grid',
  };

  @override
  Widget build(BuildContext context) => EnActionTile(
        asset: 'assets/images/${_photos[route] ?? 'eg_grid'}.webp',
        label: label,
        onTap: () => Navigator.pushNamed(context, route),
      );
}
