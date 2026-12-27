import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'services/api_service.dart';
import 'services/display_preferences.dart';
import 'theme/app_theme.dart';
import 'theme/system_ui.dart';
import 'widgets/calm_error_card.dart';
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
import 'screens/research/research_screen.dart';
import 'screens/settings/settings_screen.dart';
import 'screens/library/energy_library.dart';
import 'widgets/ei_nav_rail.dart';
import 'widgets/ei_wide.dart';

void main() async {
  WidgetsFlutterBinding.ensureInitialized();
  installCalmErrorWidget(english: false);
  await ApiService.init(region: 'CN');
  await DisplayPreferences.instance.load();
  runApp(NewEnergyApp(configError: ApiService.configError));
}

class NewEnergyApp extends StatefulWidget {
  const NewEnergyApp({super.key, this.configError});

  final String? configError;

  @override
  State<NewEnergyApp> createState() => _NewEnergyAppState();
}

class _NewEnergyAppState extends State<NewEnergyApp> {
  @override
  void initState() {
    super.initState();
    DisplayPreferences.instance.addListener(_onDisplayChanged);
  }

  @override
  void dispose() {
    DisplayPreferences.instance.removeListener(_onDisplayChanged);
    super.dispose();
  }

  void _onDisplayChanged() {
    if (mounted) setState(() {});
  }

  @override
  Widget build(BuildContext context) {
    final prefs = DisplayPreferences.instance;
    return MaterialApp(
      title: '新能源智库',
      theme: AppTheme.buildTheme(),
      darkTheme: AppTheme.buildDarkTheme(),
      themeMode: ThemeMode.system,
      builder: (context, child) {
        final media = MediaQuery.of(context);
        final scaled = prefs.largeText ? media.textScaler.scale(1) * 1.25 : media.textScaler.scale(1);
        final overlay = eiOverlayForBrightness(Theme.of(context).brightness);
        return AnnotatedRegion<SystemUiOverlayStyle>(
          value: overlay,
          child: MediaQuery(
            data: media.copyWith(textScaler: TextScaler.linear(scaled)),
            child: ResponsiveFrame(
              child: prefs.plainMode
                  ? Banner(message: '通俗显示', location: BannerLocation.topEnd, child: child ?? const SizedBox.shrink())
                  : (child ?? const SizedBox.shrink()),
            ),
          ),
        );
      },
      locale: const Locale('zh', 'CN'),
      localizationsDelegates: const [
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      supportedLocales: const [Locale('zh', 'CN')],
      debugShowCheckedModeBanner: false,
      home: widget.configError == null
          ? null
          : ConfigErrorScreen(message: widget.configError!),
      initialRoute: widget.configError == null ? '/login' : null,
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
        '/ai-assistant': (context) => const AiAssistantScreen(),
        '/projects': (context) => const ProjectsScreen(),
        '/projects/new': (context) => const CreateProjectScreen(),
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
  int _selectedIndex = 0;

  final List<Widget> _screens = const [
    DashboardScreen(embedded: true),
    ProjectsScreen(),
    ResourceScreen(),
    FinanceScreen(),
    AiAssistantScreen(),
  ];

  final List<_NavItem> _navItems = const [
    _NavItem(
      icon: Icons.dashboard_outlined,
      activeIcon: Icons.dashboard,
      label: '首页',
    ),
    _NavItem(
      icon: Icons.folder_outlined,
      activeIcon: Icons.folder,
      label: '项目',
    ),
    _NavItem(icon: Icons.map_outlined, activeIcon: Icons.map, label: '资源'),
    _NavItem(
      icon: Icons.calculate_outlined,
      activeIcon: Icons.calculate,
      label: '计算',
    ),
    _NavItem(
      icon: Icons.smart_toy_outlined,
      activeIcon: Icons.smart_toy,
      label: 'AI助手',
    ),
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
        EiNavDest(Icons.dashboard_outlined, Icons.dashboard, '首页'),
        EiNavDest(Icons.folder_outlined, Icons.folder, '项目'),
        EiNavDest(Icons.map_outlined, Icons.map, '资源'),
        EiNavDest(Icons.calculate_outlined, Icons.calculate, '计算'),
        EiNavDest(Icons.smart_toy_outlined, Icons.smart_toy, 'AI助手'),
              ],
              index: _selectedIndex,
              onSelect: (i) => setState(() => _selectedIndex = i),
            ),
            Expanded(child: EiContentFrame(child: IndexedStack(index: _selectedIndex, children: _screens))),
          ],
        ),
      );
    }

    return Scaffold(
      body: IndexedStack(index: _selectedIndex, children: _screens),
      bottomNavigationBar: Container(
        decoration: BoxDecoration(
          color: context.eiCard,
          boxShadow: [
            BoxShadow(
              color: Colors.black.withValues(alpha: 0.08),
              blurRadius: 16,
              offset: const Offset(0, -4),
            ),
          ],
        ),
        child: SafeArea(
          child: SizedBox(
            height: 60,
            child: Row(
              mainAxisAlignment: MainAxisAlignment.spaceAround,
              children: List.generate(_navItems.length, (i) {
                final item = _navItems[i];
                final selected = i == _selectedIndex;
                return Expanded(
                  child: Semantics(
                    button: true,
                    selected: selected,
                    label: item.label,
                    excludeSemantics: true,
                    onTap: () => setState(() => _selectedIndex = i),
                    child: InkWell(
                      key: Key('navTab$i'),
                      onTap: () => setState(() => _selectedIndex = i),
                      child: Column(
                        mainAxisAlignment: MainAxisAlignment.center,
                        children: [
                          Icon(
                            selected ? item.activeIcon : item.icon,
                            size: 22,
                            color: selected
                                ? const Color(0xFF1D4ED8)
                                : const Color(0xFF94A3B8),
                          ),
                          const SizedBox(height: 3),
                          Text(
                            item.label,
                            style: TextStyle(
                              fontSize: 11,
                              fontWeight: selected
                                  ? FontWeight.w600
                                  : FontWeight.normal,
                              color: selected
                                  ? const Color(0xFF1D4ED8)
                                  : const Color(0xFF94A3B8),
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                );
              }),
            ),
          ),
        ),
      ),
    );
  }
}

class _NavItem {
  final IconData icon;
  final IconData activeIcon;
  final String label;
  const _NavItem({
    required this.icon,
    required this.activeIcon,
    required this.label,
  });
}
