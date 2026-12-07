import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:energy_global_ios/screens/resource/interactive_map.dart';

void main() {
  test('projects without coordinates are not plotted', () {
    final points = projectMapPoints([
      {'id': 'a', 'name': 'East', 'lat': 39.8, 'lng': -98.5},
      {'id': 'b', 'name': 'Unset', 'lat': 0, 'lng': 0, 'stations': [{'id': 's1', 'name': 'Unit 1', 'lat': 40.1, 'lng': -105.2}]},
    ]);
    expect(points.map((point) => point.id), ['a', 's1']);
  });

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

  testWidgets('a saved location is drawn on the map', (t) async {
    await t.pumpWidget(MaterialApp(
      home: MapScreen(
        tileBuilder: (_) => const ColoredBox(color: Color(0xFFCBD5E1)),
        points: const [MapPoint(id: 'a', label: 'East', lat: 39.8, lng: -98.5)],
      ),
    ));
    expect(find.byKey(const Key('projectPoint-a')), findsOneWidget);
    expect(find.text('1 saved locations'), findsOneWidget);
  });

  testWidgets('tapping the map updates the coordinate readout', (t) async {
    await t.pumpWidget(MaterialApp(home: MapScreen(tileBuilder: (_) => const ColoredBox(color: Color(0xFFCBD5E1)))));
    await t.pump();
    final before = t.widget<Text>(find.byKey(const Key('mapCoordinates'))).data;
    await t.drag(find.byKey(const Key('interactiveMapGesture')), const Offset(80, 0));
    await t.pump();
    expect(t.widget<Text>(find.byKey(const Key('mapCoordinates'))).data, isNot(before));
  });
}
