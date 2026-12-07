import 'package:flutter/material.dart';
import '../../services/api_service.dart';
import '../../theme/app_theme.dart';
import '../../widgets/bar_chart.dart';
import '../../widgets/reading_column.dart';
import 'global_solar_finance.dart';

class SolarFinanceScreen extends StatefulWidget {
  const SolarFinanceScreen({super.key, this.calculate, this.initialStep = 0});

  /// Sends the engine body. Tests inject this. The screen does not compute IRR itself.
  final Future<Map<String, dynamic>> Function(Map<String, dynamic> body)? calculate;
  final int initialStep;

  @override
  State<SolarFinanceScreen> createState() => _SolarFinanceScreenState();
}

class _SolarFinanceScreenState extends State<SolarFinanceScreen> {
  late int _currentStep = widget.initialStep;
  final _capacityCtrl = TextEditingController(text: '100');
  final _capexCtrl = TextEditingController(text: '1.2');
  final _opexCtrl = TextEditingController(text: '15');
  final _priceCtrl = TextEditingController(text: '80');
  final _itcCtrl = TextEditingController(text: '30');
  final _pricingCtrl = TextEditingController(text: 'Fixed');
  final _debtCtrl = TextEditingController(text: '60');
  final _interestCtrl = TextEditingController(text: '5');
  final _taxCtrl = TextEditingController(text: '25');

  SolarFinanceFigures? _figures;
  String? _error;
  bool _busy = false;

  @override
  void dispose() {
    _capacityCtrl.dispose();
    _capexCtrl.dispose();
    _opexCtrl.dispose();
    _priceCtrl.dispose();
    _itcCtrl.dispose();
    _pricingCtrl.dispose();
    _debtCtrl.dispose();
    _interestCtrl.dispose();
    _taxCtrl.dispose();
    super.dispose();
  }

  double? _read(TextEditingController controller) => double.tryParse(controller.text.trim());

  Future<Map<String, dynamic>> _post(Map<String, dynamic> body) {
    return ApiService.calcSolarFinance(
      capacityMw: (body['capacity_mw'] as num).toDouble(),
      capexPerW: (body['capex_per_w'] as num).toDouble(),
      opexPerKwYr: (body['opex_per_kw_yr'] as num).toDouble(),
      electricityPrice: (body['electricity_price'] as num).toDouble(),
      itcRate: (body['itc_rate'] as num).toDouble(),
      debtRatio: (body['debt_ratio'] as num).toDouble(),
      interestRate: (body['interest_rate'] as num).toDouble(),
      taxRate: (body['tax_rate'] as num).toDouble(),
      projectLife: body['project_life'] as int,
      currency: body['currency'] as String,
      electricityPriceUnit: body['electricity_price_unit'] as String,
    );
  }

