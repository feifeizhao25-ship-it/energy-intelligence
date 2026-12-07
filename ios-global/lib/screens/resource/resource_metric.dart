/// A missing reading stays N/A. It is not shown as zero.
String resourceMetric(Object? raw, {int digits = 1, String suffix = ''}) {
  if (raw is! num) return 'N/A';
  final text = raw.toStringAsFixed(digits);
  return suffix.isEmpty ? text : '$text$suffix';
}

String turbulencePercent(Object? raw) {
  if (raw is! num) return 'N/A';
  return '${(raw * 100).toStringAsFixed(1)}%';
}
