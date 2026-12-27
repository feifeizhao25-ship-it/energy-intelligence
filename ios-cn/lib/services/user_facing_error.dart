import 'dart:convert';

/// 把接口异常转成可展示的中文，绝不把 ApiException、状态码或原始校验 JSON 给用户看。

final _cjk = RegExp(r'[\u3400-\u9fff]');
final _technical = RegExp(
  r'ApiException|Exception\b|Error:|statusCode|status code|Field required|value_error|HTTP\s*\d{3}|^\s*[\{\[]', // zh-gate:allow 仅用于识别技术异常文本，不会显示给用户
  caseSensitive: false,
);

/// 登录页空提交或 422 缺字段时的统一提示。
const loginMissingCredentialsHint = '请输入手机号/邮箱和密码';

bool looksTechnicalErrorText(String text) {
  final t = text.trim();
  if (t.isEmpty) return true;
  if (_technical.hasMatch(t)) return true;
  if (!_cjk.hasMatch(t) && RegExp(r'[A-Za-z]{3,}').hasMatch(t)) return true;
  return false;
}

String friendlyApiMessage(
  int statusCode,
  String raw, {
  String fallback = '操作没有完成，请稍后重试。',
  bool loginContext = false,
}) {
  final text = raw.trim();
  if (statusCode == 422) {
    if (loginContext || _mentionsLoginFields(text)) {
      return loginMissingCredentialsHint;
    }
    return '提交内容不完整或格式不正确，请检查后重试。';
  }
  if (statusCode == 401) {
    if (_cjk.hasMatch(text) && !looksTechnicalErrorText(text)) return text;
    return loginContext ? '账号或密码不正确，请重新输入。' : '登录已过期，请重新登录。';
  }
  if (statusCode == 403) {
    if (_cjk.hasMatch(text) && !looksTechnicalErrorText(text)) return text;
    return '当前账号没有权限执行该操作。';
  }
  if (statusCode == 429) {
    if (_cjk.hasMatch(text) && !looksTechnicalErrorText(text)) return text;
    return '请求过于频繁，请稍后重试。';
  }
  if (statusCode >= 500) {
    if (_cjk.hasMatch(text) && !looksTechnicalErrorText(text)) return text;
    return '服务暂时不可用，请稍后重试。';
  }
  if (_cjk.hasMatch(text) && !looksTechnicalErrorText(text)) return text;
  return fallback;
}

bool _mentionsLoginFields(String text) {
  final low = text.toLowerCase();
  return low.contains('email') ||
      low.contains('password') ||
      low.contains('phone') ||
      text.contains('邮箱') ||
      text.contains('密码') ||
      text.contains('手机');
}

/// 从 FastAPI 错误体取出可读说明；422 的 detail 列表会收成中文。
String messageFromApiBody(int statusCode, String body, {bool loginContext = false}) {
  var raw = body.trim();
  try {
    final decoded = jsonDecode(body);
    if (decoded is Map) {
      final detail = decoded['detail'];
      if (detail is String) {
        raw = detail;
      } else if (detail is Map && detail['message'] is String) {
        raw = detail['message'] as String;
      } else if (detail is List) {
        raw = _messageFromValidationList(detail);
      } else if (decoded['message'] is String) {
        raw = decoded['message'] as String;
      }
    }
  } catch (_) {
    // 保持原始 body，下一步再判断是否技术文本
  }
  return friendlyApiMessage(statusCode, raw, loginContext: loginContext);
}

String _messageFromValidationList(List<dynamic> detail) {
  final fields = <String>{};
  for (final item in detail) {
    if (item is! Map) continue;
    final loc = item['loc'];
    if (loc is List) {
      for (final part in loc) {
        fields.add('$part'.toLowerCase());
      }
    }
    final msg = '${item['msg'] ?? ''}';
    if (msg.isNotEmpty) fields.add(msg.toLowerCase());
  }
  if (fields.contains('email') ||
      fields.contains('password') ||
      fields.contains('phone') ||
      fields.contains('code')) {
    return loginMissingCredentialsHint;
  }
  return '提交内容不完整或格式不正确，请检查后重试。';
}

/// 任意异常转用户可见中文。识别带 statusCode/message 的接口异常。
String userFacingError(
  Object error, {
  String fallback = '操作没有完成，请稍后重试。',
  bool loginContext = false,
}) {
  final status = _readStatus(error);
  final message = _readMessage(error);
  if (status != null) {
    return friendlyApiMessage(
      status,
      message ?? '',
      fallback: fallback,
      loginContext: loginContext,
    );
  }
  var text = (message ?? error.toString()).trim();
  text = text.replaceFirst(RegExp(r'^(?:Exception|Error|ApiException\(\d+\)):\s*'), '');
  if (_cjk.hasMatch(text) && !text.contains('ApiException') && !looksTechnicalErrorText(text)) {
    return text;
  }
  return fallback;
}

int? _readStatus(Object error) {
  try {
    final value = (error as dynamic).statusCode;
    if (value is int) return value;
  } catch (_) {}
  final match = RegExp(r'ApiException\((\d+)\)').firstMatch(error.toString());
  if (match != null) return int.tryParse(match.group(1)!);
  return null;
}

String? _readMessage(Object error) {
  try {
    final value = (error as dynamic).message;
    if (value is String) return value;
  } catch (_) {}
  return null;
}
