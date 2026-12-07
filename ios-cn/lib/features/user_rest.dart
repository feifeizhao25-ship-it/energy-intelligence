/// 论文没有权威来源标记时，界面只说明待审核，不把摘要当定论。
bool paperIsAuthoritative(Map<String, dynamic> paper) {
  if (paper['authoritative'] != true) return false;
  return paper['review_status'] != '待审核';
}

String paperPendingNotice(int count) {
  if (count <= 0) return '本次未检索到匹配论文。没有可引用的权威来源，条目待审核。';
  return '检索到 $count 条，但没有可引用的权威来源。条目待审核，这里不展开正文。';
}

class CompareLine {
  const CompareLine(this.label, this.left, this.right);
  final String label;
  final String left;
  final String right;
}

String _shown(Object? value) {
  if (value == null) return '未填写';
  final text = '$value'.trim();
  return text.isEmpty ? '未填写' : text;
}

/// 只对照项目里已有的名称、类型、状态、省份和容量，不补收益率。
List<CompareLine> compareProjectMaps(Map<String, dynamic> left, Map<String, dynamic> right) {
  String pick(Map<String, dynamic> row, List<String> keys) {
    for (final key in keys) {
      if (row[key] != null && '${row[key]}'.trim().isNotEmpty) return _shown(row[key]);
    }
    return '未填写';
  }

  return [
    CompareLine('名称', pick(left, ['name']), pick(right, ['name'])),
    CompareLine('类型', pick(left, ['projectType', 'type']), pick(right, ['projectType', 'type'])),
    CompareLine('状态', pick(left, ['status']), pick(right, ['status'])),
    CompareLine('省份', pick(left, ['province']), pick(right, ['province'])),
    CompareLine('容量 MW', pick(left, ['capacityMw', 'capacity_mw']), pick(right, ['capacityMw', 'capacity_mw'])),
  ];
}

const demoJourneys = <String, List<String>>{
  '业主路径': ['先填写角色和省份', '建立一个项目', '对比朝向时只使用已保存的测算', '电价以合同填写为准，文件更新后标出待重算'],
  '运维路径': ['接入实测数据后再看性能比', '缺测标出，不插值', '清洗和组串异常只展示已接入的记录'],
  '户用路径': ['用区间说明，不给单点承诺', '合同核对清单逐条对照原文', '不因为免费档推送升级'],
};

const workbenchRoles = ['安装商', '开发', '政府/园区', 'EPC/设计院', '运维', '研究员'];

String roleReason(String role) {
  switch (role) {
    case '政府/园区':
      return '先看政策和电价规则，不展示未审核的收益结论。';
    case 'EPC/设计院':
      return '先核对损耗和设计假设。';
    case '运维':
      return '先看已接入的运行记录，缺测不插值。';
    case '研究员':
      return '先看资料库。没有权威来源时条目待审核。';
    default:
      return '按已保存的项目排列，不预填电价。';
  }
}
