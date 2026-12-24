import 'dart:io';

import 'package:flutter/material.dart';
import '../services/api_service.dart';

class FeasibilityExportBar extends StatefulWidget {
  const FeasibilityExportBar({
    super.key,
    required this.project,
    this.exporter,
  });

  final Map<String, dynamic> project;
  final Future<List<int>> Function(Map<String, dynamic> body)? exporter;

  @override
  State<FeasibilityExportBar> createState() => _FeasibilityExportBarState();
}

class _FeasibilityExportBarState extends State<FeasibilityExportBar> {
  String? _message;

  Future<void> _export(String format) async {
    setState(() => _message = null);
    try {
      final body = {...widget.project, 'format': format};
      final bytes = await (widget.exporter ?? ApiService.exportFeasibilityDraft)(body);
      final file = File('${Directory.systemTemp.path}/feasibility-draft.$format');
      await file.writeAsBytes(bytes, flush: true);
      if (!mounted) return;
      setState(() => _message = '已生成可研初稿。本初稿仅供参考，不构成投资建议，不含确定性投资结论');
    } catch (_) {
      if (!mounted) return;
      setState(() => _message = '可研初稿导出没有完成');
    }
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        const Text('本初稿仅供参考，不构成投资建议，不含确定性投资结论'),
        const SizedBox(height: 8),
        Wrap(
          spacing: 8,
          children: [
            OutlinedButton(onPressed: () => _export('docx'), child: const Text('导出可研初稿文档')),
            OutlinedButton(onPressed: () => _export('pdf'), child: const Text('导出可研初稿便携文档')),
          ],
        ),
        if (_message != null) Padding(padding: const EdgeInsets.only(top: 8), child: Text(_message!)),
      ],
    );
  }
}
