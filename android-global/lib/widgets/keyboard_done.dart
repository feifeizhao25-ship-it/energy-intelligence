import 'package:flutter/material.dart';

/// Puts a Done control above the numeric keyboard so it can be dismissed.
class KeyboardDoneLayer extends StatelessWidget {
  const KeyboardDoneLayer({super.key, required this.child, this.english = false});

  final Widget child;
  final bool english;

  @override
  Widget build(BuildContext context) {
    final inset = MediaQuery.viewInsetsOf(context).bottom;
    return Stack(
      children: [
        child,
        if (inset > 0)
          Positioned(
            left: 0,
            right: 0,
            bottom: inset,
            child: Material(
              color: const Color(0xFFF8FAFC),
              elevation: 6,
              child: Align(
                alignment: Alignment.centerRight,
                child: TextButton(
                  key: const Key('keyboardDone'),
                  onPressed: () => FocusManager.instance.primaryFocus?.unfocus(),
                  child: Text(english ? 'Done' : 'Done'),
                ),
              ),
            ),
          ),
      ],
    );
  }
}
