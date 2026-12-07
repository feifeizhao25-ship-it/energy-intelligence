import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:energy_app/models/resource_assessment.dart';
import 'package:energy_app/screens/resource/solar_resource_screen.dart';
import 'package:energy_app/theme/app_theme.dart';

void main() {
  test('真机复测的后端原文：光伏 gb_grade C，风电 gb_grade 2，缺字段显示缺失', () {
    final solarLive = ResourceAssessment.fromJson({
      'lat': 30.27,
      'lng': 120.15,
      'ghi': 1290.7,
      'score': 33.8,
      'gb_grade': 'C',
      'avg_temperature': 16.4,
    });
    expect(solarLive.ghiAnnual, 1290.7);
    expect(solarLive.siteScore, 33.8);
    expect(solarLive.siteGrade, 'C');
    expect(solarLive.shown('ghi', solarLive.ghiAnnual), '1290.7');
    expect(solarLive.shown('dni', solarLive.dniAnnual), '—');
    expect(solarLive.annualTemperature, 16.4);
    expect(solarLive.temperatureMonthly, isEmpty);

    final windLive = ResourceAssessment.fromJson({
      'lat': 41.0,
      'lng': 113.0,
      'mean_speed': 6.04,
      'score': 31.9,
      'gb_grade': 2,
    });
    expect(windLive.assessmentType, 'wind');
    expect(windLive.windSpeedAnnual, 6.04);
    expect(windLive.siteScore, 31.9);
    expect(windLive.siteGrade, '2');
    expect(windLive.shown('density', windLive.windPowerDensity), '—');
  });

  test('空响应不默认 A 级，也不把缺测显示成 0', () {
    final empty = ResourceAssessment.fromJson({});
    expect(empty.siteGrade, '—');
    expect(empty.shown('ghi', empty.ghiAnnual), '—');
    expect(empty.shown('score', empty.siteScore), '—');
    expect(empty.annualTemperature, isNull);
  });

  testWidgets('光伏结果没有逐月气温时页面不崩', (t) async {
    final result = ResourceAssessment.fromJson({
      'ghi': 1290.7,
      'score': 33.8,
      'gb_grade': 'C',
      'avg_temperature': 16.4,
    });
    await t.pumpWidget(MaterialApp(
      theme: AppTheme.buildTheme(),
      home: SolarResourceScreen(initialResult: result),
    ));
    await t.pump();
    expect(t.takeException(), isNull);
    expect(find.text('1290.7'), findsWidgets);
    expect(find.text('级别 C'), findsOneWidget);
    expect(find.text('这一处暂时显示不了'), findsNothing);
  });
}
