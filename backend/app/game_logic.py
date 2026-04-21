import random
from typing import Dict, Optional, Tuple

from sqlalchemy.orm import Session

from . import models

MAX_FATIGUE = 100


def clamp(value: float, minimum: float, maximum: float) -> float:
    return max(minimum, min(maximum, value))


def apply_fatigue(player: models.Player, amount: int) -> None:
    player.fatigue = int(clamp(player.fatigue + amount, 0, MAX_FATIGUE))


def roll_damage(player: models.Player, attack_style: str = "weapon") -> Tuple[int, bool]:
    damage = (player.strength * 2) + random.randint(1, 6)
    crit_chance = player.dexterity + (player.intelligence / 2)
    if attack_style == "punch":
        damage = int(damage * 0.8)
        crit_chance += 15
    is_crit = random.randint(1, 100) <= int(clamp(crit_chance, 0, 100))
    if is_crit:
        damage *= 1.5
    fatigue_penalty = damage * (player.fatigue / 200)
    final_damage = max(1, int(damage - fatigue_penalty))
    return final_damage, is_crit


def roll_dodge_success(player: models.Player) -> bool:
    dodge_chance = player.dexterity * 2
    fatigue_penalty = player.fatigue * 0.5
    final_dodge = max(5, dodge_chance - fatigue_penalty)
    roll = random.randint(1, 100)
    return roll <= final_dodge


def roll_flee_success(player: models.Player) -> bool:
    flee_chance = 40 + (player.dexterity * 2) - player.fatigue
    flee_chance = int(clamp(flee_chance, 10, 90))
    roll = random.randint(1, 100)
    return roll <= flee_chance


def enemy_from_player_level(player_level: int) -> Dict[str, object]:
    enemy_name = random.choice(
        [
            "Ashfang Raider",
            "Grimroot Stalker",
            "Ironjaw Brute",
            "Nightveil Cutthroat",
            "Wraithclaw Hunter",
        ]
    )
    return {
        "name": enemy_name,
        "level": player_level,
        "hp": random.randint(20, 40) + (player_level * 5),
        "attack": random.randint(3, 6) + (player_level * 2),
        "dexterity": random.randint(4, 9) + player_level,
    }


def pick_enemy_profile() -> str:
    return random.choice(["aggressive", "defensive", "cunning"])


def choose_enemy_action(enemy: Dict[str, object], player: models.Player) -> str:
    profile = str(enemy.get("profile", "aggressive"))
    hp = int(enemy.get("hp", 1))
    max_hp = int(enemy.get("max_hp", hp))
    hp_ratio = hp / max(1, max_hp)

    if profile == "aggressive":
        # Aggressive enemies mostly attack, especially when low HP.
        attack_weight = 85 if hp_ratio < 0.4 else 75
        return "attack" if random.randint(1, 100) <= attack_weight else "power_strike"
    if profile == "defensive":
        # Defensive enemies are more likely to guard when they are hurt.
        guard_weight = 45 if hp_ratio < 0.5 else 25
        return "guard" if random.randint(1, 100) <= guard_weight else "attack"

    # Cunning enemies favor pressure against fatigued players.
    trick_weight = 40 if player.fatigue >= 60 else 20
    roll = random.randint(1, 100)
    if roll <= trick_weight:
        return "exploit"
    if roll <= trick_weight + 55:
        return "attack"
    return "guard"


def resolve_enemy_attack_damage(enemy: Dict[str, object], action: str, player: models.Player) -> int:
    base_attack = int(enemy["attack"])
    if action == "power_strike":
        # Heavy hit with slight randomness.
        return int(base_attack * 1.35) + random.randint(1, 3)
    if action == "exploit":
        # Cunning punishes fatigued players harder.
        fatigue_bonus = int(player.fatigue * 0.08)
        return base_attack + fatigue_bonus
    return base_attack


def roll_flee_penalty_proc() -> bool:
    # Fixed 15% chance to lose resources when fleeing.
    return random.randint(1, 100) <= 15


def apply_flee_penalty(db: Session, player: models.Player) -> Dict[str, object]:
    medkit = ensure_item_row(db, player.id, "medkit")
    food = ensure_item_row(db, player.id, "food")
    available_items = []
    if medkit.quantity > 0:
        available_items.append(medkit)
    if food.quantity > 0:
        available_items.append(food)

    if available_items and random.randint(1, 100) <= 60:
        item = random.choice(available_items)
        item.quantity -= 1
        return {"type": "item", "item_name": item.item_name, "amount": 1}

    lost_gold = max(1, int(player.gold * 0.1))
    player.gold = max(0, player.gold - lost_gold)
    return {"type": "gold", "amount": lost_gold}


def intelligence_reward_multiplier(player: models.Player) -> float:
    return 1 + (player.intelligence / 100)


def grant_victory_rewards(player: models.Player, enemy_level: int) -> Dict[str, int]:
    base_xp = enemy_level * 10 + random.randint(5, 15)
    base_gold = random.randint(12, 24) + (enemy_level * 2)
    bonus = intelligence_reward_multiplier(player)
    gained_xp = int(base_xp * bonus)
    gained_gold = int(base_gold * bonus)
    player.xp += gained_xp
    player.gold += gained_gold
    return {"xp": gained_xp, "gold": gained_gold}


def process_level_up(player: models.Player, stat_choice: Optional[str]) -> Dict[str, object]:
    leveled_up = False
    levels_gained = 0
    chosen_stats = []
    while player.xp >= player.level * 50:
        required_xp = player.level * 50
        player.xp -= required_xp
        player.level += 1
        player.max_hp += 10
        player.hp = min(player.max_hp, player.hp + 10)
        chosen_stat = stat_choice or "strength"
        if chosen_stat in {"strength", "dexterity", "intelligence", "willpower"}:
            setattr(player, chosen_stat, getattr(player, chosen_stat) + 1)
            chosen_stats.append(chosen_stat)
        leveled_up = True
        levels_gained += 1

    return {
        "leveled_up": leveled_up,
        "levels_gained": levels_gained,
        "stats_increased": chosen_stats,
    }


def apply_death_penalty(player: models.Player) -> Dict[str, int]:
    loss_percent = random.randint(20, 30)
    lost_gold = int(player.gold * (loss_percent / 100))
    player.gold -= lost_gold
    player.hp = max(1, int(player.max_hp * 0.5))
    player.fatigue = 50
    return {"lost_gold": lost_gold, "gold_loss_percent": loss_percent}


def ensure_item_row(db: Session, player_id: int, item_name: str) -> models.Inventory:
    item = (
        db.query(models.Inventory)
        .filter(models.Inventory.player_id == player_id, models.Inventory.item_name == item_name)
        .first()
    )
    if not item:
        item = models.Inventory(player_id=player_id, item_name=item_name, quantity=0)
        db.add(item)
        db.flush()
    return item
