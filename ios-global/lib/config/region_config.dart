/// Region Config - Global Version
class RegionConfig {
  static const String region = 'GLOBAL';
  static const String appName = 'Energy Intelligence';
  static const String language = 'en';
  static const String currency = 'USD';
  static const String currencySymbol = '\$';
  // Injected at build time with --dart-define=API_BASE_URL=https://<domain>; empty when not supplied.
  static const String apiBaseUrl = String.fromEnvironment('API_BASE_URL', defaultValue: '');
  // No map page yet. This is not Mapbox and not Amap.
  static const String mapProvider = 'none';
}
