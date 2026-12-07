import 'dart:math' as math;
import 'package:flutter/material.dart';

/// 离线省级样本。辐照是年总量，风速是 100 米月样本的平均。没有的省不补 0。
const Map<String, double> sampleIrradiance = {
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

const Map<String, double> sampleWind = {
  '北京': 5.38,
  '天津': 6.23,
  '河北': 4.85,
  '山西': 5.26,
  '内蒙古': 6.36,
  '辽宁': 6.86,
  '吉林': 6.96,
  '黑龙江': 6.59,
  '上海': 6.91,
  '江苏': 5.95,
  '浙江': 5.28,
  '安徽': 5.82,
  '福建': 5.48,
  '江西': 5.39,
  '山东': 5.83,
  '河南': 5.45,
  '湖北': 5.16,
  '湖南': 5.08,
  '广东': 5.53,
  '广西': 5.79,
  '海南': 6.32,
  '重庆': 3.69,
  '四川': 4.08,
  '贵州': 5.85,
  '云南': 5.78,
  '西藏': 3.8,
  '陕西': 3.81,
  '甘肃': 4.28,
  '青海': 3.83,
  '宁夏': 5.25,
  '新疆': 4.42,
};

enum ResourceLayerKind { irradiance, wind }

Map<String, double> sampleForLayer(ResourceLayerKind kind) =>
    kind == ResourceLayerKind.irradiance ? sampleIrradiance : sampleWind;

Color? layerShade(ResourceLayerKind kind, String province) {
  final table = sampleForLayer(kind);
  final value = table[province];
  if (value == null) return null;
  final minV = table.values.reduce(math.min);
  final maxV = table.values.reduce(math.max);
  if (maxV <= minV) return const Color(0xFFE2E8F0);
  final t = (value - minV) / (maxV - minV);
  final end = kind == ResourceLayerKind.irradiance ? const Color(0xFFF59E0B) : const Color(0xFF0284C7);
  return Color.lerp(const Color(0xFFE2E8F0), end, t);
}

class ResourceLayerPanel extends StatefulWidget {
  const ResourceLayerPanel({super.key});

  @override
  State<ResourceLayerPanel> createState() => _ResourceLayerPanelState();
}

class _ResourceLayerPanelState extends State<ResourceLayerPanel> {
  ResourceLayerKind _kind = ResourceLayerKind.irradiance;

  @override
  Widget build(BuildContext context) {
    final names = sampleForLayer(_kind).keys.toList()..sort();
    return Column(
      key: const Key('resourceLayers'),
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text('资源图层', style: Theme.of(context).textTheme.titleMedium),
        const SizedBox(height: 4),
        const Text('图层用离线省级样本，不是卫星实况，也不是行政区边界。'),
        const SizedBox(height: 8),
        Wrap(
          spacing: 8,
          children: [
            ChoiceChip(
              key: const Key('layerIrradiance'),
              label: const Text('辐照'),
              selected: _kind == ResourceLayerKind.irradiance,
              onSelected: (_) => setState(() => _kind = ResourceLayerKind.irradiance),
            ),
            ChoiceChip(
              key: const Key('layerWind'),
              label: const Text('风速'),
              selected: _kind == ResourceLayerKind.wind,
              onSelected: (_) => setState(() => _kind = ResourceLayerKind.wind),
            ),
          ],
        ),
        const SizedBox(height: 8),
        Wrap(
          spacing: 8,
          runSpacing: 8,
          children: [
            for (final name in names)
              Container(
                key: Key('layer-$name'),
                width: 72,
                padding: const EdgeInsets.symmetric(vertical: 8),
                decoration: BoxDecoration(color: layerShade(_kind, name), borderRadius: BorderRadius.circular(8)),
                child: Text(name, textAlign: TextAlign.center),
              ),
          ],
        ),
      ],
    );
  }
}
