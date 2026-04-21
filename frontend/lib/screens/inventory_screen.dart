import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../providers/game_provider.dart';

class InventoryScreen extends StatelessWidget {
  const InventoryScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final game = context.watch<GameProvider>();
    final medkits = game.inventory['medkit'] ?? 0;
    return Scaffold(
      appBar: AppBar(title: const Text('Inventory')),
      body: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('Medkits: $medkits'),
            const SizedBox(height: 12),
            FilledButton(
              onPressed: () async {
                await context.read<GameProvider>().useMedkit();
                if (!context.mounted) return;
                Navigator.pushNamed(context, '/result');
              },
              child: const Text('Use Medkit'),
            ),
            if (game.error != null) ...[
              const SizedBox(height: 12),
              Text(game.error!, style: const TextStyle(color: Colors.red)),
            ],
          ],
        ),
      ),
    );
  }
}
