import 'package:flutter/material.dart';
import '../../models/project.dart';
import '../../services/api_service.dart';
import '../../services/project_cover.dart';
import '../../widgets/photo_widgets.dart';
import '../../widgets/project_card.dart';
import 'create_project_screen.dart';
import 'project_detail_screen.dart';

class ProjectsScreen extends StatefulWidget {
  /// Test hook: replaces the network call.
  final Future<List<Map<String, dynamic>>> Function()? loader;
  const ProjectsScreen({super.key, this.loader});

  @override
  State<ProjectsScreen> createState() => _ProjectsScreenState();
}

class _ProjectsScreenState extends State<ProjectsScreen> {
  late Future<List<Project>> _projectsFuture;
  String _filterType = '全部';
  String _searchQuery = '';

  @override
  void initState() {
    super.initState();
    _projectsFuture = _loadProjects();
  }

  Future<void> _create() async {
    final created = await Navigator.of(context).push<Map<String, dynamic>>(
      MaterialPageRoute(builder: (_) => const CreateProjectScreen()),
    );
    if (created != null && mounted) {
      setState(() {
        _projectsFuture = _loadProjects();
      });
    }
  }


  Future<List<Project>> _loadProjects() async {
    final maps = await (widget.loader ?? ApiService.getProjects)();
    final projects = maps.map((m) => Project.fromJson(m)).toList();
    await assignProjectCovers(projects);
    return projects;
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: Text('项目管理'),
        actions: [
          IconButton(
            key: Key('createProjectButton'),
            tooltip: '新建项目',
            icon: Icon(Icons.add_business_outlined),
            onPressed: _create,
          ),
        ],
      ),
      body: FutureBuilder<List<Project>>(
        future: _projectsFuture,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return Center(child: CircularProgressIndicator());
          }
          if (snapshot.hasError) {
            return Center(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Icon(Icons.cloud_off_outlined, size: 48, color: Colors.grey),
                  SizedBox(height: 12),
                  Text('项目数据暂时不可用'),
                  TextButton(
                    onPressed: () => setState(() {
                      _projectsFuture = _loadProjects();
                    }),
                    child: Text('重试'),
                  ),
                ],
              ),
            );
          }

          final projects = snapshot.data ?? [];
          final filtered = projects.where((p) {
            bool typeMatch =
                _filterType == '全部' || p.projectType == _filterType;
            bool searchMatch = p.name.toLowerCase().contains(
              _searchQuery.toLowerCase(),
            );
            return typeMatch && searchMatch;
          }).toList();

          return Column(
            children: [
              Padding(
                padding: EdgeInsets.all(16),
                child: Column(
                  children: [
                    if (projects.isNotEmpty) ...[
                      const EnBanner(
                        asset: 'assets/images/energy_projects_overview.jpg',
                        caption: '已保存的光伏、风电与储能项目',
                      ),
                      SizedBox(height: 12),
                    ],
                    TextField(
                      decoration: InputDecoration(
                        hintText: '搜索项目...',
                        prefixIcon: Icon(Icons.search),
                        border: OutlineInputBorder(
                          borderRadius: BorderRadius.circular(8),
                        ),
                      ),
                      onChanged: (value) =>
                          setState(() => _searchQuery = value),
                    ),
                    SizedBox(height: 12),
                    SingleChildScrollView(
                      scrollDirection: Axis.horizontal,
                      child: Row(
                        children: [
                          _buildFilterChip('全部'),
                          _buildFilterChip('solar_pv', label: '光伏'),
                          _buildFilterChip('wind', label: '风电'),
                          _buildFilterChip('storage', label: '储能'),
                        ],
                      ),
                    ),
                  ],
                ),
              ),
              Expanded(
                child: filtered.isEmpty
                    ? (projects.isEmpty
                          ? Center(
                              key: Key('projectsEmpty'),
                              child: SingleChildScrollView(
                                padding: const EdgeInsets.symmetric(horizontal: 32, vertical: 16),
                                child: EnEmptyState(
                                  asset: 'assets/images/energy_empty_projects_list.jpg',
                                  title: '还没有项目',
                                  message: '点击下方“新建项目”创建第一个项目；右下角的按钮可直接做资源评估。',
                                  actionLabel: '新建项目',
                                  actionKey: const Key('createProjectEmptyCta'),
                                  onAction: _create,
                                ),
                              ),
                            )
                          : const Center(
                              child: SingleChildScrollView(
                                padding: EdgeInsets.symmetric(horizontal: 32, vertical: 16),
                                child: EnEmptyState(
                                  asset: 'assets/images/energy_empty_projects_search.jpg',
                                  title: '没有找到匹配的项目',
                                  message: '换一个关键词，或把筛选改回“全部”再看看。',
                                ),
                              ),
                            ))
                    : ListView.builder(
                        padding: EdgeInsets.all(16),
                        itemCount: filtered.length,
                        itemBuilder: (context, index) {
                          final project = filtered[index];
                          return Padding(
                            padding: EdgeInsets.only(bottom: 12),
                            child: ProjectCard(
                              project: project,
                              onTap: () {
                                Navigator.of(context).push(
                                  MaterialPageRoute(
                                    builder: (_) =>
                                        ProjectDetailScreen(project: project),
                                  ),
                                );
                              },
                            ),
                          );
                        },
                      ),
              ),
            ],
          );
        },
      ),
      floatingActionButton: FloatingActionButton(
        tooltip: '资源评估',
        onPressed: () => Navigator.pushNamed(context, '/resource'),
        child: Icon(Icons.travel_explore),
      ),
    );
  }

  Widget _buildFilterChip(String value, {String? label}) {
    bool isActive = _filterType == value;
    return Padding(
      padding: EdgeInsets.only(right: 8),
      child: FilterChip(
        label: Text(label ?? value),
        selected: isActive,
        onSelected: (_) => setState(() => _filterType = value),
      ),
    );
  }
}
