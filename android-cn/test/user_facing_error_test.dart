import 'package:flutter_test/flutter_test.dart';
import 'package:energy_app/services/api_service.dart';
import 'package:energy_app/services/export_labels.dart';
import 'package:energy_app/services/user_facing_error.dart';

void main() {
  test('422 login validation never leaks ApiException or status codes', () {
    const body = '{"detail":[{"type":"missing","loc":["body","email"],"msg":"Field required","input":{}}]}';
    final message = messageFromApiBody(422, body, loginContext: true);
    expect(message, loginMissingCredentialsHint);
    expect(message.contains('ApiException'), isFalse);
    expect(message.contains('422'), isFalse);
    expect(message.contains('Field required'), isFalse);
  });

  test('ApiException toString is user-facing Chinese', () {
    final text = ApiException(422, 'Field required').toString();
    expect(text, isNot(contains('ApiException')));
    expect(text, isNot(contains('422')));
    expect(RegExp(r'[\u3400-\u9fff]').hasMatch(text), isTrue);
  });

  test('userFacingError maps thrown ApiException(422)', () {
    final text = userFacingError(ApiException(422, '{"detail":[]}'), loginContext: true);
    expect(text, loginMissingCredentialsHint);
    expect(text.contains('ApiException'), isFalse);
  });

  test('plain Chinese exception text is kept for register failures', () {
    expect(userFacingError(Exception('验证码不正确或已过期'), fallback: ''), '验证码不正确或已过期');
    expect(userFacingError(Exception('短信服务未配置'), fallback: ''), '短信服务未配置');
  });

  test('export dialog labels are Chinese for every privacy export list field', () {
    final counts = exportRecordCounts({
      'projects': [1, 2, 3],
      'reports': [],
      'resource_assessments': [1],
      'financial_models': [],
      'cashflow_projections': [],
      'alert_rules': [],
      'payment_orders': [1],
      'signup_source': [],
      'user': {'id': 'u'},
      'unknown_bucket': [1],
    });
    final labels = counts.map((e) => e.key).toList();
    expect(labels, containsAll(['项目', '报告', '资源评估', '财务模型', '现金流测算', '预警规则', '支付订单', '注册来源', '其他记录']));
    expect(labels.any((l) => RegExp(r'[A-Za-z]{3,}').hasMatch(l)), isFalse);
    expect(counts.firstWhere((e) => e.key == '项目').value, 3);
  });
}
