import 'package:flutter_test/flutter_test.dart';
import 'package:energy_app/services/token_session.dart';

void main() {
  test('冷启动读安全存储，不读已经过期的偏好设置', () {
    final session = AuthSession.startup(secureAccess: 'secure', prefsAccess: 'prefs', secureRefresh: 'r');
    expect(session.access, 'secure');
    expect(session.refresh, 'r');
  });

  test('安全存储没有时，把旧偏好里的令牌迁过来', () {
    final session = AuthSession.startup(prefsAccess: 'legacy');
    expect(session.access, 'legacy');
    expect(session.refresh, isNull);
  });

  test('刷新令牌认 data.refresh_token，401 才刷新，登录接口的 401 不刷新', () {
    expect(AuthSession.refreshFrom({'data': {'refresh_token': 'r'}}), 'r');
    expect(AuthSession.refreshFrom({'access_token': 'a'}), isNull);
    expect(AuthSession.shouldRefresh(statusCode: 401, path: '/api/v1/users/me', hadAccess: true), isTrue);
    expect(AuthSession.shouldRefresh(statusCode: 401, path: '/api/v1/auth/login', hadAccess: true), isFalse);
    expect(AuthSession.shouldRefresh(statusCode: 401, path: '/api/v1/users/me', hadAccess: false), isFalse);
  });
}
