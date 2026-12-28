import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:energy_app/screens/settings/plan_usage_screen.dart';

final _cjk = RegExp(r'[\u3400-\u9fff]');

// Domestic editions are Chinese only, international editions English only.
bool _isDomestic() => true;

Map<String, dynamic> _data({int ai = 2, int projects = 1, String level = 'normal'}) => {
      'plan': 'free',
      'plan_name': '免费',
      'plan_features': ['每日 5 次 AI 对话'],
      'items': [
        {'category': 'ai_queries', 'used': ai, 'limit': 5, 'remaining': 5 - ai, 'usage_ratio': ai / 5, 'warning_level': level, 'period': 'day'},
        {'category': 'report_exports', 'used': 0, 'limit': -1, 'remaining': -1, 'usage_ratio': 0, 'warning_level': 'unlimited', 'period': 'month'},
        {'category': 'projects', 'used': projects, 'limit': 1, 'remaining': 0, 'usage_ratio': 1, 'warning_level': 'blocked', 'period': 'total'},
      ],
      'resets': {'day': '2026-11-01', 'month': '2026-11-01', 'timezone': 'UTC'},
    };

void main() {
  Future<void> pumpTall(WidgetTester t, Widget home) async {
    t.view.physicalSize = const Size(800, 3200);
    t.view.devicePixelRatio = 1;
    addTearDown(t.view.resetPhysicalSize);
    addTearDown(t.view.resetDevicePixelRatio);
    await t.pumpWidget(MaterialApp(home: home));
  }

  testWidgets('loading then real numbers, reset dates and limit warning', (t) async {
    await pumpTall(t, PlanUsageScreen(loader: () async => _data()));
    expect(find.byKey(const Key('planUsageLoading')), findsOneWidget);
    await t.pumpAndSettle();
    expect(find.byKey(const Key('planName')), findsOneWidget);
    expect(find.text('免费'), findsOneWidget);
    expect(find.text('2 / 5'), findsOneWidget);
    expect(find.text('已用完'), findsOneWidget);
    expect(find.text('明天重置（世界协调时日期 {date}）'.replaceAll('{date}', '2026-11-01')), findsOneWidget);
    expect(find.text('0 已用 · 不限'), findsOneWidget);
  });

  testWidgets('a failed load shows a retry that reloads', (t) async {
    var calls = 0;
    await pumpTall(t, PlanUsageScreen(loader: () async {
      calls++;
      if (calls == 1) throw Exception('down');
      return _data();
    }));
    await t.pumpAndSettle();
    expect(find.byKey(const Key('planUsageError')), findsOneWidget);
    await t.tap(find.text('重试'));
    await t.pumpAndSettle();
    expect(find.byKey(const Key('planCard')), findsOneWidget);
    expect(calls, 2);
  });

  testWidgets('warning levels use their own wording', (t) async {
    await pumpTall(t, PlanUsageScreen(loader: () async => _data(ai: 4, level: 'warning')));
    await t.pumpAndSettle();
    expect(find.text('已用 80% 以上'), findsOneWidget);
  });

  testWidgets('usage cards are readable by screen readers', (t) async {
    final handle = t.ensureSemantics();
    await pumpTall(t, PlanUsageScreen(loader: () async => _data()));
    await t.pumpAndSettle();
    expect(find.bySemanticsLabel(RegExp(RegExp.escape('AI 提问（每日）: 2 / 5'))), findsOneWidget);
    handle.dispose();
  });

  testWidgets('membership page shows monthly yearly toggle and every locked price', (t) async {
    await pumpTall(t, PlanUsageScreen(loader: () async => _data()));
    await t.pumpAndSettle();
    expect(find.byKey(const Key('billingPeriodToggle')), findsOneWidget);
    for (final name in ['免费版', '专业版', '运维版', '全能版', '团队版', '企业版']) {
      expect(find.text(name), findsOneWidget);
    }
    expect(find.text('¥1,980/年'), findsOneWidget);
    expect(find.text('¥9,800/年'), findsOneWidget);
    expect(find.text('¥38,000/年'), findsOneWidget);
    await t.tap(find.text('月付'));
    await t.pumpAndSettle();
    expect(find.text('¥198/月'), findsOneWidget);
    expect(find.text('¥298/月'), findsOneWidget);
    expect(find.text('¥398/月'), findsOneWidget);
    expect(find.text('¥9,800/年'), findsWidgets);
    expect(find.text('该档仅提供年付'), findsWidgets);
  });

  testWidgets('screen text follows the edition language', (t) async {
    await pumpTall(t, PlanUsageScreen(loader: () async => _data()));
    await t.pumpAndSettle();
    final texts = t.widgetList<Text>(find.byType(Text)).map((w) => w.data ?? w.textSpan?.toPlainText() ?? '');
    final hasCjk = texts.any(_cjk.hasMatch);
    final expectCjk = _isDomestic();
    expect(hasCjk, expectCjk);
    if (!expectCjk) {
      expect(texts.where(_cjk.hasMatch), isEmpty);
    } else {
      // domestic: every visible string with letters contains Chinese, apart from numbers and the plan feature codes
      final latinOnly = texts.where((s) => RegExp(r'[A-Za-z]{3,}').hasMatch(s) && !_cjk.hasMatch(s));
      expect(latinOnly, isEmpty);
    }
  });
}
