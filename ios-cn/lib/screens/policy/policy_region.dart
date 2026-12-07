import 'package:flutter/material.dart';

String _regionOf(Map<String, dynamic> row) => '${row['region'] ?? row['province'] ?? ''}'.trim();

List<Map<String, dynamic>> policiesForRegion(List<Map<String, dynamic>> rows, String region) {
  final wanted = region.trim();
  if (wanted.isEmpty || wanted == '全部') return rows;
  return rows.where((row) {
    final value = _regionOf(row);
    return value == wanted || (value.isNotEmpty && value.contains(wanted));
  }).toList();
}

List<String> policyRegionOptions(List<Map<String, dynamic>> rows) {
  final names = rows.map(_regionOf).where((value) => value.isNotEmpty).toSet().toList()..sort();
  return names;
}

class PolicyRegionScreen extends StatefulWidget {
  const PolicyRegionScreen({super.key, this.loader});

  final Future<List<Map<String, dynamic>>> Function()? loader;

  @override
  State<PolicyRegionScreen> createState() => _PolicyRegionScreenState();
}

class _PolicyRegionScreenState extends State<PolicyRegionScreen> {
  List<Map<String, dynamic>> _rows = const [];
  String _region = '全部';
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final loader = widget.loader;
    if (loader == null) {
      setState(() => _loading = false);
      return;
    }
    try {
      final rows = await loader();
      if (!mounted) return;
      setState(() {
        _rows = rows;
        _loading = false;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final options = ['全部', ...policyRegionOptions(_rows)];
    final shown = policiesForRegion(_rows, _region);
    return Scaffold(
      appBar: AppBar(title: const Text('政策地区')),
      body: Padding(
        padding: const EdgeInsets.all(16),
        child: _loading
            ? const Center(child: CircularProgressIndicator())
            : Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  DropdownButton<String>(
                    key: const Key('policyRegion'),
                    value: options.contains(_region) ? _region : '全部',
                    items: [for (final name in options) DropdownMenuItem(value: name, child: Text(name))],
                    onChanged: (value) => setState(() => _region = value ?? '全部'),
                  ),
                  const SizedBox(height: 12),
                  if (_rows.isEmpty)
                    const Text('还没有可按地区筛选的已审核政策。', key: Key('policyRegionEmpty'))
                  else if (shown.isEmpty)
                    const Text('这个地区没有已审核政策。', key: Key('policyRegionNone'))
                  else
                    Text('${shown.length} 条', key: const Key('policyRegionCount')),
                ],
              ),
      ),
    );
  }
}
