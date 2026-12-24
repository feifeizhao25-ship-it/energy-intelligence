import 'package:flutter/material.dart';

class SiteAssessmentPanel extends StatelessWidget {
  const SiteAssessmentPanel({super.key, required this.data});

  final Map<String, dynamic> data;

  @override
  Widget build(BuildContext context) {
    final location = Map<String, dynamic>.from(data['location'] as Map? ?? {});
    final resource = Map<String, dynamic>.from(data['resource'] as Map? ?? {});
    final tariff = Map<String, dynamic>.from(data['grid_tariff'] as Map? ?? data['gridTariff'] as Map? ?? {});
    final survey = Map<String, dynamic>.from(data['field_survey'] as Map? ?? data['fieldSurvey'] as Map? ?? {});
    return Card(
      color: const Color(0xFFFFF7ED),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              '${data['disclaimer'] ?? '初评结果仅供参考，不构成投资建议或现场勘测结论'}',
              key: const Key('siteAssessmentDisclaimer'),
              style: const TextStyle(fontWeight: FontWeight.w700, color: Color(0xFF9A3412)),
            ),
            const SizedBox(height: 8),
            Text('经纬度：${location['lat']}，${location['lng']}'),
            Text('省市：${location['province'] ?? '未解析'} ${location['city'] ?? ''}'),
            Text('${location['admin_source'] ?? location['adminSource'] ?? ''}'),
            const SizedBox(height: 8),
            if (resource['available'] == true) ...[
              Text('年总水平辐照量：${resource['ghi_annual'] ?? resource['ghiAnnual']} ${resource['ghi_unit'] ?? resource['ghiUnit'] ?? '千瓦时/平方米·年'}'),
              Text('一百米高度年平均风速：${resource['mean_wind_100m'] ?? resource['meanWind100m']} ${resource['wind_unit'] ?? resource['windUnit'] ?? '米/秒'}'),
              Text('数据来源：${resource['source'] ?? ''}'),
              Text('更新日期：${resource['updated_at'] ?? resource['updatedAt'] ?? ''}'),
              Text('${resource['survey_note'] ?? resource['surveyNote'] ?? ''}'),
            ] else
              Text('${resource['message'] ?? '暂无该点资源样本'}'),
            const SizedBox(height: 8),
            Text('电价状态：${tariff['status'] ?? '待审核/请手动输入'}'),
            Text('${tariff['message'] ?? '待审核/请手动输入'}'),
            Text('官方来源：${tariff['source_url'] ?? tariff['sourceUrl'] ?? '无'}'),
            Text('生效日期：${tariff['effective_date'] ?? tariff['effectiveDate'] ?? '未标注'}'),
            const SizedBox(height: 8),
            Text('${survey['message'] ?? '本次初评不含现场勘测数值'}'),
          ],
        ),
      ),
    );
  }
}
