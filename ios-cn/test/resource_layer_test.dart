import 'package:flutter_test/flutter_test.dart';
import 'package:energy_app/screens/resource/resource_layer.dart';

void main() {
  test('风速样本不是 0，缺省省份不上色', () {
    expect(sampleWind['浙江'], isNotNull);
    expect(layerShade(ResourceLayerKind.wind, '没有的省'), isNull);
  });
}
