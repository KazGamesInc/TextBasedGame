import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../providers/game_provider.dart';

class DashboardScreen extends StatelessWidget {
  const DashboardScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final game = context.watch<GameProvider>();
    final player = game.player;
    if (player == null) {
      return const Scaffold(body: Center(child: Text('No player loaded.')));
    }
    return Scaffold(
      appBar: AppBar(title: const Text('Dashboard')),
      body: RefreshIndicator(
        onRefresh: context.read<GameProvider>().refreshPlayerState,
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            Text(player.username, style: Theme.of(context).textTheme.headlineSmall),
            const SizedBox(height: 8),
            Text('HP: ${player.hp}/${player.maxHp}'),
            Text('Fatigue: ${player.fatigue}/100'),
            Text('Level: ${player.level}  XP: ${player.xp}'),
            Text('Gold: ${player.gold}'),
            const Divider(height: 24),
            Text('STR ${player.strength} | DEX ${player.dexterity} | INT ${player.intelligence} | WIL ${player.willpower}'),
            const SizedBox(height: 24),
            FilledButton(
              onPressed: () => Navigator.pushNamed(context, '/contracts'),
              child: const Text('Contracts'),
            ),
            OutlinedButton(
              onPressed: () => Navigator.pushNamed(context, '/inventory'),
              child: const Text('Inventory'),
            ),
            OutlinedButton(
              onPressed: () async {
                await context.read<GameProvider>().rest();
                if (!context.mounted) return;
                Navigator.pushNamed(context, '/result');
              },
              child: const Text('Rest'),
            ),
          ],
        ),
      ),
    );
  }
}
