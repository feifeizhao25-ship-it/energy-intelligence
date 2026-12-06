/// 资料卡片上的时效说明。只解释库里已有的 freshness_status，不写成已核验或已审核。
String libraryFreshnessLine(String code) {
  switch (code) {
    case 'current':
      return '时效：在复核期内';
    case 'review_recommended':
      return '时效：接近复核期限，请对照原文';
    case 'stale':
      return '时效：已超过复核期限，请对照原文';
    default:
      return '';
  }
}
