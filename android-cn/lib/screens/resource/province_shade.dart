import 'dart:math' as math;
import 'package:flutter/material.dart';

/// 省级水平面年辐照，来自 runtime/web/src/data/domestic-resources.json 的离线样本。
/// 只收录样本里已有的省。没有的省不补 0。
const Map<String, double> sampleProvinceGhi = {
  '北京': 1443.1,
  '天津': 1445.2,
  '河北': 1491.8,
  '山西': 1538.1,
  '内蒙古': 1696.6,
  '辽宁': 1428.8,
  '吉林': 1429.0,
  '黑龙江': 1405.7,
  '上海': 1366.5,
  '江苏': 1323.0,
  '浙江': 1290.7,
  '安徽': 1304.3,
  '福建': 1361.9,
  '江西': 1309.1,
  '山东': 1428.7,
  '河南': 1353.2,
  '湖北': 1281.6,
  '湖南': 1193.0,
  '广东': 1374.8,
  '广西': 1343.7,
  '海南': 1570.8,
  '重庆': 1096.6,
  '四川': 1149.6,
  '贵州': 1183.5,
  '云南': 1629.9,
  '西藏': 2082.6,
  '陕西': 1401.0,
  '甘肃': 1648.5,
  '青海': 1677.6,
  '宁夏': 1743.6,
  '新疆': 1571.0,
};

/// 按样本自身的最小和最大辐照上色。没有样本的省返回 null，不当成 0。
Color? provinceGhiShade(String province) {
  final value = sampleProvinceGhi[province];
  if (value == null) return null;
  final minV = sampleProvinceGhi.values.reduce(math.min);
  final maxV = sampleProvinceGhi.values.reduce(math.max);
  if (maxV <= minV) return const Color(0xFFE2E8F0);
  final t = (value - minV) / (maxV - minV);
  return Color.lerp(const Color(0xFFE2E8F0), const Color(0xFFF59E0B), t);
}

class ProvinceShadeGrid extends StatelessWidget {
  const ProvinceShadeGrid({super.key});

  @override
  Widget build(BuildContext context) {
    final names = sampleProvinceGhi.keys.toList()..sort();
    return Column(
      key: const Key('provinceShade'),
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text('省级色块', style: Theme.of(context).textTheme.titleMedium),
        const SizedBox(height: 4),
        const Text('颜色来自离线省级辐照样本，不是行政区边界。没有样本的地区不着色。'),
        const SizedBox(height: 8),
        Wrap(
          spacing: 8,
          runSpacing: 8,
          children: [
            for (final name in names)
              Container(
                key: Key('province-$name'),
                width: 72,
                padding: const EdgeInsets.symmetric(vertical: 8, horizontal: 4),
                decoration: BoxDecoration(
                  color: provinceGhiShade(name),
                  borderRadius: BorderRadius.circular(8),
                ),
                child: Text(name, textAlign: TextAlign.center),
              ),
          ],
        ),
      ],
    );
  }
}
