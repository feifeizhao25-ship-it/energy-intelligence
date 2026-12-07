/// Copy a date already present on a source. Do not invent one.
String dataAsOfLine(Map<String, dynamic>? structured) {
  final direct = '${structured?['data_as_of'] ?? ''}'.trim();
  if (direct.isNotEmpty) return direct;
  final dates = <String>[];
  final basis = structured?['basis'];
  if (basis is List) {
    for (final item in basis) {
      if (item is! Map) continue;
      for (final key in ['published_at', 'publish_date', 'retrieved_at']) {
        final value = '${item[key] ?? ''}';
        if (RegExp(r'^\d{4}-\d{2}-\d{2}').hasMatch(value)) dates.add(value.substring(0, 10));
      }
    }
  }
  if (dates.isEmpty) return 'Data as of: the sources do not state a date.';
  dates.sort();
  return 'Data as of: ${dates.last}.';
}
