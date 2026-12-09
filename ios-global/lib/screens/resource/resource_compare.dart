/// Missing provider fields stay blank. No power curve and no error bound are assumed.
const String resourceCompareNote =
    'No manufacturer power curve is connected. No error bound is stated.';

String resourceMetric(Object? value, String unit) {
  if (value == null) return 'Not available';
  if (value is num && !value.isFinite) return 'Not available';
  final text = value.toString().trim();
  if (text.isEmpty || text == 'null') return 'Not available';
  return unit.isEmpty ? text : '$text $unit';
}

String resourceClassLabel(Object? value) {
  final text = value?.toString().trim() ?? '';
  if (text.isEmpty || text == 'null') return 'Class not returned';
  return 'Class $text';
}

int compareResourceSites(Map left, Map right) {
  final leftScore = left['solarScore'];
  final rightScore = right['solarScore'];
  if (leftScore is! num && rightScore is! num) return 0;
  if (leftScore is! num) return 1;
  if (rightScore is! num) return -1;
  return rightScore.compareTo(leftScore);
}
