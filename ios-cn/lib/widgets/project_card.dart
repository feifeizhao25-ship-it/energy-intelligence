import 'package:flutter/material.dart';
import '../theme/app_theme.dart';
import '../models/project.dart';
import '../services/project_cover.dart';

class ProjectCard extends StatelessWidget {
  final Project project;
  final VoidCallback? onTap;

  const ProjectCard({super.key, required this.project, this.onTap});

  /// 省份优先，没有省份时显示用户填的地点；两者都没有就只显示容量，不留空的「 · 」。
  String _placeAndCapacity() {
    final place = project.province.trim().isNotEmpty ? project.province.trim() : project.address.trim();
    final mw = '${project.capacityMw.toStringAsFixed(0)}MW';
    return place.isEmpty ? mw : '$place · $mw';
  }

  String? _photo() => projectCoverAsset(project);

  IconData _getTypeIcon() {
    switch (project.projectType) {
      case 'solar_pv':
        return Icons.wb_sunny;
      case 'wind':
        return Icons.cloud;
      case 'storage':
        return Icons.battery_charging_full;
      case 'hybrid':
        return Icons.electric_bolt;
      default:
        return Icons.energy_savings_leaf;
    }
  }

  Color _getTypeColor() {
    switch (project.projectType) {
      case 'solar_pv':
        return Color(0xFFF59E0B);
      case 'wind':
        return Color(0xFF06B6D4);
      case 'storage':
        return Color(0xFF8B5CF6);
      case 'hybrid':
        return Color(0xFF3B82F6);
      default:
        return Color(0xFF10B981);
    }
  }

  Color _getStatusColor() {
    switch (project.status) {
      case 'operating':
        return Color(0xFF10B981);
      case 'construction':
        return Color(0xFFF59E0B);
      case 'planning':
        return Color(0xFF3B82F6);
      case 'retired':
        return Color(0xFF6B7280);
      default:
        return Color(0xFF64748B);
    }
  }

  @override
  Widget build(BuildContext context) {
    final typeColor = _getTypeColor();
    final statusColor = _getStatusColor();

    return Card(
      elevation: 1,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(12),
        child: Padding(
          padding: EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              if (_photo() != null) ...[
                ClipRRect(
                  borderRadius: BorderRadius.circular(10),
                  child: LayoutBuilder(builder: (context, constraints) {
                    final width = constraints.maxWidth;
                    final ideal = width / (4 / 3);
                    final height = ideal > 200 ? 200.0 : ideal;
                    return SizedBox(
                      width: width,
                      height: height,
                      child: Image.asset(_photo()!, width: width, height: height, fit: BoxFit.cover, alignment: Alignment.topCenter,
                          errorBuilder: (_, _, _) => const ColoredBox(color: Color(0xFFE2E8F0))),
                    );
                  }),
                ),
                SizedBox(height: 12),
              ],
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Container(
                    padding: EdgeInsets.all(8),
                    decoration: BoxDecoration(
                      color: typeColor.withValues(alpha: 0.1),
                      borderRadius: BorderRadius.circular(8),
                    ),
                    child: Icon(_getTypeIcon(), color: typeColor, size: 20),
                  ),
                  Container(
                    padding: EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                    decoration: BoxDecoration(
                      color: statusColor.withValues(alpha: 0.1),
                      borderRadius: BorderRadius.circular(6),
                    ),
                    child: Text(
                      project.statusLabel,
                      style: TextStyle(
                        fontSize: 11,
                        fontWeight: FontWeight.w600,
                        color: statusColor,
                      ),
                    ),
                  ),
                ],
              ),
              SizedBox(height: 12),
              Text(
                project.name,
                style: TextStyle(
                  fontSize: 14,
                  fontWeight: FontWeight.bold,
                  color: Theme.of(context).colorScheme.onSurface,
                ),
                maxLines: 2,
                overflow: TextOverflow.ellipsis,
              ),
              SizedBox(height: 8),
              Row(
                children: [
                  Icon(
                    Icons.location_on_outlined,
                    size: 14,
                    color: context.eiMuted,
                  ),
                  SizedBox(width: 4),
                  Expanded(
                    child: Text(
                      _placeAndCapacity(),
                      style: TextStyle(fontSize: 12, color: context.eiMuted),
                      overflow: TextOverflow.ellipsis,
                    ),
                  ),
                ],
              ),
              SizedBox(height: 12),
              if (project.tags.isNotEmpty)
                Wrap(
                  spacing: 6,
                  runSpacing: 6,
                  children: project.tags.take(2).map((tag) {
                    return Container(
                      padding: EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                      decoration: BoxDecoration(
                        color: Theme.of(context).colorScheme.surfaceContainerHighest,
                        borderRadius: BorderRadius.circular(4),
                      ),
                      child: Text(
                        tag,
                        style: TextStyle(
                          fontSize: 10,
                          color: Theme.of(context).colorScheme.onSurfaceVariant,
                        ),
                      ),
                    );
                  }).toList(),
                ),
            ],
          ),
        ),
      ),
    );
  }
}
