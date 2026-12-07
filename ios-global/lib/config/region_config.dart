/// Region Config - Global Version
class RegionConfig {
  static const String region = 'GLOBAL';
  static const String appName = 'Energy Intelligence';
  static const String language = 'en';
  static const String currency = 'USD';
  static const String currencySymbol = '\$';
  static const String apiBaseUrl = 'https://energy-iq.app';
  // Basemap provider is configuration. OpenStreetMap is the default. The provider choice is pending a decision.
  static const String mapProvider = String.fromEnvironment('MAP_PROVIDER', defaultValue: 'openstreetmap');
}
