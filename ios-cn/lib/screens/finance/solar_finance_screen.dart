import 'package:flutter/material.dart';
import '../../theme/app_theme.dart';
import '../../services/api_service.dart';
import '../../services/solar_finance_wire.dart';
import '../../models/financial_model.dart';
import '../../widgets/bar_chart.dart';
import '../../widgets/reading_column.dart';
import '../../widgets/feasibility_export_bar.dart';
import '../../widgets/sensitivity_panel.dart';

class SolarFinanceScreen extends StatefulWidget {
  const SolarFinanceScreen({super.key});

  @override
  State<SolarFinanceScreen> createState() => _SolarFinanceScreenState();
}

class _SolarFinanceScreenState extends State<SolarFinanceScreen> {
  int _currentStep = 0;
  final _capacityController = TextEditingController(text: '100');
  final _ghiController = TextEditingController(text: '1456.8');
  final _prController = TextEditingController(text: '0.78');
  final _capexController = TextEditingController(text: '48500');
  final _opexController = TextEditingController(text: '287.5');
  final _provinceController = TextEditingController();
  final _electricityController = TextEditingController();
  String? _priceError;
  FinancialModel? _result;
  bool _isCalculating = false;
  Map<String, dynamic>? _sensitivity;
  String? _sensitivityError;
  Map<String, dynamic>? _officeBody;

  @override
  void dispose() {
    _capacityController.dispose();
    _ghiController.dispose();
    _prController.dispose();
    _capexController.dispose();
    _opexController.dispose();
    _provinceController.dispose();
    _electricityController.dispose();
    super.dispose();
  }

