import 'package:flutter/material.dart';

import '../../theme/app_theme.dart';
import 'downtime_loss.dart';

class DowntimeScreen extends StatefulWidget {
  const DowntimeScreen({super.key});

  @override
  State<DowntimeScreen> createState() => _DowntimeScreenState();
}

class _DowntimeScreenState extends State<DowntimeScreen> {
  final _capacity = TextEditingController();
  final _hours = TextEditingController();
  final _factor = TextEditingController();
  final _price = TextEditingController();
  String _note = downtimeMissing;

  @override
  void dispose() {
    _capacity.dispose();
    _hours.dispose();
    _factor.dispose();
    _price.dispose();
    super.dispose();
  }

  void _calculate() {
    setState(() {
      _note = downtimeLossText(
        capacityMw: _capacity.text,
        hours: _hours.text,
        capacityFactor: _factor.text,
        pricePerKwh: _price.text,
      );
    });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Downtime loss'),
        elevation: 0,
        backgroundColor: context.eiCard,
        foregroundColor: context.eiBody,
      ),
      backgroundColor: context.eiPage,
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Text(
            'Lost energy is capacity times the capacity factor times the offline hours. Enter the price yourself.',
            style: TextStyle(color: context.eiMuted),
          ),
          const SizedBox(height: 16),
          TextField(
            key: const Key('downtimeCapacity'),
            controller: _capacity,
            keyboardType: const TextInputType.numberWithOptions(decimal: true),
            decoration: const InputDecoration(labelText: 'Capacity (MW)'),
          ),
          TextField(
            key: const Key('downtimeHours'),
            controller: _hours,
            keyboardType: const TextInputType.numberWithOptions(decimal: true),
            decoration: const InputDecoration(labelText: 'Offline hours'),
          ),
          TextField(
            key: const Key('downtimeFactor'),
            controller: _factor,
            keyboardType: const TextInputType.numberWithOptions(decimal: true),
            decoration: const InputDecoration(labelText: 'Capacity factor (0 to 1)'),
          ),
          TextField(
            key: const Key('downtimePrice'),
            controller: _price,
            keyboardType: const TextInputType.numberWithOptions(decimal: true),
            decoration: const InputDecoration(labelText: 'Price per kWh'),
          ),
          const SizedBox(height: 16),
          FilledButton(onPressed: _calculate, child: const Text('Calculate')),
          const SizedBox(height: 16),
          Text(_note, key: const Key('downtimeNote')),
        ],
      ),
    );
  }
}
