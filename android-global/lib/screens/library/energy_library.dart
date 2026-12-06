// Energy Intelligence · Reference Library (global edition). Runtime reads GET /api/v1/library/entries only.
// The bundled JSON is not a second source of policy text.
import 'package:flutter/material.dart';

import 'library_strings_en.dart';
import 'library_binding.dart';
import 'reference_library_page.dart';

const String kEnergyLibraryAsset = 'assets/library/energy_library_intl_v1.json';

final LibraryStrings kEnergyLibraryStrings = libraryStringsEn(
  title: 'Reference Library',
  intro: 'Market data, outlooks and auction results from EIA, IEA, Ember and UK DESNZ. Every entry names its source, date and licence.',
  footer: 'Summaries of public sources, not legal or investment advice. Figures can be revised; check the original. Entries that are not yet reviewed are hidden and are never used by the AI assistant.',
);

class EnergyLibraryPage extends StatelessWidget {
  const EnergyLibraryPage({super.key});

  @override
  Widget build(BuildContext context) => ReferenceLibraryPage(
        strings: kEnergyLibraryStrings,
        live: energyLibraryLiveApi(),
      );
}

/// Entry shown in Settings; hidden until at least one reviewed entry exists.
class EnergyLibraryEntry extends StatelessWidget {
  const EnergyLibraryEntry({super.key});

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 4),
        child: ListTile(
          key: const Key('openLibrary'),
          leading: const Icon(Icons.menu_book_outlined),
          title: const Text('Reference Library'),
          subtitle: const Text('Written from original sources, with dates and licences'),
          trailing: const Icon(Icons.chevron_right),
          onTap: () => Navigator.of(context).pushNamed('/library'),
        ),
      );
}