  void _calculate() async {
    if (double.tryParse(_electricityController.text) == null) {
      setState(() {
        _priceError = '该省暂无已核验默认电价，请手动填写电价后再测算。';
        _isCalculating = false;
      });
      return;
    }
    setState(() {
      _isCalculating = true;
      _priceError = null;
    });
    try {
      final capMw = double.parse(_capacityController.text);
      final capexTotal = double.parse(_capexController.text);
      final pr = double.parse(_prController.text);
      final opexAnnual = double.parse(_opexController.text);
      final elecPrice = double.parse(_electricityController.text);
      final result = await ApiService.calcSolarFinance(
        legacyParams: {
          'capacityMwp': capMw,
          'ghiAnnual': double.parse(_ghiController.text),
          'pr': pr,
          'capexTotal': capexTotal,
          'opexAnnual': opexAnnual,
          'electricityPrice': elecPrice,
        },
      );
      final apiBody = solarLegacyToApi({
        'capacityMwp': capMw,
        'ghiAnnual': double.parse(_ghiController.text),
        'pr': pr,
        'capexTotal': capexTotal,
        'opexAnnual': opexAnnual,
        'electricityPrice': elecPrice,
      });
      final office = {
        'kind': 'solar',
        'name': '光伏测算项目',
        'province': _provinceController.text.trim(),
        'solar': {
          'capacity_mw': capMw,
          'capex_per_w': apiBody['capex_per_w'],
          'opex_per_kw_yr': apiBody['opex_per_kw_yr'],
          'electricity_price': elecPrice,
          'capacity_factor': apiBody['capacity_factor'],
          'currency': 'CNY',
          'project_life': 25,
        },
      };
      Map<String, dynamic>? sensitivity;
      String? sensitivityError;
      try {
        sensitivity = await ApiService.calcFinanceSensitivity({
          'kind': 'solar',
          ...(office['solar'] as Map<String, dynamic>),
        });
      } catch (_) {
        sensitivityError = '敏感性分析暂时不可用';
      }
      if (!mounted) return;
      final model = FinancialModel.fromJson(result);
      if (!solarMetricsLookReasonable(irrPct: model.irrEquity, lcoe: model.lcoe, npvYuan: model.npv)) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('测算结果超出合理区间，请核对装机容量和投资单位后重试')),
        );
        setState(() => _isCalculating = false);
        return;
      }
      setState(() {
        _result = model;
        _officeBody = office;
        _sensitivity = sensitivity;
        _sensitivityError = sensitivityError;
        _currentStep = 3;
        _isCalculating = false;
      });
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text('计算失败')));
      setState(() => _isCalculating = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text('光伏财务计算')),
      body: ReadingColumn(child: SingleChildScrollView(
        padding: EdgeInsets.all(16),
        child: Column(
          children: [
            _buildStepIndicator(),
            SizedBox(height: 24),
            if (_currentStep == 0) _buildStep1(),
            if (_currentStep == 1) _buildStep2(),
            if (_currentStep == 2) _buildStep3(),
            if (_currentStep == 3 && _result != null) _buildResults(),
            SizedBox(height: 24),
            _buildActionButtons(),
          ],
        ),
      )),
    );
  }

  Widget _buildStepIndicator() {
    final track = Theme.of(context).colorScheme.outlineVariant;
    final children = <Widget>[];
    for (var i = 0; i < 4; i++) {
      final isActive = _currentStep >= i;
      children.add(
        Container(
          width: 40,
          height: 40,
          decoration: BoxDecoration(
            color: isActive ? AppTheme.primaryColor : track,
            shape: BoxShape.circle,
          ),
          child: Center(
            child: Text(
              '${i + 1}',
              style: TextStyle(
                color: isActive ? Colors.white : Color(0xFF94A3B8),
                fontWeight: FontWeight.bold,
              ),
            ),
          ),
        ),
      );
      if (i < 3) {
        children.add(
          Expanded(
            child: Container(
              height: 2,
              color: _currentStep > i ? AppTheme.primaryColor : track,
            ),
          ),
        );
      }
    }
    return Row(children: children);
  }

  Widget _buildStep1() {
    return Card(
      child: Padding(
        padding: EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('项目基础信息', style: Theme.of(context).textTheme.titleMedium),
            SizedBox(height: 16),
            TextField(
              controller: _capacityController,
              decoration: InputDecoration(labelText: '装机容量 (MWp)'),
              keyboardType: TextInputType.numberWithOptions(decimal: true),
            ),
            SizedBox(height: 12),
            TextField(
              controller: _ghiController,
              decoration: InputDecoration(labelText: '年均水平面总辐照量 (kWh/m²)'),
              keyboardType: TextInputType.numberWithOptions(decimal: true),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildStep2() {
    return Card(
      child: Padding(
        padding: EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('性能参数', style: Theme.of(context).textTheme.titleMedium),
            SizedBox(height: 16),
            TextField(
              controller: _prController,
              decoration: InputDecoration(labelText: '性能系数'),
              keyboardType: TextInputType.numberWithOptions(decimal: true),
            ),
            SizedBox(height: 12),
            Text(
              '衰减率: 0.5%/年',
              style: TextStyle(fontSize: 12, color: context.eiMuted),
            ),
            Text(
              '直流/交流容配比: 1.2',
              style: TextStyle(fontSize: 12, color: context.eiMuted),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildStep3() {
    return Card(
      child: Padding(
        padding: EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('成本与电价', style: Theme.of(context).textTheme.titleMedium),
            SizedBox(height: 16),
            TextField(
              controller: _capexController,
              decoration: InputDecoration(labelText: '初始投资总额 (万元)'),
              keyboardType: TextInputType.numberWithOptions(decimal: true),
            ),
            SizedBox(height: 12),
            TextField(
              controller: _opexController,
              decoration: InputDecoration(labelText: '年运维成本 (万元)'),
              keyboardType: TextInputType.numberWithOptions(decimal: true),
            ),
            SizedBox(height: 12),
            TextField(
              controller: _provinceController,
              decoration: const InputDecoration(labelText: '项目所在省份'),
            ),
            SizedBox(height: 12),
            TextField(
              controller: _electricityController,
              decoration: InputDecoration(labelText: '电价 (元/kWh)'),
              keyboardType: TextInputType.numberWithOptions(decimal: true),
            ),
            SizedBox(height: 8),
            Text(
              '未核验省份不会自动填入旧参考电价。请按电费单或合同填写，修改后可重新计算。',
              style: TextStyle(fontSize: 12, color: context.eiMuted, height: 1.4),
            ),
            if (_priceError != null)
              Padding(
                padding: const EdgeInsets.only(top: 8),
                child: Text(_priceError!, style: const TextStyle(color: Color(0xFFB91C1C), fontSize: 13)),
              ),
          ],
        ),
      ),
    );
  }

  Widget _buildResults() {
    return Column(
      children: [
        Text('计算结果', style: Theme.of(context).textTheme.headlineSmall),
        SizedBox(height: 16),
        GridView.count(
          crossAxisCount: 2,
          shrinkWrap: true,
          physics: NeverScrollableScrollPhysics(),
          mainAxisSpacing: 12,
          crossAxisSpacing: 12,
          children: [
            _buildResultCard(
              '内部收益率',
              formatIrrPct(_result!.irrEquity),
              Color(0xFF10B981),
            ),
            _buildResultCard(
              '净现值',
              formatNpvWan(_result!.npv),
              Color(0xFF3B82F6),
            ),
            _buildResultCard(
              '平准化度电成本',
              '¥${_result!.lcoe.toStringAsFixed(4)}/千瓦时',
              Color(0xFFF59E0B),
            ),
            _buildResultCard(
              '投资回收',
              '${_result!.paybackStatic.toStringAsFixed(1)}年',
              Color(0xFF06B6D4),
            ),
          ],
        ),
        SizedBox(height: 24),
        Text(
          '当前电价：${_electricityController.text} 元/千瓦时'
          '${_provinceController.text.trim().isEmpty ? '' : '（省份：${_provinceController.text.trim()}）'}。'
          '来源：用户填写。请核对当地现行电价文件。本结果仅供参考，不构成投资建议。',
          style: TextStyle(fontSize: 12, height: 1.5, color: context.eiMuted),
        ),
        SizedBox(height: 16),
        FeasibilityExportBar(
          project: {
            'name': '光伏测算项目',
            'project_type': '光伏',
            'province': _provinceController.text.trim(),
            'capacity': _capacityController.text.trim(),
            'electricity_price': _electricityController.text.trim(),
            'capex': _capexController.text.trim(),
            'opex': _opexController.text.trim(),
            'metrics': {
              'payback': _result!.paybackStatic,
              'irr': _result!.irrEquity,
              'npv': _result!.npv,
              'lcoe': _result!.lcoe,
            },
          },
          officeBody: _officeBody,
        ),
        SensitivityPanel(data: _sensitivity, error: _sensitivityError),
        SizedBox(height: 16),
        BarChart(
          title: '25年现金流预测',
          values: _result!.annualCashflow.take(10).toList(),
          labels: ['初期', '第1年', '第2年', '第3年', '第4年', '第5年', '第6年', '第7年', '第8年', '第9年'],
          barColor: AppTheme.primaryColor,
          gradientStartColor: AppTheme.primaryColor,
          gradientEndColor: Color(0xFF06B6D4),
        ),
      ],
    );
  }

  Widget _buildResultCard(String label, String value, Color color) {
    return Card(
      elevation: 1,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
      child: Padding(
        padding: EdgeInsets.all(16),
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Text(
              label,
              style: TextStyle(fontSize: 12, color: context.eiMuted),
            ),
            SizedBox(height: 8),
            Text(
              value,
              style: TextStyle(
                fontSize: 18,
                fontWeight: FontWeight.bold,
                color: color,
              ),
              textAlign: TextAlign.center,
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildActionButtons() {
    return Column(
      children: [
        if (_currentStep < 3)
          SizedBox(
            width: double.infinity,
            child: ElevatedButton(
              onPressed: () {
                if (_currentStep < 2) {
                  setState(() => _currentStep++);
                } else {
                  _calculate();
                }
              },
              child: _isCalculating
                  ? SizedBox(
                      height: 20,
                      width: 20,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : Text(_currentStep == 2 ? '计算结果' : '下一步'),
            ),
          ),
        if (_currentStep > 0 && _currentStep < 3)
          Padding(
            padding: EdgeInsets.only(top: 12),
            child: SizedBox(
              width: double.infinity,
              child: OutlinedButton(
                onPressed: () => setState(() => _currentStep--),
                child: Text('上一步'),
              ),
            ),
          ),
      ],
    );
  }
}
