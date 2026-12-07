/// 冷启动该读哪一份令牌。安全存储优先；只有旧版本写在 SharedPreferences 里时才迁过来。
class AuthSession {
  const AuthSession({this.access, this.refresh});

  final String? access;
  final String? refresh;

  static bool _blank(String? value) => value == null || value.isEmpty;

  static AuthSession startup({
    String? secureAccess,
    String? secureRefresh,
    String? prefsAccess,
  }) {
    if (!_blank(secureAccess)) {
      return AuthSession(access: secureAccess, refresh: _blank(secureRefresh) ? null : secureRefresh);
    }
    if (!_blank(prefsAccess)) return AuthSession(access: prefsAccess);
    return const AuthSession();
  }

  static String? refreshFrom(Map<String, dynamic> resp) {
    final data = resp['data'];
    if (data is Map && data['refresh_token'] is String) return data['refresh_token'] as String;
    if (resp['refresh_token'] is String) return resp['refresh_token'] as String;
    return null;
  }

  /// 访问令牌 30 分钟过期。只有已经带过令牌、且不是登录接口自己的 401，才用刷新令牌换新的。
  static bool shouldRefresh({required int statusCode, required String path, required bool hadAccess}) {
    return statusCode == 401 && hadAccess && !path.contains('/auth/');
  }
}
