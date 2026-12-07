/// ApiService — real HTTP client for Energy backend v2
/// The HTTPS origin is injected with --dart-define=API_BASE_URL=...
/// Import http: ^1.6.0 (already in pubspec.yaml)

import 'dart:convert';
import 'package:flutter/foundation.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';
import 'project_wire.dart';
import 'token_session.dart';

class ApiException implements Exception {
  final int statusCode;
  final String message;
  ApiException(this.statusCode, this.message);
  @override
  String toString() => 'ApiException($statusCode): $message';
}

class ApiService {
  static final _client = http.Client();
  static const _secureStorage = FlutterSecureStorage();
  static String? _token;
  static String? _refreshToken;
  static String _baseUrl = const String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'https://energy-iq.app',
  );

  /// Initialize with region — call from main() before runApp
  static Future<void> init({String region = 'CN'}) async {
    if (_baseUrl.isEmpty || !_baseUrl.startsWith('https://')) {
      throw StateError('API_BASE_URL must be supplied as an HTTPS URL');
    }
    final prefs = await SharedPreferences.getInstance();
    final session = AuthSession.startup(
      secureAccess: await _secureStorage.read(key: 'energy_token'),
      secureRefresh: await _secureStorage.read(key: 'energy_refresh_token'),
      prefsAccess: prefs.getString('energy_token'),
    );
    _token = session.access;
    _refreshToken = session.refresh;
    final legacy = prefs.getString('energy_token');
    if (legacy != null) await prefs.remove('energy_token');
    if (session.access != null && session.refresh == null && legacy != null) {
      await _secureStorage.write(key: 'energy_token', value: session.access!);
    }
  }

  static Future<void> _remember(Map<String, dynamic> resp, String access) async {
    _token = access;
    await _secureStorage.write(key: 'energy_token', value: access);
    final refresh = AuthSession.refreshFrom(resp);
    if (refresh != null) {
      _refreshToken = refresh;
      await _secureStorage.write(key: 'energy_refresh_token', value: refresh);
    }
  }

  static void setToken(String token) => _token = token;
  static void clearToken() => _token = null;

  static Map<String, String> get _headers {
    final h = <String, String>{
      'Content-Type': 'application/json',
      'X-App-Market': 'global', // lets the server count wrong-language responses per edition
    };
    if (_token != null) h['Authorization'] = 'Bearer $_token';
    return h;
  }

  static Uri _uri(String path, [Map<String, String>? query]) {
    return Uri.parse('$_baseUrl$path').replace(queryParameters: query);
  }

  // ── Auth ──────────────────────────────────────────────────────────────────

  static Future<String> register({
    required String name,
    required String email,
    required String password,
    String? company,
    String? role,
    required bool dataTransferConsent,
  }) async {
    final resp = await _post(
      '/api/v1/auth/register',
      body: {
        'name': name,
        'email': email,
        'password': password,
        if (company != null) 'company': company,
        if (role != null) 'role': role,
        'market': 'global',
        'data_transfer_consent': dataTransferConsent,
      },
    );
    final token = accessTokenFrom(resp);
    await _remember(resp, token);
    return token;
  }

  static Future<String> login({
    required String email,
    required String password,
  }) async {
    final resp = await _post(
      '/api/v1/auth/login',
      body: {'email': email, 'password': password},
    );
    final token = accessTokenFrom(resp);
    await _remember(resp, token);
    return token;
  }

  /// 后端统一返回 {code, message, data: {access_token, ...}}；
  /// 兼容旧格式（access_token 在顶层）。取不到时抛出带英文提示的 ApiException，
  /// 不再让类型转换错误把登录页卡住且没有任何提示。
  static String accessTokenFrom(Map<String, dynamic> resp) {
    final data = resp['data'];
    final Object? token = data is Map && data['access_token'] is String
        ? data['access_token']
        : resp['access_token'];
    if (token is! String || token.isEmpty) {
      throw ApiException(500, 'Sign-in failed. Please try again.');
    }
    return token;
  }

  static Future<void> logout() async {
    _token = null;
    _refreshToken = null;
    await _secureStorage.delete(key: 'energy_token');
    await _secureStorage.delete(key: 'energy_refresh_token');
  }

  // ── Users ─────────────────────────────────────────────────────────────────

  static Future<Map<String, dynamic>> getMe() async {
    return await _get('/api/v1/users/me');
  }

  // ── Projects ───────────────────────────────────────────────────────────────

  static Future<List<Map<String, dynamic>>> getProjects() async {
    final resp = await _get('/api/v1/projects');
    final rows = resp['data'];
    if (rows is List) {
      return rows
          .map((e) => ProjectWire.fromWire(Map<String, dynamic>.from(e as Map)))
          .toList();
    }
    return [];
  }

  static Future<Map<String, dynamic>> getProject(String id) async {
    return await _get('/api/v1/projects/$id');
  }

  /// Creates a project. [body] comes from ProjectWire.toWire (the server's contract).
  static Future<Map<String, dynamic>> createProject(Map<String, dynamic> body) async {
    return await _post('/api/v1/projects', body: body);
  }

  /// Sets (or, with null, clears and re-recognises from the address) the project's country.
  static Future<Map<String, dynamic>> updateProjectCountry(String id, String? code) async {
    return await _put('/api/v1/projects/$id/country', body: {'country_code': code});
  }

  static Future<void> deleteProject(String id) async {
    await _delete('/api/v1/projects/$id');
  }

  // ── Resource ──────────────────────────────────────────────────────────────

  static Future<Map<String, dynamic>> getSolarResource(
    double lat,
    double lng,
  ) async {
    return await _post(
      '/api/v1/resource/solar',
      body: {'lat': lat, 'lng': lng},
    );
  }

  static Future<Map<String, dynamic>> getWindResource(
    double lat,
    double lng,
  ) async {
    return await _post('/api/v1/resource/wind', body: {'lat': lat, 'lng': lng});
  }

  // ── Finance ───────────────────────────────────────────────────────────────

  /// Solar finance — accepts legacy screen-style map call and returns FinancialModel
  /// Also callable as calcSolarFinance(capacityMw: ..., ...) for named-arg callers
  static Future<Map<String, dynamic>> calcSolarFinance({
    double? capacityMw,
    double? capexPerW,
    double? opexPerKwYr,
    double? electricityPrice,
    double? ghiAnnual,
    double? capacityFactor,
    double degradationRate = 0.005,
    double? itcRate,
    double? debtRatio,
    double? interestRate,
    double? taxRate,
    int projectLife = 25,
    // Legacy map-style support
    Map<String, dynamic>? legacyParams,
  }) async {
    if (legacyParams != null) {
      // Transform legacy screen params to real API format
      final capMw =
          legacyParams['capacityMwp'] ?? legacyParams['capacityMw'] ?? 0.0;
      final capexTotal = legacyParams['capexTotal'] ?? 0.0;
      final pr = legacyParams['pr'] ?? 0.78;
      final opexAnnual = legacyParams['opexAnnual'] ?? 0.0;
      final elecPrice = legacyParams['electricityPrice'] ?? 0.35;
      final ghi = legacyParams['ghiAnnual'] ?? 1456.0;
      // Convert: capexTotal (yuan) -> capex_per_w (yuan/W) = capexTotal / (capMw*1e6)
      final cpW = capexTotal > 0 && capMw > 0
          ? capexTotal / (capMw * 1e6)
          : 4.85;
      // pr (0-1) -> capacity_factor (0-100%)
      final cf = (pr * 100).clamp(0.0, 100.0);
      // opexAnnual (yuan/yr) -> opex_per_kw_yr = opexAnnual / (capMw*1000)
      final opKw = capMw > 0 ? opexAnnual / (capMw * 1000) : 287.5;
      final resp = await _post(
        '/api/v1/finance/solar',
        body: {
          'capacity_mw': capMw,
          'capex_per_w': cpW,
          'opex_per_kw_yr': opKw,
          'electricity_price': elecPrice,
          'ghi_annual': ghi,
          'capacity_factor': cf,
          'degradation_rate': 0.005,
          'project_life': 25,
        },
      );
      return {
        'id': '',
        'modelType': 'solar',
        'modelName': 'Solar Financial Model',
        'capacityMwp': resp['capacity_mw'] ?? capMw,
        'capexTotal': resp['capex_per_w'] != null
            ? (resp['capex_per_w'] * capMw * 1e6)
            : capexTotal,
        'opexAnnual': resp['opex_per_kw_yr'] != null
            ? (resp['opex_per_kw_yr'] * capMw * 1000)
            : opexAnnual,
        'electricityPrice': resp['electricity_price'] ?? elecPrice,
        'irrEquity': (resp['irr'] ?? resp['irr_equity'] ?? 0.0).toDouble(),
        'npv': (resp['npv'] ?? 0.0).toDouble(),
        'lcoe': (resp['lcoe'] ?? 0.0).toDouble(),
        'paybackStatic': (resp['payback_years'] ?? resp['payback'] ?? 0.0)
            .toDouble(),
        'annualCashflow': _toDoubleList(
          resp['cashflows'] ?? resp['annual_cashflows'] ?? [],
        ),
      };
    }
    return await _post(
      '/api/v1/finance/solar',
      body: {
        'capacity_mw': capacityMw,
        'capex_per_w': capexPerW,
        'opex_per_kw_yr': opexPerKwYr,
        'electricity_price': electricityPrice,
        if (ghiAnnual != null) 'ghi_annual': ghiAnnual,
        if (capacityFactor != null) 'capacity_factor': capacityFactor,
        'degradation_rate': degradationRate,
        if (itcRate != null) 'itc_rate': itcRate,
        if (debtRatio != null) 'debt_ratio': debtRatio,
        if (interestRate != null) 'interest_rate': interestRate,
        if (taxRate != null) 'tax_rate': taxRate,
        'project_life': projectLife,
      },
    );
  }

  static List<double> _toDoubleList(dynamic list) {
    if (list is List) return list.map((v) => (v as num).toDouble()).toList();
    return [];
  }

  static Future<Map<String, dynamic>> calcWindFinance({
    required double capacityMw,
    required double capexPerKw,
    required double opexPerKwYr,
    required double electricityPrice,
    required double windCapacityFactor,
    int projectLifespan = 25,
  }) async {
    return await _post(
      '/api/v1/finance/wind',
      body: {
        'capacity_mw': capacityMw,
        'capex_per_kw': capexPerKw,
        'opex_per_kw_yr': opexPerKwYr,
        'electricity_price': electricityPrice,
        'wind_capacity_factor': windCapacityFactor,
        'project_life': projectLifespan,
      },
    );
  }

  static Future<Map<String, dynamic>> calcStorageFinance({
    required double powerMw,
    required double capacityMwh,
    required double cyclesPerYear,
    required double peakPricePerMwh,
    required double offpeakPricePerMwh,
    required double capexPerKwh,
  }) async {
    return await _post(
      '/api/v1/finance/storage',
      body: {
        'power_mw': powerMw,
        'capacity_mwh': capacityMwh,
        'cycles_per_year': cyclesPerYear,
        'peak_price_per_mwh': peakPricePerMwh,
        'offpeak_price_per_mwh': offpeakPricePerMwh,
        'capex_per_kwh': capexPerKwh,
      },
    );
  }

  // ── Operations ─────────────────────────────────────────────────────────────

  static Future<Map<String, dynamic>> getOperationsHealth(
    String projectId,
  ) async {
    return await _get('/api/v1/operations/health/$projectId');
  }

  static Future<Map<String, dynamic>> calculateCleaningSchedule({
    required double cleaningCostUsd,
    required double dailyRevenueUsd,
    required double soilingRateFractionPerDay,
  }) async {
    return await _post(
      '/api/v1/operations/cleaning/calculate',
      body: {
        'cleaning_cost_usd': cleaningCostUsd,
        'daily_revenue_usd': dailyRevenueUsd,
        'soiling_rate_fraction_per_day': soilingRateFractionPerDay,
      },
    );
  }

  // ── AI Chat ───────────────────────────────────────────────────────────────

  static Future<String> aiChat(List<Map<String, String>> messages) async {
    final resp = await _post(
      '/api/v1/ai_assistant/chat',
      body: {'messages': messages},
    );
    return resp['reply'] ?? resp['content'] ?? resp['message'] ?? '';
  }

  // ── Missing methods needed by screens ──────────────────────────────────────

  /// AI chat — calls POST /api/v1/ai/chat  (returns Map for assistant_screen)
  static Future<Map<String, dynamic>> chat(String message) async {
    try {
      final resp = await _post('/api/v1/ai/chat-json', body: {'message': message});
      return resp;
    } catch (_) {
      return {
        'success': false,
        'error': 'AI service is temporarily unavailable',
      };
    }
  }

  /// A capacity-only ROI would be misleading; use the full financial model.
  static Future<Map<String, dynamic>> calculateROI(double capacityMw) async {
    throw ApiException(
      422,
      'Capacity alone is insufficient for a reliable ROI. Use the full model with cost, tariff, operating and resource assumptions.',
    );
  }

  /// Dashboard metrics — calls backend or returns stub
  static Future<Map<String, dynamic>> getDashboardMetrics() async {
    return await _get('/api/v1/dashboard/metrics');
  }

  /// Get alerts — calls backend or returns stub
  static Future<List<Map<String, dynamic>>> getAlerts() async {
    final resp = await _get('/api/v1/operations/alerts');
    final rows = resp['data'] ?? resp['alerts'];
    if (rows is List)
      return rows.map((e) => Map<String, dynamic>.from(e as Map)).toList();
    return [];
  }

  /// Health data — calls backend or returns stub
  static Future<Map<String, dynamic>> getHealthData(String projectId) async {
    return await _get('/api/v1/operations/health/$projectId');
  }

  /// Health report — alias for getHealthData
  static Future<Map<String, dynamic>> getHealthReport(String projectId) async {
    return await getHealthData(projectId);
  }

  /// Research papers — calls backend or returns stub
  static Future<List<Map<String, dynamic>>> getPapers({
    String? query,
    int page = 1,
    int pageSize = 20,
  }) async {
    final resp = await _get('/api/v1/research/papers', {
      if (query != null) 'query': query,
      'page': page.toString(),
      'pageSize': pageSize.toString(),
    });
    if (resp['data'] is List)
      return (resp['data'] as List)
          .map((e) => Map<String, dynamic>.from(e as Map))
          .toList();
    if (resp['papers'] is List)
      return (resp['papers'] as List)
          .map((e) => Map<String, dynamic>.from(e as Map))
          .toList();
    return [];
  }

  /// Get metrics — alias for getDashboardMetrics
  static Future<Map<String, dynamic>> getMetrics() async {
    return await getDashboardMetrics();
  }

  // ── Report data sources ────────────────────────────────────────────────────

  /// Sources attached to the project's latest financial model (what its reports cite).
  static Future<Map<String, dynamic>> getReportSources(String projectId) async {
    return await _get('/api/v1/finance/data-sources/$projectId');
  }

  /// Replaces the registered sources. The server validates and answers in the account's language.
  static Future<Map<String, dynamic>> putReportSources(String projectId, List<Map<String, String>> sources) async {
    return await _put('/api/v1/finance/data-sources/$projectId', body: {'sources': sources});
  }

  // ── Plan & usage, assistant, privacy ─────────────────────────────────────

  /// Plan name, features, real usage and reset dates (GET /api/v1/billing/usage).
  static Future<Map<String, dynamic>> getUsage() async {
    return await _get('/api/v1/billing/usage');
  }

  /// Asks the assistant. [style] is "plain" (everyday words) or "pro" (technical). Throws [ApiException] on failure
  /// so the screen can tell "quota used up" (429) from "service down".
  static Future<Map<String, dynamic>> askAssistant(String message, String style) async {
    final resp = await _client
        .post(_uri('/api/v1/ai/chat-json'), headers: _headers, body: jsonEncode({'message': message, 'style': style}))
        .timeout(const Duration(seconds: 90));
    return _parse(resp);
  }

  /// A copy of the account's data (GET /api/v1/privacy/export).
  static Future<Map<String, dynamic>> exportMyData() async {
    return await _get('/api/v1/privacy/export');
  }

  /// Deletes the account and its data (POST /api/v1/privacy/delete-account).
  static Future<void> deleteMyAccount() async {
    await _post('/api/v1/privacy/delete-account', body: {'confirm': 'DELETE'});
  }

  // ── HTTP helpers ──────────────────────────────────────────────────────────

  static Future<Map<String, dynamic>> _get(
    String path, [
    Map<String, String>? query,
  ]) async {
    final resp = await _send(path, () => _client.get(_uri(path, query), headers: _headers));
    return _parse(resp);
  }

  static Future<Map<String, dynamic>> _post(
    String path, {
    required Map<String, dynamic> body,
  }) async {
    final resp = await _send(path, () => _client.post(_uri(path), headers: _headers, body: jsonEncode(body)));
    return _parse(resp);
  }

  static Future<http.Response> _send(String path, Future<http.Response> Function() request) async {
    final first = await request().timeout(const Duration(seconds: 15));
    if (!AuthSession.shouldRefresh(statusCode: first.statusCode, path: path, hadAccess: _token != null)) {
      return first;
    }
    if (!await _tryRefresh()) return first;
    return request().timeout(const Duration(seconds: 15));
  }

  static Future<bool> _tryRefresh() async {
    final refresh = _refreshToken;
    if (refresh == null || refresh.isEmpty || !_baseUrl.startsWith('https://')) return false;
    try {
      final resp = await _client
          .post(_uri('/api/v1/auth/refresh', {'refresh_token': refresh}), headers: const {'Content-Type': 'application/json'})
          .timeout(const Duration(seconds: 15));
      if (resp.statusCode < 200 || resp.statusCode >= 300) return false;
      final decoded = jsonDecode(resp.body);
      if (decoded is! Map<String, dynamic>) return false;
      await _remember(decoded, accessTokenFrom(decoded));
      return true;
    } catch (_) {
      return false;
    }
  }

  // ── Personalised home ──────────────────────────────────────────────────────

  /// The device's UTC offset, e.g. "UTC+05:30": lets the server pick the user's local day and hour.
  static String _utcOffset() {
    final o = DateTime.now().timeZoneOffset;
    final m = o.inMinutes.abs();
    final sign = o.isNegative ? '-' : '+';
    return 'UTC$sign${(m ~/ 60).toString().padLeft(2, '0')}:${(m % 60).toString().padLeft(2, '0')}';
  }

  static Future<Map<String, dynamic>> getWorkbench() async {
    return await _get('/api/v1/home/workbench', {'tz': _utcOffset()});
  }

  static Future<void> setWorkbenchEnabled(bool enabled) async {
    await _put('/api/v1/home/workbench/preferences', body: {'enabled': enabled});
  }

  // ── Library (policy & data reference) ──────────────────────────────────────

  static Future<Map<String, dynamic>> getLibraryEntries() async => await _get('/api/v1/library/entries', {'tz': _utcOffset()});

  static Future<Map<String, dynamic>> getLibraryFeed() async => await _get('/api/v1/library/feed', {'tz': _utcOffset()});

  static Future<void> setLibraryPrefs(Map<String, dynamic> body) async {
    await _put('/api/v1/library/preferences', body: body);
  }

  static Future<void> libraryVisit() async {
    await _post('/api/v1/library/visit', body: const {});
  }

  static Future<void> libraryOpened(String id) async {
    await _post('/api/v1/library/opened/${Uri.encodeComponent(id)}', body: const {});
  }

  static Future<Map<String, dynamic>> _put(
    String path, {
    required Map<String, dynamic> body,
  }) async {
    final resp = await _send(path, () => _client.put(_uri(path), headers: _headers, body: jsonEncode(body)));
    return _parse(resp);
  }

  static Future<void> _delete(String path) async {
    final resp = await _client
        .delete(_uri(path), headers: _headers)
        .timeout(const Duration(seconds: 15));
    if (resp.statusCode >= 400) {
      throw ApiException(
        resp.statusCode,
        _sanitizeServerMessage(resp.body, resp.statusCode),
      );
    }
  }

  // ── i18n guard: never surface raw Chinese backend messages (international build) ──
  static final RegExp _cjk = RegExp(r'[\u4e00-\u9fff]');

  static String _sanitizeServerMessage(String raw, int statusCode) {
    final msg = raw.trim();
    if (msg.isNotEmpty && !_cjk.hasMatch(msg)) return msg;
    switch (statusCode) {
      case 400:
        return 'Invalid request. Please check your input.';
      case 401:
        return 'Incorrect email or password.';
      case 403:
        return 'Access denied.';
      case 404:
        return 'Not found.';
      case 409:
        return 'This account already exists.';
      case 422:
        return 'Invalid input. Please check and try again.';
      case 429:
        return 'Too many attempts. Please try again later.';
      default:
        return 'Server error ($statusCode). Please try again later.';
    }
  }

  static Map<String, dynamic> _parse(http.Response resp) {
    if (resp.statusCode >= 200 && resp.statusCode < 300) {
      if (resp.body.isEmpty) return {};
      final decoded = jsonDecode(resp.body);
      if (decoded is Map<String, dynamic>) return decoded;
      return {'data': decoded};
    }
    String msg = resp.body;
    try {
      final detail = jsonDecode(resp.body)['detail'];
      if (detail is String) {
        msg = detail;
      } else if (detail is Map && detail['message'] is String) {
        msg = detail['message'] as String;
      }
    } catch (_) {}
    throw ApiException(
      resp.statusCode,
      _sanitizeServerMessage(msg, resp.statusCode),
    );
  }
}
