import 'package:flutter/material.dart';
import '../../widgets/photo_widgets.dart';
import '../../services/api_service.dart';

class PolicyAlertsScreen extends StatefulWidget {
  const PolicyAlertsScreen({super.key, this.loader, this.subscriber});

  final Future<Map<String, dynamic>> Function()? loader;
  final Future<Map<String, dynamic>> Function(String province, String tech)? subscriber;

  @override
  State<PolicyAlertsScreen> createState() => _PolicyAlertsScreenState();
}

class _PolicyAlertsScreenState extends State<PolicyAlertsScreen> {
  final _province = TextEditingController(text: '江苏');
  String _tech = '光伏';
  String? _message;
  Map<String, dynamic>? _data;
  bool _loading = true;

  static const _techs = ['光伏', '储能', '风电', '电价政策'];

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    _province.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    try {
      final data = await (widget.loader ?? ApiService.getPolicyAlerts)();
      if (!mounted) return;
      setState(() {
        _data = data;
        _loading = false;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _message = '预警列表暂时不可用';
        _loading = false;
      });
    }
  }

  Future<void> _subscribe() async {
    try {
      await (widget.subscriber ?? ApiService.subscribePolicyAlert)(_province.text.trim(), _tech);
      if (!mounted) return;
      setState(() => _message = '已订阅${_province.text.trim()}$_tech');
      await _load();
    } catch (_) {
      if (!mounted) return;
      setState(() => _message = '订阅没有完成');
    }
  }

  @override
  Widget build(BuildContext context) {
    final policy = Map<String, dynamic>.from(_data?['policy'] as Map? ?? _data?['data'] as Map? ?? {});
    final subscriptions = List<Map<String, dynamic>>.from(policy['subscriptions'] as List? ?? []);
    final changes = List<Map<String, dynamic>>.from(policy['changes'] as List? ?? []);
    final empty = '${policy['empty_message'] ?? policy['emptyMessage'] ?? '暂无新增真实政策变更。可继续管理订阅，系统不会编造发文或红头文件。'}';
    return Scaffold(
      appBar: AppBar(title: const Text('政策变更预警')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          const Text('按省份和技术方向订阅。只有已发布的真实变更才会展示条款差异。'),
          const SizedBox(height: 12),
          TextField(controller: _province, decoration: const InputDecoration(labelText: '省份')),
          const SizedBox(height: 8),
          Wrap(
            spacing: 8,
            children: [
              for (final item in _techs)
                ChoiceChip(label: Text(item), selected: _tech == item, onSelected: (_) => setState(() => _tech = item)),
            ],
          ),
          const SizedBox(height: 12),
          FilledButton(onPressed: _subscribe, child: const Text('订阅')),
          if (_message != null) Padding(padding: const EdgeInsets.only(top: 8), child: Text(_message!)),
          const SizedBox(height: 16),
          const Text('订阅管理', style: TextStyle(fontWeight: FontWeight.w700)),
          if (subscriptions.isEmpty) const Text('还没有订阅。'),
          for (final row in subscriptions) Text('${row['province']} · ${row['tech'] ?? row['topic'] ?? ''}'),
          const SizedBox(height: 16),
          if (_loading) const LinearProgressIndicator(),
          if (!_loading && changes.isEmpty)
            EnEmptyState(
              key: const Key('policyAlertEmpty'),
              asset: 'assets/images/energy_empty_policy_alerts.jpg',
              title: '暂无新增政策变更',
              message: empty,
            ),
          for (final item in changes) ...[
            Text('${item['title'] ?? ''}', style: const TextStyle(fontWeight: FontWeight.w700)),
            Text('生效日期：${item['effective_date'] ?? item['effectiveDate'] ?? '未标注'}'),
            Text('官方原文：${item['source_url'] ?? item['sourceUrl'] ?? item['source_url_note'] ?? '官方原文链接暂未入库'}'),
            Text('${(item['diff'] as Map?)?['summary'] ?? ''}'),
          ],
        ],
      ),
    );
  }
}
