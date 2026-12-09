import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:energy_global_ios/screens/operations/downtime_loss.dart';
import 'package:energy_global_ios/screens/operations/downtime_screen.dart';

void main() {
  test('missing inputs do not invent a loss', () {
    expect(
      downtimeLossText(capacityMw: '', hours: '10', capacityFactor: '0.4', pricePerKwh: '0.05'),
      downtimeMissing,
    );
    expect(
      downtimeLossText(capacityMw: '2', hours: '10', capacityFactor: '1.5', pricePerKwh: '0.05'),
      downtimeMissing,
    );
    expect(downtimeMissing.contains(RegExp(r'\d')), isFalse);
  });

  test('loss uses the supplied capacity, factor, hours, and price', () {
    final loss = downtimeLoss(
      capacityMw: '2',
      hours: '10',
      capacityFactor: '0.4',
      pricePerKwh: '0.05',
    );
    expect(loss!.lostKwh, 8000);
    expect(loss.lostRevenue, 400);
    expect(
      downtimeLossText(capacityMw: '2', hours: '10', capacityFactor: '0.4', pricePerKwh: '0.05'),
      'Lost energy 8000 kWh. Lost revenue 400.',
    );
  });

  test('source does not assume a capacity factor or peak sun hours', () {
    final loss = File('lib/screens/operations/downtime_loss.dart').readAsStringSync();
    final screen = File('lib/screens/operations/downtime_screen.dart').readAsStringSync();
    expect(loss.contains('0.35'), isFalse);
    expect(loss.contains('4.5'), isFalse);
    expect(screen.contains('TextEditingController(text:'), isFalse);
  });

  testWidgets('the form starts empty and does not show a loss', (tester) async {
    await tester.pumpWidget(const MaterialApp(home: DowntimeScreen()));
    expect(find.text(downtimeMissing), findsOneWidget);
    for (final key in ['downtimeCapacity', 'downtimeHours', 'downtimeFactor', 'downtimePrice']) {
      final field = tester.widget<TextField>(find.byKey(Key(key)));
      expect(field.controller!.text, isEmpty);
    }
  });
}
