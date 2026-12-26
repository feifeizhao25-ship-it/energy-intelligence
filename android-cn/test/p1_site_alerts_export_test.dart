import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:energy_app/screens/alerts/policy_alerts_screen.dart';
import 'package:energy_app/screens/resource/resource_screen.dart';
import 'package:energy_app/widgets/feasibility_export_bar.dart';

void main() {
  testWidgets('选址初评展示免责声明且不编造勘测结论', (t) async {
    await t.pumpWidget(MaterialApp(
      home: ResourceScreen(
        mapStatusLoader: () async => {
          'enabled': false,
          'provider': 'tencent',
          'reason': 'key-unset',
          'approval_label': '审图号未配置',
        },
        assessor: (lat, lng) async => {
          'disclaimer': '初评结果仅供参考，不构成投资建议或现场勘测结论',
          'location': {'lat': lat, 'lng': lng, 'province': '江苏', 'city': '南京', 'admin_source': '测试'},
          'resource': {
            'available': true,
            'ghi_annual': 1200,
            'ghi_unit': '千瓦时/平方米·年',
            'mean_wind_100m': 4.2,
            'wind_unit': '米/秒',
            'source': '国内省级离线样本',
            'updated_at': '2026-11',
            'survey_note': '不是现场测风或地面辐照勘测结果',
          },
          'grid_tariff': {
            'status': '已核验分时政策',
            'message': '请手动输入',
            'source_url': 'http://fzggw.jiangsu.gov.cn/art/2025/4/30/art_284_11557001.html',
            'effective_date': '2025-06-01',
          },
          'field_survey': {'message': '本次初评不含现场勘测数值'},
        },
      ),
    ));
    await t.pumpAndSettle();
    await t.enterText(find.byKey(const Key('resourceLat')), '32.06');
    await t.enterText(find.byKey(const Key('resourceLng')), '118.79');
    await t.ensureVisible(find.byKey(const Key('siteAssessButton')));
    await t.tap(find.byKey(const Key('siteAssessButton')));
    await t.pumpAndSettle();
    await t.ensureVisible(find.text('初评结果仅供参考，不构成投资建议或现场勘测结论'));
    expect(find.text('初评结果仅供参考，不构成投资建议或现场勘测结论'), findsWidgets);
    expect(find.textContaining('不是现场测风'), findsOneWidget);
  });

  testWidgets('没有真实变更时展示空态', (t) async {
    await t.pumpWidget(MaterialApp(
      home: PolicyAlertsScreen(
        loader: () async => {
          'policy': {
            'subscriptions': [],
            'changes': [],
            'empty_message': '暂无新增真实政策变更。可继续管理订阅，系统不会编造发文或红头文件。',
          },
        },
      ),
    ));
    await t.pumpAndSettle();
    expect(find.byKey(const Key('policyAlertEmpty')), findsOneWidget);
    expect(find.textContaining('不会编造'), findsOneWidget);
  });

  testWidgets('可研导出条展示免责声明', (t) async {
    await t.pumpWidget(const MaterialApp(
      home: Scaffold(body: FeasibilityExportBar(project: {'name': '测试项目'})),
    ));
    expect(find.text('本初稿仅供参考，不构成投资建议，不含确定性投资结论'), findsOneWidget);
    expect(find.text('导出可研初稿文档'), findsOneWidget);
    expect(find.text('导出可研初稿便携文档'), findsOneWidget);
  });
}
