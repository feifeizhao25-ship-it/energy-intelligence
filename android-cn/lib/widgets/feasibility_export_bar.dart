import 'dart:io';

import 'package:flutter/material.dart';
import '../services/api_service.dart';

class FeasibilityExportBar extends StatefulWidget {
  const FeasibilityExportBar({
    super.key,
    required this.project,
    this.exporter,
    this.officeExporter,
    this.officeBody,
  });

  final Map<String, dynamic> project;
  final Future<List<int>> Function(Map<String, dynamic> body)? exporter;
  final Future<List<int>> Function(Map<String, dynamic> body)? officeExporter;
  final Map<String, dynamic>? officeBody;

  @override
  State<FeasibilityExportBar> createState() => _FeasibilityExportBarState();
}

class _FeasibilityExportBarState extends State<FeasibilityExportBar> {
  String? _message;

  Future<void> _exportOffice(String format) async {
    setState(() => _message = null);
    try {
      final body = {
        'format': format,
        ...?widget.officeBody,
      };
      await (widget.officeExporter ?? ApiService.exportOfficeFile)(body);
      if (!mounted) return;
      setState(() => _message = '已生成测算文件。AI 辅助生成，仅供前期测算参考');
    } catch (_) {
      if (!mounted) return;
      setState(() => _message = '测算表格导出没有完成，请确认当前套餐包含该格式');
    }
  }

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
            if (widget.officeBody != null) ...[
              OutlinedButton(onPressed: () => _exportOffice('xlsx'), child: const Text('导出测算表格')),
              OutlinedButton(onPressed: () => _exportOffice('pptx'), child: const Text('导出测算演示稿')),
            ],
          ],
        ),
        const Padding(
          padding: EdgeInsets.only(top: 8),
          child: Text('AI 辅助生成，仅供前期测算参考'),
        ),
        if (_message != null) Padding(padding: const EdgeInsets.only(top: 8), child: Text(_message!)),
      ],
    );
  }
}
