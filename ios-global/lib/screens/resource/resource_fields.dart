/// Backend /api/v1/resource/solar|wind uses snake_case. Missing keys stay missing.
String resourceNumber(Map<String, dynamic>? json, String key, {int digits = 1}) {
  final value = json?[key];
  if (value is! num) return '—';
  return value.toDouble().toStringAsFixed(digits);
}

String resourceGrade(Map<String, dynamic>? json) {
  final gb = json?['gb_grade'] ?? json?['gbGrade'];
  if (gb != null && '$gb'.isNotEmpty) return '$gb';
  final klass = json?['resource_class'] ?? json?['siteGrade'];
  if (klass != null && '$klass'.isNotEmpty) return '$klass';
  return '—';
}
