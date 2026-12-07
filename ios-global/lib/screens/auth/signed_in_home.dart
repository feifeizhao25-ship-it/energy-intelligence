import 'package:flutter/widgets.dart';

/// The signed-in home is the root. Login and sign-up must not stay underneath it.
void openSignedInHome(BuildContext context) {
  Navigator.of(context).pushNamedAndRemoveUntil('/main', (route) => false);
}
