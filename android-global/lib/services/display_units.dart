import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';

/// Temperature and area units for EnergyIQ. Defaults stay Celsius and square metres,
/// which is what the resource screens already show. Settings persists the choice.
class DisplayUnits {
  DisplayUnits({this.fahrenheit = false, this.squareFeet = false});

  static const tempKey = 'ei_unit_f';
  static const areaKey = 'ei_unit_ft2';
  static const metresToFeet = 10.76391041671;

  final bool fahrenheit;
  final bool squareFeet;

  static final current = ValueNotifier<DisplayUnits>(DisplayUnits());

  static Future<DisplayUnits> load() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      return DisplayUnits(
        fahrenheit: prefs.getBool(tempKey) ?? false,
        squareFeet: prefs.getBool(areaKey) ?? false,
      );
    } catch (_) {
      return DisplayUnits();
    }
  }

  static Future<void> refresh() async {
    current.value = await load();
  }

  static Future<void> set({bool? fahrenheit, bool? squareFeet}) async {
    final next = DisplayUnits(
      fahrenheit: fahrenheit ?? current.value.fahrenheit,
      squareFeet: squareFeet ?? current.value.squareFeet,
    );
    current.value = next;
    try {
      final prefs = await SharedPreferences.getInstance();
      await prefs.setBool(tempKey, next.fahrenheit);
      await prefs.setBool(areaKey, next.squareFeet);
    } catch (_) {}
  }

  String temperature(double celsius) {
    if (!fahrenheit) return '${celsius.toStringAsFixed(1)} °C';
    return '${(celsius * 9 / 5 + 32).toStringAsFixed(1)} °F';
  }

  String irradiancePerYear(double kwhPerM2) {
    if (!squareFeet) return '${kwhPerM2.toStringAsFixed(1)} kWh/m²/year';
    return '${(kwhPerM2 / metresToFeet).toStringAsFixed(2)} kWh/ft²/year';
  }

  String powerDensity(double wattsPerM2) {
    if (!squareFeet) return '${wattsPerM2.toStringAsFixed(1)} W/m²';
    return '${(wattsPerM2 / metresToFeet).toStringAsFixed(2)} W/ft²';
  }
}

/// Reloads saved units and rebuilds when Settings changes them.
mixin UnitListener<T extends StatefulWidget> on State<T> {
  @override
  void initState() {
    super.initState();
    DisplayUnits.current.addListener(_onDisplayUnits);
    DisplayUnits.refresh();
  }

  void _onDisplayUnits() {
    if (mounted) setState(() {});
  }

  @override
  void dispose() {
    DisplayUnits.current.removeListener(_onDisplayUnits);
    super.dispose();
  }
}
