import 'package:flutter/material.dart';
import '../../theme/app_theme.dart';
import '../../services/api_service.dart';
import '../../models/resource_assessment.dart';
import '../../widgets/site_score_card.dart';
import '../../widgets/bar_chart.dart';
import 'assessment_map_picker.dart';
import 'resource_map.dart';

class SolarResourceScreen extends StatefulWidget {
  const SolarResourceScreen({super.key, this.mapStatusLoader, this.tileBuilder});

  final Future<Map<String, dynamic>> Function()? mapStatusLoader;
  final ResourceTileBuilder? tileBuilder;

  @override
  State<SolarResourceScreen> createState() => _SolarResourceScreenState();
}

class _SolarResourceScreenState extends State<SolarResourceScreen> {
  final _latController = TextEditingController();
  final _lngController = TextEditingController();
  ResourceAssessment? _result;
  bool _isLoading = false;

  @override
  void dispose() {
    _latController.dispose();
    _lngController.dispose();
    super.dispose();
  }

  void _handleQuery() async {
    if (_latController.text.isEmpty || _lngController.text.isEmpty) {
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text('请输入经纬度')));
      return;
    }

    setState(() => _isLoading = true);
    try {
      final result = await ApiService.getSolarResource(
        double.parse(_latController.text),
        double.parse(_lngController.text),
      );
      if (!mounted) return;
      setState(() {
        _result = ResourceAssessment.fromJson(result);
        _isLoading = false;
      });
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text('查询失败')));
      setState(() => _isLoading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text('光伏资源评估')),
      body: SingleChildScrollView(
        padding: EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Card(
              child: Padding(
                padding: EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      '定位位置',
                      style: Theme.of(context).textTheme.titleMedium,
                    ),
                    SizedBox(height: 12),
                    AssessmentMapPicker(
                      latController: _latController,
                      lngController: _lngController,
                      statusLoader: widget.mapStatusLoader,
                      tileBuilder: widget.tileBuilder,
                    ),
                    SizedBox(height: 12),
                    TextField(
                      key: const Key('solarLat'),
                      controller: _latController,
                      decoration: InputDecoration(
                        labelText: '纬度 (例: 37.5273)',
                        prefixIcon: Icon(Icons.location_on),
                      ),
                      keyboardType: TextInputType.numberWithOptions(
                        decimal: true,
                      ),
                    ),
                    SizedBox(height: 12),
                    TextField(
                      controller: _lngController,
                      decoration: InputDecoration(
                        labelText: '经度 (例: 116.3004)',
                        prefixIcon: Icon(Icons.location_on),
                      ),
                      keyboardType: TextInputType.numberWithOptions(
                        decimal: true,
                      ),
                    ),
                    SizedBox(height: 16),
                    ExpansionTile(
                      title: Text(
                        '高级选项',
                        style: TextStyle(
                          fontSize: 14,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                      children: [
                        Column(
                          children: [
                            Text(
                              '组件类型: 单晶硅',
                              style: TextStyle(
                                fontSize: 12,
                                color: context.eiMuted,
                              ),
                            ),
                            Text(
                              '倾角: 优化角',
                              style: TextStyle(
                                fontSize: 12,
                                color: context.eiMuted,
                              ),
                            ),
                          ],
                        ),
                      ],
                    ),
                    SizedBox(height: 16),
                    SizedBox(
                      width: double.infinity,
                      child: ElevatedButton(
                        onPressed: _isLoading ? null : _handleQuery,
                        child: _isLoading
                            ? SizedBox(
                                height: 20,
                                width: 20,
                                child: CircularProgressIndicator(
                                  strokeWidth: 2,
                                ),
                              )
                            : Text('查询评估'),
                      ),
                    ),
                  ],
                ),
              ),
            ),
            if (_isLoading)
              Padding(
                padding: EdgeInsets.symmetric(vertical: 32),
                child: Center(child: CircularProgressIndicator()),
              ),
            if (_result != null) ...[
              SizedBox(height: 24),
              SiteScoreCard(
                score: _result!.siteScore,
                grade: _result!.siteGrade,
                gradeColor: _convertGradeColor(_result!.siteGrade),
                recommendation: _result!.recommendation,
              ),
              SizedBox(height: 24),
              Text('资源数据', style: Theme.of(context).textTheme.headlineSmall),
              SizedBox(height: 12),
              GridView.count(
                crossAxisCount: 2,
                shrinkWrap: true,
                physics: NeverScrollableScrollPhysics(),
                mainAxisSpacing: 12,
                crossAxisSpacing: 12,
                children: [
                  _buildDataCard(
                    '水平面总辐照量',
                    _result!.ghiAnnual.toStringAsFixed(1),
                    'kWh/m²',
                  ),
                  _buildDataCard(
                    '直射辐照量',
                    _result!.dniAnnual.toStringAsFixed(1),
                    'kWh/m²',
                  ),
                  _buildDataCard(
                    '风速年均',
                    _result!.windSpeedAnnual.toStringAsFixed(2),
                    'm/s',
                  ),
                  _buildDataCard(
                    '温度年均',
                    _result!.annualTemperature == null
                        ? '—'
                        : _result!.annualTemperature!.toStringAsFixed(1),
                    '°C',
                  ),
                ],
              ),
              SizedBox(height: 24),
              BarChart(
                title: '月均水平面总辐照量分布',
                values: _result!.ghiMonthly,
                labels: [
                  '1',
                  '2',
                  '3',
                  '4',
                  '5',
                  '6',
                  '7',
                  '8',
                  '9',
                  '10',
                  '11',
                  '12',
                ],
                barColor: AppTheme.primaryColor,
                gradientStartColor: Color(0xFFFCD34D),
                gradientEndColor: Color(0xFFF97316),
              ),
              if (_result!.temperatureMonthly.isNotEmpty) ...[
              SizedBox(height: 24),
              BarChart(
                title: '月均温度',
                values: _result!.temperatureMonthly,
                labels: [
                  '1',
                  '2',
                  '3',
                  '4',
                  '5',
                  '6',
                  '7',
                  '8',
                  '9',
                  '10',
                  '11',
                  '12',
                ],
                barColor: Color(0xFFF59E0B),
              ),
              ],
            ],
          ],
        ),
      ),
    );
  }

  Widget _buildDataCard(String label, String value, String unit) {
    return Card(
      child: Padding(
        padding: EdgeInsets.all(12),
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Text(
              label,
              style: TextStyle(fontSize: 12, color: context.eiMuted),
            ),
            SizedBox(height: 6),
            Row(
              mainAxisAlignment: MainAxisAlignment.center,
              crossAxisAlignment: CrossAxisAlignment.baseline,
              textBaseline: TextBaseline.alphabetic,
              children: [
                Text(
                  value,
                  style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
                ),
                SizedBox(width: 4),
                Text(
                  unit,
                  style: TextStyle(fontSize: 11, color: context.eiMuted),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  // 后端给的是 I/II/III/IV 类（I 最好），旧版 A/B/C/D 也认；没有级别（「—」）用灰色，不当成差或好。
  Color _convertGradeColor(String grade) {
    switch (grade) {
      case 'A':
      case 'I':
        return Color(0xFF10B981);
      case 'B':
      case 'II':
        return Color(0xFF3B82F6);
      case 'C':
      case 'III':
        return Color(0xFFF59E0B);
      case 'D':
      case 'IV':
        return Color(0xFFEF4444);
      default:
        return Color(0xFF6B7280);
    }
  }
}
