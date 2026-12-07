import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'theme/app_theme.dart';
import 'widgets/calm_error_card.dart';
import 'widgets/keyboard_done.dart';
import 'widgets/responsive_frame.dart';
import 'screens/auth/login_screen.dart';
import 'screens/auth/register_screen.dart';
import 'screens/dashboard/dashboard_screen.dart';
import 'screens/resource/resource_screen.dart';
import 'screens/resource/solar_resource_screen.dart';
import 'screens/resource/wind_resource_screen.dart';
import 'screens/finance/finance_screen.dart';
import 'screens/finance/solar_finance_screen.dart';
import 'screens/operations/operations_screen.dart';
import 'screens/operations/health_screen.dart';
import 'screens/ai_assistant/ai_assistant_screen.dart';
import 'screens/projects/projects_screen.dart';
import 'screens/projects/create_project_screen.dart';
import 'screens/projects/project_detail_screen.dart';
import 'screens/research/research_screen.dart';
import 'screens/settings/settings_screen.dart';
import 'screens/library/energy_library.dart';
import 'services/api_service.dart';
import 'widgets/ei_nav_rail.dart';
import 'widgets/ei_wide.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  installCalmErrorWidget(english: true);
  try {
    await ApiService.init(region: 'GLOBAL');
  } catch (e) {
    runApp(BootErrorApp(message: e.toString()));
    return;
  }
  runApp(const EnergyIntelligenceApp());
}

