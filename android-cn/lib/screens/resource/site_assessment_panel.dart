import 'package:flutter/material.dart';

class SiteAssessmentPanel extends StatelessWidget {
  const SiteAssessmentPanel({super.key, required this.data, this.savedProjects = const []});

  final Map<String, dynamic> data;
  final List<Map<String, dynamic>> savedProjects;

  List<double> _numbers(Object? raw) {
    if (raw is! List) return const [];
    return raw.map((item) => item is num ? item.toDouble() : double.tryParse('$item') ?? 0).toList();
  }

  String _period(Map<String, dynamic> tariff) {
    final summary = '${tariff['period_summary'] ?? tariff['periodSummary'] ?? tariff['windows_note'] ?? tariff['windowsNote'] ?? ''}'.trim();
    if (summary.isNotEmpty) return summary;
    String windows(Object? raw) {
      if (raw is! List) return '';
      return raw.whereType<Map>().map((item) => '${item['start']}:00–${item['end']}:00').join('、');
    }
    final parts = <String>[];
    final peaks = windows(tariff['peaks']);
    final flats = windows(tariff['flats']);
    final valleys = windows(tariff['valleys']);
    final deep = windows(tariff['deep_valleys'] ?? tariff['deepValleys']);
    if (peaks.isNotEmpty) parts.add('峰 $peaks');
    if (flats.isNotEmpty) parts.add('平 $flats');
    if (valleys.isNotEmpty) parts.add('谷 $valleys');
    if (deep.isNotEmpty) parts.add('深谷 $deep');
    return parts.join('；');
  }

  @override
  Widget build(BuildContext context) {
    final location = Map<String, dynamic>.from(data['location'] as Map? ?? {});
    final resource = Map<String, dynamic>.from(data['resource'] as Map? ?? {});
    final tariff = Map<String, dynamic>.from(data['grid_tariff'] as Map? ?? data['gridTariff'] as Map? ?? {});
    final survey = Map<String, dynamic>.from(data['field_survey'] as Map? ?? data['fieldSurvey'] as Map? ?? {});
    final grid = Map<String, dynamic>.from(data['grid_connection'] as Map? ?? data['gridConnection'] as Map? ?? {});
    final land = Map<String, dynamic>.from(data['land_use'] as Map? ?? data['landUse'] as Map? ?? {});
    final nearest = Map<String, dynamic>.from(resource['nearest_sample'] as Map? ?? resource['nearestSample'] as Map? ?? {});
    final monthly = _numbers(resource['monthly_ghi'] ?? resource['monthlyGhi']);
    final windMonthly = _numbers(resource['monthly_wind_100m'] ?? resource['monthlyWind100m']);
    final maxGhi = monthly.isEmpty ? 1.0 : monthly.reduce(mathMax);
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
              if (nearest.isNotEmpty)
                Text('最近样本站：${nearest['province'] ?? ''}${nearest['city'] ?? ''}，距离约 ${nearest['distance_km'] ?? nearest['distanceKm']} 千米'),
              if (monthly.length == 12) ...[
                const SizedBox(height: 8),
                const Text('十二个月辐照'),
                SizedBox(
                  key: const Key('monthlyGhiChart'),
                  height: 72,
                  child: Row(
                    crossAxisAlignment: CrossAxisAlignment.end,
                    children: [
                      for (var i = 0; i < monthly.length; i++)
                        Expanded(
                          child: Padding(
                            padding: const EdgeInsets.symmetric(horizontal: 1),
                            child: Column(
                              mainAxisAlignment: MainAxisAlignment.end,
                              children: [
                                Container(height: 8 + 48 * (monthly[i] / maxGhi), color: const Color(0xFFF59E0B)),
                                Text('${i + 1}', style: const TextStyle(fontSize: 10)),
                              ],
                            ),
                          ),
                        ),
                    ],
                  ),
                ),
              ],
              if (windMonthly.length == 12)
                Text('月平均风速范围：${windMonthly.reduce(mathMin)}–${windMonthly.reduce(mathMax)} ${resource['wind_unit'] ?? resource['windUnit'] ?? '米/秒'}'),
              Text('数据来源：${resource['source'] ?? ''}'),
              Text('更新日期：${resource['updated_at'] ?? resource['updatedAt'] ?? ''}'),
              Text('${resource['survey_note'] ?? resource['surveyNote'] ?? '参考级数据，非现场勘测'}'),
            ] else
              Text('${resource['message'] ?? '暂无该点资源样本'}'),
            const SizedBox(height: 8),
            Text('电网接入：${grid['message'] ?? '暂无合规数据源'}'),
            Text('用地红线：${land['message'] ?? '暂无合规数据源'}'),
            Text('电价状态：${tariff['status'] ?? '待审核/请手动输入'}'),
            Text('${tariff['message'] ?? '待审核/请手动输入'}'),
            Text('分时时段：${_period(tariff).isEmpty ? '待审核/请手动输入' : _period(tariff)}'),
            Text('官方来源：${tariff['source_url'] ?? tariff['sourceUrl'] ?? '无'}'),
            Text('生效日期：${tariff['effective_date'] ?? tariff['effectiveDate'] ?? '未标注'}'),
            const SizedBox(height: 8),
            if (savedProjects.isEmpty)
              const Text('已保存项目：登录后显示已保存坐标，缺坐标的项目不标点。')
            else
              ...savedProjects.map((item) => Text('已保存项目：${item['name']}（${item['lat']}，${item['lng']}）')),
            const SizedBox(height: 8),
            Text('${survey['message'] ?? '本次初评不含现场勘测数值'}'),
          ],
        ),
      ),
    );
  }
}

double mathMax(double a, double b) => a > b ? a : b;
double mathMin(double a, double b) => a < b ? a : b;
