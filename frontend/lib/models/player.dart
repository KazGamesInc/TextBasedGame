class Player {
  final int id;
  final String username;
  final int hp;
  final int maxHp;
  final int strength;
  final int dexterity;
  final int intelligence;
  final int willpower;
  final int level;
  final int xp;
  final int gold;
  final int fatigue;

  const Player({
    required this.id,
    required this.username,
    required this.hp,
    required this.maxHp,
    required this.strength,
    required this.dexterity,
    required this.intelligence,
    required this.willpower,
    required this.level,
    required this.xp,
    required this.gold,
    required this.fatigue,
  });

  factory Player.fromJson(Map<String, dynamic> json) {
    return Player(
      id: json['id'],
      username: json['username'],
      hp: json['hp'],
      maxHp: json['max_hp'],
      strength: json['strength'],
      dexterity: json['dexterity'],
      intelligence: json['intelligence'],
      willpower: json['willpower'],
      level: json['level'],
      xp: json['xp'],
      gold: json['gold'],
      fatigue: json['fatigue'],
    );
  }
}
