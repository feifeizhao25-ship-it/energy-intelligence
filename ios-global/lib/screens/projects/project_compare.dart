import '../../utils/project_display.dart';

class CompareLine {
  const CompareLine(this.label, this.left, this.right);
  final String label;
  final String left;
  final String right;
}

const compareNeedsTwoProjects =
    'Save at least two projects before comparing. No return is shown.';

String _shown(Object? value) {
  if (value == null) return 'Not entered';
  final text = '$value'.trim();
  return text.isEmpty ? 'Not entered' : text;
}

String _pick(Map<String, dynamic> row, List<String> keys) {
  for (final key in keys) {
    if (row[key] != null && '${row[key]}'.trim().isNotEmpty) return _shown(row[key]);
  }
  return 'Not entered';
}

/// Saved fields only. Returns null when there are fewer than two projects,
/// so the screen does not invent a return, a price, or a missing capacity.
List<CompareLine>? compareSavedProjects(List<Map<String, dynamic>> projects) {
  if (projects.length < 2) return null;
  final left = projects[0];
  final right = projects[1];
  final leftPlace = projectLocationText(left['location']);
  final rightPlace = projectLocationText(right['location']);
  return [
    CompareLine('Name', _pick(left, ['name']), _pick(right, ['name'])),
    CompareLine('Technology', _pick(left, ['technology', 'type']), _pick(right, ['technology', 'type'])),
    CompareLine('Status', _pick(left, ['status']), _pick(right, ['status'])),
    CompareLine('Place', leftPlace ?? _pick(left, ['province', 'region']), rightPlace ?? _pick(right, ['province', 'region'])),
    CompareLine('Capacity', projectCapacityText(left) ?? 'Not entered', projectCapacityText(right) ?? 'Not entered'),
  ];
}
