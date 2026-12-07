import 'package:flutter_test/flutter_test.dart';
import 'package:energy_global_ios/services/token_session.dart';

void main() {
  test('startup prefers secure storage and only migrates a legacy preference token', () {
    expect(AuthSession.startup(secureAccess: 'secure', prefsAccess: 'prefs', secureRefresh: 'r').access, 'secure');
    expect(AuthSession.startup(prefsAccess: 'legacy').access, 'legacy');
    expect(AuthSession.refreshFrom({'data': {'refresh_token': 'r'}}), 'r');
    expect(AuthSession.shouldRefresh(statusCode: 401, path: '/api/v1/users/me', hadAccess: true), isTrue);
    expect(AuthSession.shouldRefresh(statusCode: 401, path: '/api/v1/auth/login', hadAccess: true), isFalse);
  });
}
