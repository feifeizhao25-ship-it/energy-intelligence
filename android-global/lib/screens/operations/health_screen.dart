import 'package:flutter/material.dart';
import '../../theme/app_theme.dart';

/// Shown when no plant health reading has been saved. No score is invented.
const healthNotConnected = 'No health reading is connected. No score or fault is shown.';

class HealthScreen extends StatelessWidget {
  const HealthScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Plant Health'),
        elevation: 0,
        backgroundColor: context.eiCard,
        foregroundColor: context.eiBody,
      ),
      body: Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Text(
            healthNotConnected,
            key: const Key('healthEmpty'),
            textAlign: TextAlign.center,
            style: TextStyle(fontSize: 16, height: 1.4, color: context.eiBody),
          ),
        ),
      ),
    );
  }
}
