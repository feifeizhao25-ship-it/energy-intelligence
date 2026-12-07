import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:energy_global/screens/resource/interactive_map.dart';
import 'package:energy_global/screens/resource/solar_resource_screen.dart';

void main() {
  test('dragging the basemap moves the center', () {
    final next = globalMapShift(39.8, -98.5, 4, 256, 0);
    expect(next.lng, isNot(closeTo(-98.5, 0.01)));
  });

  test('tile urls use the configured template and contain no secret', () {
    final url = globalTileUrl(4, 3, 5);
    expect(url, contains('tile.openstreetmap.org'));
    expect(url, contains('/4/3/5.png'));
    expect(url, isNot(contains('key=')));
  });

  testWidgets('solar assessment picks a point on the basemap', (t) async {
    await t.pumpWidget(MaterialApp(home: SolarResourceScreen(tileBuilder: (_) => const ColoredBox(color: Color(0xFFCBD5E1)))));
    await t.pump();
    expect(find.byKey(const Key('osmAttribution')), findsOneWidget);
    final field = t.widget<TextField>(find.byType(TextField).first);
    await t.tapAt(t.getCenter(find.byKey(const Key('interactiveMapGesture'))) + const Offset(30, 12));
    await t.pump();
    expect(field.controller!.text, isNotEmpty);
  });

  testWidgets('tapping the map updates the coordinate readout', (t) async {
    await t.pumpWidget(MaterialApp(home: MapScreen(tileBuilder: (_) => const ColoredBox(color: Color(0xFFCBD5E1)))));
    await t.pump();
    final before = t.widget<Text>(find.byKey(const Key('mapCoordinates'))).data;
    await t.drag(find.byKey(const Key('interactiveMapGesture')), const Offset(80, 0));
    await t.pump();
    expect(t.widget<Text>(find.byKey(const Key('mapCoordinates'))).data, isNot(before));
    expect(find.byKey(const Key('osmAttribution')), findsOneWidget);
    expect(find.byTooltip('Zoom in'), findsOneWidget);
  });
}
