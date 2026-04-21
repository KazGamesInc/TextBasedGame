import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../providers/game_provider.dart';

class ResultScreen extends StatelessWidget {
  const ResultScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final game = context.watch<GameProvider>();
    return Scaffold(
      appBar: AppBar(title: const Text('Result')),
      body: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text('Latest Outcome'),
            const SizedBox(height: 12),
            Expanded(
              child: SingleChildScrollView(
                child: Text(game.lastResult.isEmpty ? 'No actions yet.' : game.lastResult),
              ),
            ),
            FilledButton(
              onPressed: () => Navigator.popUntil(context, ModalRoute.withName('/dashboard')),
              child: const Text('Back to Dashboard'),
            ),
          ],
        ),
      ),
    );
  }
}
