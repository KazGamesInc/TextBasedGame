import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../providers/game_provider.dart';

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key});

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _controller = TextEditingController();

  @override
  Widget build(BuildContext context) {
    final game = context.watch<GameProvider>();
    return Scaffold(
      appBar: AppBar(title: const Text('Register')),
      body: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          children: [
            TextField(
              controller: _controller,
              decoration: const InputDecoration(labelText: 'Username'),
            ),
            const SizedBox(height: 16),
            FilledButton(
              onPressed: game.isLoading
                  ? null
                  : () async {
                      await context.read<GameProvider>().register(_controller.text.trim());
                      if (!context.mounted) return;
                      if (context.read<GameProvider>().player != null) {
                        Navigator.pushReplacementNamed(context, '/dashboard');
                      }
                    },
              child: const Text('Enter World'),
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