/// Branded boot error page — shown instead of a blank/white screen when the
/// app cannot start (misconfigured API URL or no network at launch).
class BootErrorApp extends StatelessWidget {
  final String message;
  const BootErrorApp({super.key, required this.message});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Energy Intelligence',
      debugShowCheckedModeBanner: false,
      theme: AppTheme.buildTheme(),
      home: Scaffold(
        body: Center(
          child: Padding(
            padding: const EdgeInsets.all(32),
            child: Column(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                const Icon(Icons.cloud_off, size: 64, color: Colors.grey),
                const SizedBox(height: 24),
                const Text(
                  'Connection issue',
                  style: TextStyle(fontSize: 22, fontWeight: FontWeight.bold),
                ),
                const SizedBox(height: 12),
                const Text(
                  'We could not reach the EnergyIQ service. Check your internet connection and try again.',
                  textAlign: TextAlign.center,
                ),
                const SizedBox(height: 24),
                ElevatedButton(
                  onPressed: () {
                    // Re-run the boot sequence.
                    main();
                  },
                  child: const Text('Tap to retry'),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class EnergyIntelligenceApp extends StatelessWidget {
  const EnergyIntelligenceApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Energy Intelligence',
      debugShowCheckedModeBanner: false,
      theme: AppTheme.buildTheme(),
      darkTheme: AppTheme.buildDarkTheme(),
      themeMode: ThemeMode.system,
      builder: (context, child) => KeyboardDoneLayer(
        english: true,
        child: ResponsiveFrame(child: child ?? const SizedBox.shrink()),
      ),
      locale: const Locale('en', 'US'),
      localizationsDelegates: const [
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      supportedLocales: const [
        Locale('en', 'US'),
        Locale('ar', 'AE'),
        Locale('es', 'ES'),
        Locale('fr', 'FR'),
        Locale('de', 'DE'),
      ],
      initialRoute: '/login',
      routes: {
        '/login': (context) => const LoginScreen(),
        '/register': (context) => const RegisterScreen(),
        '/main': (context) => const MainNavigation(),
        '/dashboard': (context) => const DashboardScreen(),
        '/resource': (context) => const ResourceScreen(),
        '/resource/solar': (context) => const SolarResourceScreen(),
        '/resource/wind': (context) => const WindResourceScreen(),
        '/finance': (context) => const FinanceScreen(),
        '/finance/solar': (context) => const SolarFinanceScreen(),
        '/operations': (context) => const OperationsScreen(),
        '/operations/health': (context) => const HealthScreen(),
        '/ai': (context) => const AiAssistantScreen(),
        '/projects': (context) => const ProjectsScreen(),
        '/projects/new': (context) => const CreateProjectScreen(),
        '/project-detail': (context) => const ProjectDetailScreen(),
        '/research': (context) => const ResearchScreen(),
        '/settings': (context) => const SettingsScreen(),
        '/library': (context) => const EnergyLibraryPage(),
      },
    );
  }
}

class MainNavigation extends StatefulWidget {
  const MainNavigation({super.key});

  @override
  State<MainNavigation> createState() => _MainNavigationState();
}

class _MainNavigationState extends State<MainNavigation> {
  int _currentIndex = 0;

  final List<Widget> _screens = const [
    DashboardScreen(),
    ProjectsScreen(),
    ResourceScreen(),
    FinanceScreen(),
    AiAssistantScreen(),
  ];

  @override
  Widget build(BuildContext context) {
    if (MediaQuery.of(context).size.width >= 600) {
      return Scaffold(
        body: Row(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            EiNavRail(
              dests: const [
        EiNavDest(Icons.grid_view_rounded, Icons.grid_view_rounded, 'Dashboard'),
        EiNavDest(Icons.folder_outlined, Icons.folder_outlined, 'Projects'),
        EiNavDest(Icons.wb_sunny_outlined, Icons.wb_sunny_outlined, 'Resources'),
        EiNavDest(Icons.calculate_outlined, Icons.calculate_outlined, 'Finance'),
        EiNavDest(Icons.auto_awesome_outlined, Icons.auto_awesome_outlined, 'AI'),
              ],
              index: _currentIndex,
              onSelect: (i) => setState(() => _currentIndex = i),
            ),
            Expanded(child: EiContentFrame(child: IndexedStack(index: _currentIndex, children: _screens))),
          ],
        ),
      );
    }

    return Scaffold(
      body: IndexedStack(index: _currentIndex, children: _screens),
      bottomNavigationBar: Container(
        decoration: BoxDecoration(
          color: context.eiCard,
          boxShadow: [
            BoxShadow(
              color: Color(0x1A000000),
              blurRadius: 12,
              offset: Offset(0, -2),
            ),
          ],
        ),
        child: SafeArea(
          child: Padding(
            padding: const EdgeInsets.symmetric(vertical: 6),
            child: MediaQuery(
              data: MediaQuery.of(context).copyWith(textScaler: MediaQuery.textScalerOf(context).clamp(maxScaleFactor: 1.3)),
              child: Row(
              mainAxisAlignment: MainAxisAlignment.spaceAround,
              children: [
                _NavItem(
                  icon: Icons.grid_view_rounded,
                  label: 'Dashboard',
                  index: 0,
                  current: _currentIndex,
                  onTap: (i) => setState(() => _currentIndex = i),
                ),
                _NavItem(
                  icon: Icons.folder_outlined,
                  label: 'Projects',
                  index: 1,
                  current: _currentIndex,
                  onTap: (i) => setState(() => _currentIndex = i),
                ),
                _NavItem(
                  icon: Icons.wb_sunny_outlined,
                  label: 'Resources',
                  index: 2,
                  current: _currentIndex,
                  onTap: (i) => setState(() => _currentIndex = i),
                ),
                _NavItem(
                  icon: Icons.calculate_outlined,
                  label: 'Finance',
                  index: 3,
                  current: _currentIndex,
                  onTap: (i) => setState(() => _currentIndex = i),
                ),
                _NavItem(
                  icon: Icons.auto_awesome_outlined,
                  label: 'AI',
                  index: 4,
                  current: _currentIndex,
                  onTap: (i) => setState(() => _currentIndex = i),
                ),
              ],
            ),
            ),
          ),
        ),
      ),
    );
  }
}

class _NavItem extends StatelessWidget {
  final IconData icon;
  final String label;
  final int index;
  final int current;
  final ValueChanged<int> onTap;

  const _NavItem({
    required this.icon,
    required this.label,
    required this.index,
    required this.current,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    final isActive = index == current;
    return Expanded(child: Semantics(
      button: true,
      selected: isActive,
      label: label,
      excludeSemantics: true,
      onTap: () => onTap(index),
      child: GestureDetector(
        key: Key('navTab$index'),
        onTap: () => onTap(index),
        behavior: HitTestBehavior.opaque,
        child: ConstrainedBox(
          constraints: const BoxConstraints(minHeight: 48),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Icon(
                icon,
                size: 22,
                color: isActive ? AppTheme.primary : const Color(0xFF94A3B8),
              ),
              const SizedBox(height: 2),
              Text(
                label,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                softWrap: false,
                style: TextStyle(
                  fontSize: 11,
                  fontWeight: isActive ? FontWeight.w600 : FontWeight.normal,
                  color: isActive ? AppTheme.primary : const Color(0xFF94A3B8),
                ),
              ),
            ],
          ),
        ),
      ),
    ));
  }
}