  Future<void> _calculate() async {
    final capacity = _read(_capacityCtrl);
    final capex = _read(_capexCtrl);
    final opex = _read(_opexCtrl);
    final price = _read(_priceCtrl);
    final itc = _read(_itcCtrl);
    final debtRatio = _read(_debtCtrl);
    final interestRate = _read(_interestCtrl);
    final taxRate = _read(_taxCtrl);
    if (capacity == null || capex == null || opex == null || price == null ||
        itc == null || debtRatio == null || interestRate == null || taxRate == null ||
        capacity <= 0 || capex <= 0 || opex <= 0 || price <= 0) {
      setState(() => _error = 'Enter capacity, cost and price as positive numbers.');
      return;
    }
    final body = globalSolarFinanceBody(
      capacityMw: capacity,
      capexUsdPerW: capex,
      opexUsdPerKwYear: opex,
      priceUsdPerMwh: price,
      itcPercent: itc,
      debtPercent: debtRatio,
      interestPercent: interestRate,
      taxPercent: taxRate,
    );
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      final response = await (widget.calculate ?? _post)(body);
      if (!mounted) return;
      setState(() {
        _figures = solarFinanceFigures(response);
        _busy = false;
      });
    } on ApiException catch (error) {
      if (!mounted) return;
      setState(() {
        _figures = null;
        _error = error.message;
        _busy = false;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _figures = null;
        _error = 'The finance service did not return a model. No local estimate was used.';
        _busy = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Solar Financial Model'),
        elevation: 0,
        backgroundColor: context.eiCard,
        foregroundColor: context.eiBody,
      ),
      body: ReadingColumn(child: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Stepper(
              currentStep: _currentStep,
              onStepContinue: _busy
                  ? null
                  : _currentStep < 3
                  ? () => setState(() => _currentStep++)
                  : () { _calculate(); },
              onStepCancel: _currentStep > 0
                  ? () => setState(() => _currentStep--)
                  : null,
              controlsBuilder: (context, details) {
                return Padding(
                  padding: const EdgeInsets.only(top: 16),
                  child: Row(
                    children: [
                      ElevatedButton(
                        key: Key(details.stepIndex == 3 ? 'solarFinanceCalculate' : 'solarFinanceContinue${details.stepIndex}'),
                        onPressed: details.onStepContinue,
                        child: Text(
                          _busy ? 'Calculating' : _currentStep == 3 ? 'Calculate' : 'Continue',
                        ),
                      ),
                      if (details.onStepCancel != null) ...[
                        const SizedBox(width: 8),
                        OutlinedButton(
                          onPressed: details.onStepCancel,
                          child: const Text('Back'),
                        ),
                      ],
                    ],
                  ),
                );
              },
              steps: [
                Step(
                  title: const Text('Project Parameters'),
                  isActive: _currentStep >= 0,
                  content: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      TextField(
                        controller: _capacityCtrl,
                        keyboardType: TextInputType.number,
                        decoration: const InputDecoration(
                          labelText: 'Capacity (MW)',
                          hintText: '100',
                        ),
                      ),
                      const SizedBox(height: 12),
                      TextField(
                        controller: _capexCtrl,
                        keyboardType: TextInputType.number,
                        decoration: const InputDecoration(
                          labelText: r'CapEx ($/W)',
                          hintText: '1.2',
                        ),
                      ),
                      const SizedBox(height: 12),
                      TextField(
                        controller: _opexCtrl,
                        keyboardType: TextInputType.number,
                        decoration: const InputDecoration(
                          labelText: r'OpEx ($/kW/yr)',
                          hintText: '15',
                        ),
                      ),
                    ],
                  ),
                ),
                Step(
                  title: const Text('Revenue & Incentives'),
                  isActive: _currentStep >= 1,
                  content: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      TextField(
                        controller: _priceCtrl,
                        keyboardType: TextInputType.number,
                        decoration: const InputDecoration(
                          labelText: 'Electricity Price (\$/MWh)',
                          hintText: '80',
                        ),
                      ),
                      const SizedBox(height: 12),
                      TextField(
                        controller: _itcCtrl,
                        keyboardType: TextInputType.number,
                        decoration: const InputDecoration(
                          labelText: 'ITC Rate (%)',
                          hintText: '30',
                        ),
                      ),
                      const SizedBox(height: 12),
                      TextField(
                        controller: _pricingCtrl,
                        readOnly: true,
                        decoration: const InputDecoration(
                          labelText: 'Pricing Structure',
                          hintText: 'Fixed',
                        ),
                      ),
                    ],
                  ),
                ),
                Step(
                  title: const Text('Financing'),
                  isActive: _currentStep >= 2,
                  content: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      TextField(
                        controller: _debtCtrl,
                        keyboardType: TextInputType.number,
                        decoration: const InputDecoration(
                          labelText: 'Debt Ratio (%)',
                          hintText: '60',
                        ),
                      ),
                      const SizedBox(height: 12),
                      TextField(
                        controller: _interestCtrl,
                        keyboardType: TextInputType.number,
                        decoration: const InputDecoration(
                          labelText: 'Interest Rate (%)',
                          hintText: '5',
                        ),
                      ),
                      const SizedBox(height: 12),
                      TextField(
                        controller: _taxCtrl,
                        keyboardType: TextInputType.number,
                        decoration: const InputDecoration(
                          labelText: 'Tax Rate (%)',
                          hintText: '25',
                        ),
                      ),
                    ],
                  ),
                ),
                Step(
                  title: const Text('Review Results'),
                  isActive: _currentStep >= 3,
                  content: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      if (_error != null)
                        Padding(
                          padding: const EdgeInsets.only(bottom: 12),
                          child: Text(_error!, key: const Key('solarFinanceError')),
                        ),
                      if (_figures != null) ...[
                        Row(
                          children: [
                            Expanded(
                              child: _ResultCard(
                                label: 'IRR',
                                value: _figures!.irr,
                                color: const Color(0xFF34D399),
                              ),
                            ),
                            const SizedBox(width: 12),
                            Expanded(
                              child: _ResultCard(
                                label: 'NPV',
                                value: _figures!.npv,
                                color: const Color(0xFF60A5FA),
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 12),
                        Row(
                          children: [
                            Expanded(
                              child: _ResultCard(
                                label: 'LCOE',
                                value: _figures!.lcoe,
                                color: const Color(0xFFFCD34D),
                              ),
                            ),
                            const SizedBox(width: 12),
                            Expanded(
                              child: _ResultCard(
                                label: 'Payback',
                                value: _figures!.payback,
                                color: const Color(0xFFF87171),
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 20),
                        const Text(
                          'Equity cash flow (million USD)',
                          style: TextStyle(fontSize: 14, fontWeight: FontWeight.w600),
                        ),
                        const SizedBox(height: 12),
                        BarChart(
                          data: _figures!.cashflowMillions,
                          labels: _figures!.yearLabels,
                          title: 'Equity cash flow (million USD)',
                        ),
                      ],
                    ],
                  ),
                ),
              ],
            ),
          ],
        ),
      )),
    );
  }
}

class _ResultCard extends StatelessWidget {
  final String label;
  final String value;
  final Color color;

  const _ResultCard({
    required this.label,
    required this.value,
    required this.color,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.1),
        borderRadius: BorderRadius.circular(10),
        border: Border.all(color: color.withValues(alpha: 0.3)),
      ),
      padding: const EdgeInsets.all(12),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            label,
            style: TextStyle(
              fontSize: 11,
              fontWeight: FontWeight.w600,
              color: context.eiMuted,
            ),
          ),
          const SizedBox(height: 4),
          Text(
            value,
            style: TextStyle(
              fontSize: 16,
              fontWeight: FontWeight.bold,
              color: context.eiBody,
            ),
          ),
        ],
      ),
    );
  }
}
