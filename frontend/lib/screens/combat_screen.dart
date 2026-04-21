import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../providers/game_provider.dart';

class CombatScreen extends StatelessWidget {
  const CombatScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final game = context.watch<GameProvider>();
    final enemy = game.activeEnemy;
    return Scaffold(
      appBar: AppBar(title: const Text('Combat')),
      body: Padding(
        padding: const EdgeInsets.all(16),
        child: enemy == null
            ? const Center(child: Text('No active enemy.'))
            : Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'You HP: ${game.player?.hp ?? '-'} / ${game.player?.maxHp ?? '-'}  Fatigue: ${game.player?.fatigue ?? '-'}',
                  ),
                  Text(
                    'STR ${game.player?.strength ?? '-'} | DEX ${game.player?.dexterity ?? '-'} | INT ${game.player?.intelligence ?? '-'} | WIL ${game.player?.willpower ?? '-'}',
                  ),
                  const SizedBox(height: 8),
                  Text(
                    '${enemy['name'] ?? 'Enemy'}  HP: ${enemy['hp']}  ATK: ${enemy['attack']}  DEX: ${enemy['dexterity'] ?? '-'}',
                    style: const TextStyle(color: Colors.red),
                  ),
                  Text('Enemy profile: ${enemy['profile'] ?? 'unknown'}'),
                  const SizedBox(height: 24),
                  Wrap(
                    spacing: 12,
                    runSpacing: 12,
                    children: [
                      FilledButton(
                        onPressed: () => _act(context, 'attack', attackStyle: 'weapon'),
                        child: const Text('Weapon Attack'),
                      ),
                      FilledButton.tonal(
                        onPressed: () => _act(context, 'attack', attackStyle: 'punch'),
                        child: const Text('Punch'),
                      ),
                      OutlinedButton(
                        onPressed: () => _act(context, 'dodge'),
                        child: const Text('Dodge'),
                      ),
                      OutlinedButton(
                        onPressed: () => _act(context, 'block'),
                        child: const Text('Block'),
                      ),
                      OutlinedButton(
                        onPressed: () => _act(context, 'flee'),
                        child: const Text('Flee'),
                      ),
                      PopupMenuButton<String>(
                        onSelected: (item) => _act(context, 'heal', itemName: item),
                        itemBuilder: (context) => const [
                          PopupMenuItem(value: 'medkit', child: Text('Heal: Medkit')),
                          PopupMenuItem(value: 'food', child: Text('Heal: Food')),
                        ],
                        child: const Padding(
                          padding: EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                          child: Text('Heal'),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 16),
                  if (game.combatLog.isNotEmpty)
                    Expanded(
                      child: ListView.builder(
                        itemCount: game.combatLog.length,
                        itemBuilder: (context, index) {
                          final line = game.combatLog[index];
                          final isEnemyLine =
                              line.startsWith('${enemy['name'] ?? 'Enemy'}') || line.startsWith('Enemy');
                          return Text(
                            '• $line',
                            style: TextStyle(color: isEnemyLine ? Colors.red : null),
                          );
                        },
                      ),
                    ),
                  Text(game.error ?? ''),
                ],
              ),
      ),
    );
  }

  Future<void> _act(
    BuildContext context,
    String action, {
    String? itemName,
    String? attackStyle,
  }) async {
    await context.read<GameProvider>().doCombatAction(
          action,
          statChoice: 'strength',
          itemName: itemName,
          attackStyle: attackStyle,
        );
    if (!context.mounted) return;
    if (!context.read<GameProvider>().hasActiveCombat) {
      Navigator.pushReplacementNamed(context, '/result');
    }
  }
}
