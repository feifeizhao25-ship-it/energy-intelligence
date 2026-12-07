import 'package:energy_global_ios/screens/ai_assistant/ai_assistant_screen.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('a recommendation is replaced before it is shown', () {
    expect(presentAnswer('I recommend investing in this plant.'), bottomLineNotice);
    expect(presentAnswer('This site is worth investing.'), bottomLineNotice);
    expect(presentAnswer('Guaranteed returns if you finance it now.'), bottomLineNotice);
    expect(presentAnswer('You should buy the offtake.'), bottomLineNotice);
  });

  test('the notice and an ordinary explanation stay', () {
    expect(presentAnswer(bottomLineNotice), bottomLineNotice);
    expect(presentAnswer('Not investment advice. The tariff is the contract price.'), contains('Not investment advice'));
    expect(presentAnswer('### Capacity factor\nAnnual energy divided by rated energy.'), 'Capacity factor\nAnnual energy divided by rated energy.');
  });
}
