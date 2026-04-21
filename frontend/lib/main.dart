import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import 'providers/game_provider.dart';
import 'screens/combat_screen.dart';
import 'screens/contract_screen.dart';
import 'screens/dashboard_screen.dart';
import 'screens/inventory_screen.dart';
import 'screens/login_screen.dart';
import 'screens/result_screen.dart';
import 'services/game_service.dart';

void main() {
  runApp(const TextRpgApp());
}

class TextRpgApp extends StatelessWidget {
  const TextRpgApp({super.key});

  @override
  Widget build(BuildContext context) {
    return ChangeNotifierProvider(
      create: (_) => GameProvider(GameService()),
      child: MaterialApp(
        title: 'Text RPG MVP',
        theme: ThemeData(useMaterial3: true, colorSchemeSeed: Colors.indigo),
        initialRoute: '/',
        routes: {
          '/': (_) => const LoginScreen(),
          '/dashboard': (_) => const DashboardScreen(),
          '/contracts': (_) => const ContractScreen(),
          '/combat': (_) => const CombatScreen(),
          '/inventory': (_) => const InventoryScreen(),
          '/result': (_) => const ResultScreen(),
        },
      ),
    );
  }
}
