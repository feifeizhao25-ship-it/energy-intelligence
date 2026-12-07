List<Map<String, dynamic>> policiesForRegion(List<Map<String, dynamic>> rows, String region) {
  final wanted = region.trim();
  if (wanted.isEmpty || wanted == 'All') return rows;
  return rows.where((row) {
    final value = '${row['region'] ?? row['jurisdiction'] ?? ''}'.trim();
    return value == wanted;
  }).toList();
}
