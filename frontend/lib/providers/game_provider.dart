import 'package:flutter/foundation.dart';

import '../models/player.dart';
import '../services/game_service.dart';

class GameProvider extends ChangeNotifier {
  GameProvider(this._service);

  final GameService _service;

  Player? player;
  Map<String, int> inventory = {};
  Map<String, dynamic>? activeEnemy;
  String lastResult = '';
  List<String> combatLog = [];
  bool isLoading = false;
  String? error;

  bool get hasActiveCombat => activeEnemy != null;

  Future<void> register(String username) async {
    await _run(() async {
      player = await _service.register(username);
      await refreshPlayerState();
    });
  }

  Future<void> refreshPlayerState() async {
    if (player == null) return;
    await _run(() async {
      final data = await _service.getPlayerState(player!.id);
      player = data['player'] as Player;
      inventory = Map<String, int>.from(data['inventory'] as Map);
    }, toggleLoading: false);
  }

  Future<void> startContract(String contractType) async {
    if (player == null) return;
    await _run(() async {
      final result = await _service.startContract(player!.id, contractType);
      if (result['status'] == 'combat_started') {
        activeEnemy = Map<String, dynamic>.from(result['enemy'] as Map);
        final enemyName = activeEnemy?['name'] ?? 'Enemy';
        lastResult = 'A dangerous enemy appears.';
        combatLog = [
          '$enemyName appears.',
          'Enemy profile: ${activeEnemy?['profile'] ?? 'unknown'}.',
        ];
        error = null;
      } else {
        lastResult = result.toString();
      }
      await refreshPlayerState();
    });
  }

  Future<void> doCombatAction(
    String action, {
    String? statChoice,
    String? itemName,
    String? attackStyle,
  }) async {
    if (player == null) return;
    await _run(() async {
      final result = await _service.combatAction(
        player!.id,
        action,
        statChoice: statChoice,
        itemName: itemName,
        attackStyle: attackStyle,
      );
      if (result.containsKey('enemy')) {
        activeEnemy = Map<String, dynamic>.from(result['enemy'] as Map);
      }
      if (result['status'] == 'victory' || result['status'] == 'defeat' || result['status'] == 'fled') {
        activeEnemy = null;
      }
      final events = _formatCombatEvents(result['events']);
      if (events.isNotEmpty) {
        combatLog = events;
        lastResult = events.join('\n');
      } else {
        lastResult = result.toString();
      }
      await refreshPlayerState();
    });
  }

  Future<void> useMedkit() async {
    if (player == null) return;
    await _run(() async {
      final result = await _service.useItem(player!.id, 'medkit');
      lastResult = result.toString();
      await refreshPlayerState();
    });
  }

  Future<void> rest() async {
    if (player == null) return;
    await _run(() async {
      final result = await _service.rest(player!.id);
      lastResult = result.toString();
      await refreshPlayerState();
    });
  }

  Future<void> _run(Future<void> Function() action, {bool toggleLoading = true}) async {
    if (toggleLoading) {
      isLoading = true;
      error = null;
      notifyListeners();
    }
    try {
      await action();
    } catch (e) {
      error = e.toString();
    } finally {
      isLoading = false;
      notifyListeners();
    }
  }

  List<String> _formatCombatEvents(dynamic rawEvents) {
    if (rawEvents is! List) return [];
    final lines = <String>[];
    for (final event in rawEvents) {
      if (event is! Map) continue;
      final type = event['type']?.toString() ?? '';
      switch (type) {
        case 'fatigue':
          lines.add('Fatigue +${event['amount']} (now ${event['fatigue_after']}).');
          break;
        case 'player_attack':
          final crit = event['critical'] == true ? ' CRITICAL!' : '';
          final style = event['attack_style'] == 'punch' ? 'Punch' : 'Weapon attack';
          lines.add('$style hits for ${event['damage']} damage.$crit');
          break;
        case 'dodge':
          final success = event['success'] == true;
          final procChance = event['counter_attack_proc_chance'] ?? 25;
          if (success) {
            lines.add('Dodge successful. Counterattack proc chance: $procChance%.');
          } else {
            lines.add('Dodge failed.');
          }
          break;
        case 'dodge_counter':
          final crit = event['critical'] == true ? ' CRITICAL!' : '';
          lines.add('Counterattack procs! You hit for ${event['damage']} damage.$crit');
          break;
        case 'dodge_counter_miss':
          lines.add('No counterattack proc this turn.');
          break;
        case 'dodge_fail_penalty':
          lines.add('Dodge fail penalty: +10% incoming damage this turn.');
          break;
        case 'flee':
          final chance = event['chance'];
          final outcome = event['success'] == true ? 'You escaped combat.' : 'You failed to flee.';
          lines.add('$outcome (flee chance: $chance%)');
          lines.add('Flee success has a ${event['penalty_proc_chance'] ?? 15}% penalty proc chance.');
          break;
        case 'flee_penalty':
          final penalty = event['penalty'] as Map?;
          if (penalty?['type'] == 'gold') {
            lines.add('Flee penalty: lost ${penalty?['amount']} gold.');
          } else {
            lines.add('Flee penalty: lost 1 ${penalty?['item_name']}.');
          }
          break;
        case 'heal':
          if (event['skipped'] == true) {
            lines.add('You are already at full HP. Heal cancelled.');
          } else {
            lines.add('You use ${event['item_name']} and heal ${event['amount']} HP.');
          }
          break;
        case 'block':
          lines.add('You block and reduce incoming damage this turn.');
          break;
        case 'block_mitigation':
          lines.add('Block mitigates damage ${event['damage_before']} -> ${event['damage_after']}.');
          break;
        case 'enemy_attack':
          final action = event['action']?.toString() ?? 'attack';
          final name = event['name']?.toString() ?? 'Enemy';
          lines.add('$name uses $action for ${event['damage']} damage.');
          break;
        case 'enemy_action':
          final name = event['name']?.toString() ?? 'Enemy';
          lines.add('$name (${event['profile']}) chooses ${event['action']}.');
          break;
        case 'turn_start':
          lines.add('--- Turn ${event['turn']} ---');
          break;
        case 'enemy_guard':
          final name = event['name']?.toString() ?? 'Enemy';
          lines.add('$name guards and does not attack this turn.');
          break;
        case 'victory':
          final rewards = event['rewards'] as Map?;
          lines.add('Victory! +${rewards?['xp'] ?? 0} XP, +${rewards?['gold'] ?? 0} gold.');
          break;
        case 'defeat':
          lines.add('You were defeated.');
          break;
        case 'turn_end':
          final status = event['status']?.toString() ?? 'ongoing';
          if (status == 'ongoing') {
            lines.add('Turn ends. Combat continues.');
          }
          break;
      }
    }
    return lines;
  }
}
