import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../providers/game_provider.dart';

class ContractScreen extends StatelessWidget {
  const ContractScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final game = context.watch<GameProvider>();
    return Scaffold(
      appBar: AppBar(title: const Text('Contracts')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          _contractButton(context, game, 'hunt', 'Hunt (combat)'),
          _contractButton(context, game, 'scavenge', 'Scavenge'),
          _contractButton(context, game, 'escort', 'Escort'),
          if (game.error != null) ...[
            const SizedBox(height: 12),
            Text(game.error!, style: const TextStyle(color: Colors.red)),
          ],
        ],
      ),
    );
  }

  Widget _contractButton(BuildContext context, GameProvider game, String type, String label) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: FilledButton(
        onPressed: game.isLoading
            ? null
            : () async {
                await context.read<GameProvider>().startContract(type);
                if (!context.mounted) return;
                if (context.read<GameProvider>().hasActiveCombat) {
                  Navigator.pushNamed(context, '/combat');
                } else {
                  Navigator.pushNamed(context, '/result');
                }
              },
        child: Text(label),
      ),
    );
  }
}
