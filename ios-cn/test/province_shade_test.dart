import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:energy_app/screens/resource/province_shade.dart';

void main() {
  test('样本里的省按辐照上色，没有的省不是 0', () {
    expect(sampleProvinceGhi['浙江'], 1290.7);
    expect(provinceGhiShade('不存在的省'), isNull);
    expect(provinceGhiShade('西藏'), isNot(provinceGhiShade('重庆')));
  });
}
