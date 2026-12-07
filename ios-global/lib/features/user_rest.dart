bool paperIsAuthoritative(Map<String, dynamic> paper) {
  if (paper['authoritative'] != true) return false;
  return paper['review_status'] != 'Pending review';
}

String paperPendingNotice(int count) {
  if (count <= 0) return 'No matching papers. Nothing here has an authoritative source, so the entries stay under review.';
  return 'Found $count entries, but none has an authoritative source. They stay under review and the text is not shown.';
}

class CompareLine {
  const CompareLine(this.label, this.left, this.right);
  final String label;
  final String left;
  final String right;
}

String _shown(Object? value) {
  if (value == null) return 'Not entered';
  final text = '$value'.trim();
  return text.isEmpty ? 'Not entered' : text;
}

List<CompareLine> compareProjectMaps(Map<String, dynamic> left, Map<String, dynamic> right) {
  String pick(Map<String, dynamic> row, List<String> keys) {
    for (final key in keys) {
      if (row[key] != null && '${row[key]}'.trim().isNotEmpty) return _shown(row[key]);
    }
    return 'Not entered';
  }

  return [
    CompareLine('Name', pick(left, ['name']), pick(right, ['name'])),
    CompareLine('Type', pick(left, ['projectType', 'type']), pick(right, ['projectType', 'type'])),
    CompareLine('Status', pick(left, ['status']), pick(right, ['status'])),
    CompareLine('Region', pick(left, ['province', 'region']), pick(right, ['province', 'region'])),
    CompareLine('Capacity MW', pick(left, ['capacityMw', 'capacity_mw']), pick(right, ['capacityMw', 'capacity_mw'])),
  ];
}

const demoJourneys = <String, List<String>>{
  'Owner path': ['Enter a role and region first', 'Create a project', 'Compare orientations only from saved runs', 'Use the contract price the user enters'],
  'Operations path': ['Wait for measured data before a performance ratio', 'Mark missing samples and do not interpolate', 'Show only connected maintenance records'],
};

const workbenchRoles = ['Installer', 'Developer', 'Owner', 'Engineer', 'Operator', 'Analyst'];

String roleReason(String role) {
  switch (role) {
    case 'Engineer':
      return 'Check losses and design assumptions first.';
    case 'Operator':
      return 'Use connected operating records. Do not fill gaps.';
    case 'Analyst':
      return 'Start with the library. Entries without an authoritative source stay under review.';
    default:
      return 'Order saved projects only. Do not prefill a price.';
  }
}
