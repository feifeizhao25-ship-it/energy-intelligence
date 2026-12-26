import 'package:flutter/material.dart';
import '../../theme/app_theme.dart';
import '../../widgets/bar_chart.dart';
import '../../services/api_service.dart';
import '../../widgets/feasibility_export_bar.dart';
import '../../widgets/reading_column.dart';
import '../../widgets/sensitivity_panel.dart';

class StorageFinanceScreen extends StatefulWidget {
  const StorageFinanceScreen({super.key});

  @override
  State<StorageFinanceScreen> createState() => _StorageFinanceScreenState();
}

class _StorageFinanceScreenState extends State<StorageFinanceScreen> {
  final _powerController = TextEditingController(text: '100');
  final _capacityController = TextEditingController(text: '200');
  final _cyclesController = TextEditingController(text: '300');
  final _provinceController = TextEditingController();
  final _peakPriceController = TextEditingController();
  final _valleyPriceController = TextEditingController();
  String? _priceError;
  final _capexController = TextEditingController(text: '150');
  bool _isCalculating = false;
  Map<String, dynamic>? _result;
  Map<String, dynamic>? _sensitivity;
  String? _sensitivityError;
  Map<String, dynamic>? _officeBody;

  @override
  void dispose() {
    _powerController.dispose();
    _capacityController.dispose();
    _cyclesController.dispose();
    _provinceController.dispose();
    _peakPriceController.dispose();
    _valleyPriceController.dispose();
    _capexController.dispose();
    super.dispose();
  }

