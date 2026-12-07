import 'package:flutter/material.dart';

import '../features/user_rest.dart';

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
      appBar: AppBar(title: const Text('Workbench')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          SwitchListTile(
            key: const Key('rolePersonalization'),
            title: const Text('Arrange by role'),
            subtitle: const Text('Off shows the general workbench'),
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
            const Text('General workbench: saved projects only. Prices are not prefilled.', key: Key('genericWorkbench')),
          const SizedBox(height: 24),
          Text('Demo paths', style: Theme.of(context).textTheme.titleMedium),
          const SizedBox(height: 8),
          const Text('These are walkthrough steps, not records of real people. Figures stay under review and are not prefilled.'),
          for (final entry in demoJourneys.entries) ...[
            const SizedBox(height: 12),
            Text(entry.key, style: const TextStyle(fontWeight: FontWeight.w700)),
            for (final step in entry.value) Text('· $step'),
          ],
          const SizedBox(height: 24),
          const Text('Achievements and community stay under review. Unverified badges and posts are not shown.', key: Key('achievementsEmpty')),
        ],
      ),
    );
  }
}
