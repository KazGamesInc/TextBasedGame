import 'dart:convert';

import 'package:http/http.dart' as http;
import 'package:flutter/foundation.dart';

import '../models/player.dart';

class GameService {
  GameService({http.Client? client}) : _client = client ?? http.Client();

  final http.Client _client;
  final String baseUrl = kIsWeb ? 'http://localhost:8000' : 'http://10.0.2.2:8000';

  Future<Player> register(String username) async {
    final response = await _client.post(
      Uri.parse('$baseUrl/register'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'username': username}),
    );
    _throwIfFailed(response);
    return Player.fromJson(jsonDecode(response.body));
  }

  Future<Map<String, dynamic>> getPlayerState(int playerId) async {
    final response = await _client.get(Uri.parse('$baseUrl/player/$playerId'));
    _throwIfFailed(response);
    final data = jsonDecode(response.body) as Map<String, dynamic>;
    data['player'] = Player.fromJson(data['player'] as Map<String, dynamic>);
    return data;
  }

  Future<Map<String, dynamic>> startContract(int playerId, String contractType) async {
    return _post('/contract/start', {'player_id': playerId, 'contract_type': contractType});
  }

  Future<Map<String, dynamic>> combatAction(
    int playerId,
    String action, {
    String? statChoice,
    String? itemName,
    String? attackStyle,
  }) async {
    return _post('/combat/action', {
      'player_id': playerId,
      'action': action,
      if (statChoice != null) 'stat_choice': statChoice,
      if (itemName != null) 'item_name': itemName,
      if (attackStyle != null) 'attack_style': attackStyle,
    });
  }

  Future<Map<String, dynamic>> useItem(int playerId, String itemName) async {
    return _post('/use-item', {'player_id': playerId, 'item_name': itemName});
  }

  Future<Map<String, dynamic>> rest(int playerId) async {
    return _post('/rest', {'player_id': playerId});
  }

  Future<Map<String, dynamic>> _post(String path, Map<String, dynamic> body) async {
    final response = await _client.post(
      Uri.parse('$baseUrl$path'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode(body),
    );
    _throwIfFailed(response);
    return jsonDecode(response.body) as Map<String, dynamic>;
  }

  void _throwIfFailed(http.Response response) {
    if (response.statusCode >= 200 && response.statusCode < 300) {
      return;
    }
    String message = 'Request failed (${response.statusCode})';
    try {
      final decoded = jsonDecode(response.body) as Map<String, dynamic>;
      if (decoded['detail'] != null) {
        message = decoded['detail'].toString();
      }
    } catch (_) {}
    throw Exception(message);
  }
}