  void _calculate() async {
    final peak = double.tryParse(_peakPriceController.text);
    final valley = double.tryParse(_valleyPriceController.text);
    if (peak == null || valley == null) {
      setState(() => _priceError = '该省暂无已核验默认电价，请手动填写峰时、谷时电价后再测算。');
      return;
    }
    setState(() {
      _isCalculating = true;
      _priceError = null;
    });
    try {
      final response = await ApiService.calcStorageFinance(
        powerMw: double.parse(_powerController.text),
        capacityMwh: double.parse(_capacityController.text),
        cyclesPerYear: double.parse(_cyclesController.text),
        peakPricePerMwh: double.parse(_peakPriceController.text) * 1000,
        offpeakPricePerMwh: double.parse(_valleyPriceController.text) * 1000,
        capexPerKwh: double.parse(_capexController.text) * 10,
      );
      if (!mounted) return;
      final office = {
        'kind': 'storage',
        'name': '储能测算项目',
        'storage': {
          'power_mw': double.parse(_powerController.text),
          'capacity_mwh': double.parse(_capacityController.text),
          'cycles_per_year': double.parse(_cyclesController.text),
          'peak_price_per_mwh': double.parse(_peakPriceController.text) * 1000,
          'offpeak_price_per_mwh': double.parse(_valleyPriceController.text) * 1000,
          'capex_per_kwh': double.parse(_capexController.text) * 10,
          'currency': 'CNY',
        },
      };
      Map<String, dynamic>? sensitivity;
      String? sensitivityError;
      try {
        sensitivity = await ApiService.calcFinanceSensitivity({
          'kind': 'storage',
          ...(office['storage'] as Map<String, dynamic>),
        });
      } catch (_) {
        sensitivityError = '敏感性分析暂时不可用';
      }
      if (!mounted) return;
      setState(() {
        _result = {
          'irr': (response['irr'] as num).toDouble(),
          'annualRevenue':
              (response['annual_revenue'] as num).toDouble() / 10000,
          'annualArbitrage': (response['annual_discharged_mwh'] as num)
              .toDouble(),
          'payback': (response['payback_years'] as num).toDouble(),
          'totalCapex': (response['total_capex'] as num).toDouble() / 10000,
          'cashflows': ((response['cashflows'] as List?) ?? const [])
              .map((value) => (value as num).toDouble() / 10000)
              .toList(),
          'assumptionVersion': response['assumption_version'],
        };
        _officeBody = office;
        _sensitivity = sensitivity;
        _sensitivityError = sensitivityError;
      });
    } catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(error is ApiException ? error.message : '储能测算服务暂时不可用'),
        ),
      );
    } finally {
      if (mounted) setState(() => _isCalculating = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: Text('储能财务分析'),
        backgroundColor: const Color(0xFF1D4ED8),
        foregroundColor: Colors.white,
      ),
      body: ReadingColumn(child: SingleChildScrollView(
        padding: EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // Key parameters
            _buildSectionTitle('储能系统参数'),
            SizedBox(height: 16),
            _buildTextField('额定功率 (MW)', _powerController, 'MW'),
            SizedBox(height: 12),
            _buildTextField('额定容量 (MWh)', _capacityController, 'MWh'),
            SizedBox(height: 12),
            _buildTextField('年充放电次数', _cyclesController, '次/年'),
            SizedBox(height: 24),
            _buildSectionTitle('峰谷电价'),
            SizedBox(height: 16),
            _buildTextField('项目所在省份', _provinceController, ''),
            SizedBox(height: 12),
            _buildTextField('峰时电价 (元/kWh)', _peakPriceController, '元/kWh'),
            SizedBox(height: 12),
            _buildTextField('谷时电价 (元/kWh)', _valleyPriceController, '元/kWh'),
            SizedBox(height: 8),
            Text(
              '未核验省份不会自动填入旧参考电价。请按电费单或合同填写；修改后可再次计算。',
              style: TextStyle(fontSize: 12, color: context.eiMuted, height: 1.4),
            ),
            if (_priceError != null) ...[
              SizedBox(height: 8),
              Text(_priceError!, style: const TextStyle(color: Color(0xFFB91C1C), fontSize: 13)),
            ],
            SizedBox(height: 24),
            _buildSectionTitle('投资参数'),
            SizedBox(height: 16),
            _buildTextField('单位投资成本 (万元/MWh)', _capexController, '万元/MWh'),
            SizedBox(height: 24),

            SizedBox(
              width: double.infinity,
              child: ElevatedButton(
                onPressed: _isCalculating ? null : _calculate,
                style: ElevatedButton.styleFrom(
                  backgroundColor: Color(0xFF8B5CF6),
                  foregroundColor: Colors.white,
                  padding: EdgeInsets.symmetric(vertical: 16),
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(8),
                  ),
                ),
                child: _isCalculating
                    ? Row(
                        mainAxisAlignment: MainAxisAlignment.center,
                        children: [
                          SizedBox(
                            width: 20,
                            height: 20,
                            child: CircularProgressIndicator(
                              color: Colors.white,
                              strokeWidth: 2,
                            ),
                          ),
                          SizedBox(width: 12),
                          Text('计算中...'),
                        ],
                      )
                    : Text(
                        '计算储能收益',
                        style: TextStyle(
                          fontSize: 16,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
              ),
            ),

            if (_result != null) ...[
              SizedBox(height: 32),
              _buildSectionTitle('储能收益分析结果'),
              SizedBox(height: 16),
              _buildResultCards(),
              SizedBox(height: 16),
              Text(
                '当前电价：峰 ${_peakPriceController.text} 元/千瓦时，谷 ${_valleyPriceController.text} 元/千瓦时'
                '${_provinceController.text.trim().isEmpty ? '' : '（省份：${_provinceController.text.trim()}）'}。'
                '来源：用户填写。生效日期以当地现行文件为准。本结果仅供参考，不构成投资建议。',
                style: TextStyle(fontSize: 12, height: 1.5, color: context.eiMuted),
              ),
              SizedBox(height: 24),
              Text(
                '10年现金流 (万元)',
                style: TextStyle(
                  fontWeight: FontWeight.bold,
                  color: Theme.of(context).colorScheme.onSurface,
                ),
              ),
              SizedBox(height: 12),
              SizedBox(
                height: 200,
                child: BarChart(
                  values: (_result!['cashflows'] as List<dynamic>)
                      .map((e) => (e as double))
                      .toList(),
                  labels: List.generate(10, (i) => '第${i + 1}年'),
                  barColor: Color(0xFF8B5CF6),
                ),
              ),
              FeasibilityExportBar(
                project: {
                  'name': '储能测算项目',
                  'project_type': '储能',
                  'capacity': _capacityController.text.trim(),
                },
                officeBody: _officeBody,
              ),
              SensitivityPanel(data: _sensitivity, error: _sensitivityError),
            ],
          ],
        ),
      )),
    );
  }

  Widget _buildSectionTitle(String title) {
    return Text(
      title,
      style: TextStyle(
        fontSize: 16,
        fontWeight: FontWeight.bold,
        color: Theme.of(context).colorScheme.onSurface,
      ),
    );
  }

  Widget _buildTextField(
    String label,
    TextEditingController controller,
    String suffix,
  ) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          label,
          style: TextStyle(
            fontSize: 13,
            color: context.eiMuted,
            fontWeight: FontWeight.w500,
          ),
        ),
        SizedBox(height: 6),
        TextField(
          controller: controller,
          keyboardType: TextInputType.number,
          decoration: InputDecoration(
            border: OutlineInputBorder(borderRadius: BorderRadius.circular(8)),
            contentPadding: EdgeInsets.symmetric(horizontal: 12, vertical: 10),
            suffixText: suffix,
          ),
        ),
      ],
    );
  }

  Widget _buildResultCards() {
    final items = [
      {
        'label': '项目内部收益率',
        'value': '${(_result!['irr'] as double).toStringAsFixed(2)}%',
        'color': Color(0xFF059669),
      },
      {
        'label': '年套利收益',
        'value':
            '${(_result!['annualRevenue'] as double).toStringAsFixed(0)} 万元',
        'color': Color(0xFF8B5CF6),
      },
      {
        'label': '峰谷套利量',
        'value':
            '${(_result!['annualArbitrage'] as double).toStringAsFixed(0)} MWh/年',
        'color': Color(0xFF0891B2),
      },
      {
        'label': '投资回收期',
        'value': '${(_result!['payback'] as double).toStringAsFixed(1)} 年',
        'color': Color(0xFFEA580C),
      },
      {
        'label': '总投资额',
        'value': '${(_result!['totalCapex'] as double).toStringAsFixed(0)} 万元',
        'color': Color(0xFF64748B),
      },
    ];

    return GridView.count(
      crossAxisCount: 2,
      shrinkWrap: true,
      physics: NeverScrollableScrollPhysics(),
      mainAxisSpacing: 12,
      crossAxisSpacing: 12,
      childAspectRatio: 1.8,
      children: items
          .map(
            (item) => Container(
              padding: EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: (item['color'] as Color).withValues(alpha: 0.08),
                border: Border.all(
                  color: (item['color'] as Color).withValues(alpha: 0.3),
                ),
                borderRadius: BorderRadius.circular(12),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  Text(
                    item['label'] as String,
                    style: TextStyle(fontSize: 11, color: context.eiMuted),
                  ),
                  SizedBox(height: 6),
                  Text(
                    item['value'] as String,
                    style: TextStyle(
                      fontSize: 14,
                      fontWeight: FontWeight.bold,
                      color: item['color'] as Color,
                    ),
                  ),
                ],
              ),
            ),
          )
          .toList(),
    );
  }
}
