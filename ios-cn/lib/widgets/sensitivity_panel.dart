import 'package:flutter/material.dart';

/// 与网页同一口径：电价、造价、利用小时数变动后的内部收益率和回收期。
class SensitivityPanel extends StatelessWidget {
  const SensitivityPanel({super.key, required this.data, this.error});

  final Map<String, dynamic>? data;
  final String? error;

  @override
  Widget build(BuildContext context) {
    if (error != null) {
      return Padding(
        padding: const EdgeInsets.only(top: 16),
        child: Text(error!, key: const Key('sensitivityError')),
      );
    }
    if (data == null) return const SizedBox.shrink();
    final scenarios = (data!['scenarios'] as List?) ?? const [];
    return Card(
      key: const Key('sensitivityPanel'),
      margin: const EdgeInsets.only(top: 16),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('敏感性分析', style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: 8),
            Text(
              data!['assumption']?.toString() ?? '各情景只改一项输入，结果来自财务测算接口。',
              style: Theme.of(context).textTheme.bodySmall,
            ),
            const SizedBox(height: 12),
            Table(
              columnWidths: const {
                0: FlexColumnWidth(1.4),
                1: FlexColumnWidth(1),
                2: FlexColumnWidth(1.2),
                3: FlexColumnWidth(1.2),
              },
              children: [
                const TableRow(children: [
                  Padding(padding: EdgeInsets.only(bottom: 8), child: Text('因素')),
                  Padding(padding: EdgeInsets.only(bottom: 8), child: Text('变动')),
                  Padding(padding: EdgeInsets.only(bottom: 8), child: Text('内部收益率')),
                  Padding(padding: EdgeInsets.only(bottom: 8), child: Text('回收期')),
                ]),
                for (final raw in scenarios)
                  TableRow(children: [
                    Padding(padding: const EdgeInsets.symmetric(vertical: 4), child: Text('${(raw as Map)['factor']}')),
                    Padding(padding: const EdgeInsets.symmetric(vertical: 4), child: Text('${raw['change']}')),
                    Padding(
                      padding: const EdgeInsets.symmetric(vertical: 4),
                      child: Text(raw['irr'] == null ? '无唯一解' : '${(raw['irr'] as num).toStringAsFixed(2)}%'),
                    ),
                    Padding(
                      padding: const EdgeInsets.symmetric(vertical: 4),
                      child: Text(raw['payback_years'] == null ? '寿命期内未回收' : '${(raw['payback_years'] as num).toStringAsFixed(1)} 年'),
                    ),
                  ]),
              ],
            ),
            const SizedBox(height: 12),
            for (final raw in scenarios)
              if ((raw as Map)['factor'] != '基准')
                Padding(
                  padding: const EdgeInsets.only(bottom: 6),
                  child: _Bar(
                    label: '${raw['factor']}${raw['change']}',
                    value: (raw['irr'] as num?)?.toDouble(),
                    base: (data!['base'] is Map) ? ((data!['base'] as Map)['irr'] as num?)?.toDouble() : null,
                  ),
                ),
          ],
        ),
      ),
    );
  }
}

class _Bar extends StatelessWidget {
  const _Bar({required this.label, required this.value, required this.base});
  final String label;
  final double? value;
  final double? base;

  @override
  Widget build(BuildContext context) {
    final current = value ?? 0;
    final origin = base ?? 0;
    final max = [current.abs(), origin.abs(), 1.0].reduce((a, b) => a > b ? a : b);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(label, style: Theme.of(context).textTheme.bodySmall),
        const SizedBox(height: 4),
        LinearProgressIndicator(value: (current.abs() / max).clamp(0.0, 1.0)),
      ],
    );
  }
}
