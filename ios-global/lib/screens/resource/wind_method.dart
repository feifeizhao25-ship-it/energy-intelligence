/// Show the power-density method the provider returned. Do not invent one.
String windMethodNote(Map<String, dynamic>? result) {
  final method = result?['wpd_method']?.toString().trim() ?? '';
  if (method.isEmpty) return 'No power-density method was returned.';
  return method;
}
