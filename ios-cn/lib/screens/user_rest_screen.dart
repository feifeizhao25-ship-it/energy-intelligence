import 'package:flutter/material.dart';

import '../features/user_rest.dart';

/// 角色工作台、演示路径和成就空状态。个性化默认关闭，打开后才按角色给一句说明。
class UserRestScreen extends StatefulWidget {
  const UserRestScreen({super.key});

  @override
  State<UserRestScreen> createState() => _UserRestScreenState();
}

class _UserRestScreenState extends State<UserRestScreen> {
  bool _personal = false;
  String _role = workbenchRoles.first;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('工作台')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          SwitchListTile(
            key: const Key('rolePersonalization'),
            title: const Text('按角色排列'),
            subtitle: const Text('关闭后只显示通用说明'),
            value: _personal,
            onChanged: (value) => setState(() => _personal = value),
          ),
          if (_personal) ...[
            DropdownButton<String>(
              key: const Key('rolePicker'),
              isExpanded: true,
              value: _role,
              items: [for (final role in workbenchRoles) DropdownMenuItem(value: role, child: Text(role))],
              onChanged: (value) {
                if (value != null) setState(() => _role = value);
              },
            ),
            const SizedBox(height: 8),
            Text(roleReason(_role), key: const Key('roleReason')),
          ] else
            const Text('通用工作台：按已保存的项目排列，不预填电价。', key: Key('genericWorkbench')),
          const SizedBox(height: 24),
          Text('演示路径', style: Theme.of(context).textTheme.titleMedium),
          const SizedBox(height: 8),
          const Text('这些是功能走查步骤，不是真实用户记录。数字待审核，这里不预填装机容量或电价。'),
          for (final entry in demoJourneys.entries) ...[
            const SizedBox(height: 12),
            Text(entry.key, style: const TextStyle(fontWeight: FontWeight.w700)),
            for (final step in entry.value) Text('· $step'),
          ],
          const SizedBox(height: 24),
          Text('成就与社区', style: Theme.of(context).textTheme.titleMedium),
          const SizedBox(height: 8),
          const Text('成就和社区内容待审核。这里不展示未核实的徽章、折扣或帖子。', key: Key('achievementsEmpty')),
        ],
      ),
    );
  }
}
