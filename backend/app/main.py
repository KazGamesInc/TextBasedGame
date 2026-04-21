from typing import Dict

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from . import game_logic, models, schemas
from .database import Base, engine, get_db

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Text RPG API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:64001",
        "http://127.0.0.1:64001",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# MVP in-memory combat sessions keyed by player_id.
ACTIVE_COMBATS: Dict[int, Dict[str, object]] = {}


@app.post("/register", response_model=schemas.PlayerResponse)
def register_player(payload: schemas.RegisterRequest, db: Session = Depends(get_db)):
    existing = db.query(models.Player).filter(models.Player.username == payload.username).first()
    if existing:
        raise HTTPException(status_code=400, detail="Username already exists.")

    player = models.Player(username=payload.username)
    db.add(player)
    db.flush()
    db.add(models.Inventory(player_id=player.id, item_name="medkit", quantity=2))
    db.add(models.Inventory(player_id=player.id, item_name="food", quantity=3))
    db.commit()
    db.refresh(player)
    return player


@app.get("/player/{player_id}")
def get_player(player_id: int, db: Session = Depends(get_db)):
    player = db.query(models.Player).filter(models.Player.id == player_id).first()
    if not player:
        raise HTTPException(status_code=404, detail="Player not found.")

    items = db.query(models.Inventory).filter(models.Inventory.player_id == player.id).all()
    inventory = {item.item_name: item.quantity for item in items}
    return {"player": schemas.PlayerResponse.model_validate(player), "inventory": inventory}


@app.post("/contract/start")
def start_contract(payload: schemas.ContractStartRequest, db: Session = Depends(get_db)):
    player = db.query(models.Player).filter(models.Player.id == payload.player_id).first()
    if not player:
        raise HTTPException(status_code=404, detail="Player not found.")

    game_logic.apply_fatigue(player, 10)

    if payload.contract_type == "hunt":
        enemy = game_logic.enemy_from_player_level(player.level)
        enemy["max_hp"] = enemy["hp"]
        enemy["profile"] = game_logic.pick_enemy_profile()
        enemy["turn"] = 0
        ACTIVE_COMBATS[player.id] = enemy
        db.commit()
        return {"status": "combat_started", "contract_type": "hunt", "enemy": enemy}

    base_chance = 70 if payload.contract_type == "scavenge" else 60
    success_chance = int(game_logic.clamp(base_chance + player.willpower - (player.fatigue * 0.4), 10, 95))
    success = __import__("random").randint(1, 100) <= success_chance

    if success:
        bonus = game_logic.intelligence_reward_multiplier(player)
        xp_reward = int((player.level * 8 + __import__("random").randint(3, 10)) * bonus)
        gold_reward = int((player.level * 6 + __import__("random").randint(5, 14)) * bonus)
        player.xp += xp_reward
        player.gold += gold_reward
        level_info = game_logic.process_level_up(player, "willpower")
        db.commit()
        return {
            "status": "contract_success",
            "contract_type": payload.contract_type,
            "xp_reward": xp_reward,
            "gold_reward": gold_reward,
            "level_info": level_info,
        }

    chip_damage = __import__("random").randint(6, 12)
    player.hp = max(0, player.hp - chip_damage)
    death_penalty = None
    if player.hp <= 0:
        death_penalty = game_logic.apply_death_penalty(player)
    db.commit()
    return {
        "status": "contract_failed",
        "contract_type": payload.contract_type,
        "damage_taken": chip_damage,
        "death_penalty": death_penalty,
    }


@app.post("/combat/action")
def combat_action(payload: schemas.CombatActionRequest, db: Session = Depends(get_db)):
    player = db.query(models.Player).filter(models.Player.id == payload.player_id).first()
    if not player:
        raise HTTPException(status_code=404, detail="Player not found.")
    if player.id not in ACTIVE_COMBATS:
        raise HTTPException(status_code=400, detail="No active combat for player.")

    enemy = ACTIVE_COMBATS[player.id]
    events = []
    result = {"action": payload.action, "events": events}
    incoming_damage_multiplier = 1.0
    skip_enemy_turn = False
    block_reduction_multiplier = 1.0
    enemy["turn"] = int(enemy.get("turn", 0)) + 1
    events.append({"type": "turn_start", "turn": enemy["turn"]})

    if payload.action == "attack":
        attack_style = payload.attack_style or "weapon"
        fatigue_before = player.fatigue
        game_logic.apply_fatigue(player, 5)
        events.append(
            {
                "type": "fatigue",
                "source": "player",
                "amount": player.fatigue - fatigue_before,
                "fatigue_after": player.fatigue,
            }
        )
        dealt, crit = game_logic.roll_damage(player, attack_style=attack_style)
        enemy_hp_before = enemy["hp"]
        enemy["hp"] = max(0, enemy["hp"] - dealt)
        result["player_attack"] = {"damage": dealt, "critical": crit, "attack_style": attack_style}
        events.append(
            {
                "type": "player_attack",
                "damage": dealt,
                "critical": crit,
                "attack_style": attack_style,
                "enemy_hp_before": enemy_hp_before,
                "enemy_hp_after": enemy["hp"],
            }
        )
    elif payload.action == "dodge":
        counter_attack_proc_chance = 25
        fatigue_before = player.fatigue
        game_logic.apply_fatigue(player, 3)
        events.append(
            {
                "type": "fatigue",
                "source": "player",
                "amount": player.fatigue - fatigue_before,
                "fatigue_after": player.fatigue,
            }
        )
        dodge_success = game_logic.roll_dodge_success(player)
        result["dodge_success"] = dodge_success
        events.append(
            {
                "type": "dodge",
                "success": dodge_success,
                "counter_attack_proc_chance": counter_attack_proc_chance,
                "fatigue_after": player.fatigue,
            }
        )
        if dodge_success:
            skip_enemy_turn = True
            counter_attack_proc = __import__("random").randint(1, 100) <= counter_attack_proc_chance
            if counter_attack_proc:
                dealt, crit = game_logic.roll_damage(player, attack_style="weapon")
                dealt = max(1, int(dealt * 1.25))
                enemy_hp_before = enemy["hp"]
                enemy["hp"] = max(0, enemy["hp"] - dealt)
                events.append(
                    {
                        "type": "dodge_counter",
                        "damage": dealt,
                        "critical": crit,
                        "enemy_hp_before": enemy_hp_before,
                        "enemy_hp_after": enemy["hp"],
                    }
                )
            else:
                events.append({"type": "dodge_counter_miss"})
        else:
            incoming_damage_multiplier = 1.10
            events.append({"type": "dodge_fail_penalty", "incoming_damage_multiplier": incoming_damage_multiplier})
    elif payload.action == "flee":
        enemy_dex = int(enemy.get("dexterity", enemy.get("level", 1) * 5))
        flee_chance = 45 + (player.dexterity * 2) - enemy_dex - int(player.fatigue * 0.4)
        flee_chance = int(game_logic.clamp(flee_chance, 10, 90))
        flee_success = __import__("random").randint(1, 100) <= flee_chance
        result["flee_success"] = flee_success
        events.append({"type": "flee", "success": flee_success, "chance": flee_chance, "penalty_proc_chance": 15})
        if flee_success:
            flee_penalty = None
            if game_logic.roll_flee_penalty_proc():
                flee_penalty = game_logic.apply_flee_penalty(db, player)
                events.append({"type": "flee_penalty", "penalty": flee_penalty})
            ACTIVE_COMBATS.pop(player.id, None)
            db.commit()
            result["status"] = "fled"
            result["flee_penalty"] = flee_penalty
            result["player"] = schemas.PlayerResponse.model_validate(player)
            events.append({"type": "turn_end", "status": "fled"})
            return result
    elif payload.action == "heal":
        item_name = payload.item_name or "medkit"
        if player.hp >= player.max_hp:
            events.append({"type": "heal", "item_name": item_name, "amount": 0, "skipped": True})
        else:
            item = game_logic.ensure_item_row(db, player.id, item_name)
            if item.quantity <= 0:
                raise HTTPException(status_code=400, detail=f"No {item_name} left.")

            fatigue_before = player.fatigue
            game_logic.apply_fatigue(player, 4)
            heal_ratio = 0.3 if item_name == "medkit" else 0.15
            hp_before = player.hp
            healed = int(player.max_hp * heal_ratio)
            player.hp = min(player.max_hp, player.hp + healed)
            actual_heal = player.hp - hp_before
            item.quantity -= 1
            events.append(
                {
                    "type": "heal",
                    "item_name": item_name,
                    "amount": actual_heal,
                    "player_hp_before": hp_before,
                    "player_hp_after": player.hp,
                }
            )
            events.append(
                {
                    "type": "fatigue",
                    "source": "player",
                    "amount": player.fatigue - fatigue_before,
                    "fatigue_after": player.fatigue,
                }
            )
    elif payload.action == "block":
        fatigue_before = player.fatigue
        game_logic.apply_fatigue(player, 2)
        block_reduction_multiplier = 0.7
        events.append(
            {
                "type": "fatigue",
                "source": "player",
                "amount": player.fatigue - fatigue_before,
                "fatigue_after": player.fatigue,
            }
        )
        events.append(
            {
                "type": "block",
                "reduction_percent": 30,
                "message": "You brace your arms and reduce incoming damage this turn.",
            }
        )
    else:
        raise HTTPException(status_code=400, detail="Unknown action.")

    if enemy["hp"] <= 0:
        rewards = game_logic.grant_victory_rewards(player, enemy["level"])
        level_info = game_logic.process_level_up(player, payload.stat_choice)
        ACTIVE_COMBATS.pop(player.id, None)
        db.commit()
        result["status"] = "victory"
        events.append(
            {
                "type": "victory",
                "rewards": rewards,
                "leveled_up": level_info["leveled_up"],
                "levels_gained": level_info["levels_gained"],
            }
        )
        result["rewards"] = rewards
        result["level_info"] = level_info
        result["player"] = schemas.PlayerResponse.model_validate(player)
        events.append({"type": "turn_end", "status": "victory"})
        return result

    if skip_enemy_turn:
        result["status"] = "ongoing"
        db.commit()
        result["enemy"] = enemy
        result["player"] = schemas.PlayerResponse.model_validate(player)
        events.append({"type": "turn_end", "status": "ongoing"})
        return result

    enemy_action = game_logic.choose_enemy_action(enemy, player)
    enemy_name = str(enemy.get("name", "Enemy"))
    events.append(
        {
            "type": "enemy_action",
            "name": enemy_name,
            "action": enemy_action,
            "profile": enemy.get("profile", "unknown"),
        }
    )

    if enemy_action == "guard":
        result["enemy_attack"] = 0
        events.append({"type": "enemy_guard", "name": enemy_name, "message": "Enemy braces for the next exchange."})
    else:
        damage = game_logic.resolve_enemy_attack_damage(enemy, enemy_action, player)
        if incoming_damage_multiplier > 1.0:
            damage = max(damage + 1, int(round(damage * incoming_damage_multiplier)))
        if block_reduction_multiplier < 1.0:
            damage_before_block = damage
            damage = max(1, int(round(damage * block_reduction_multiplier)))
            events.append(
                {
                    "type": "block_mitigation",
                    "damage_before": damage_before_block,
                    "damage_after": damage,
                }
            )
        hp_before = player.hp
        player.hp = max(0, player.hp - damage)
        result["enemy_attack"] = damage
        events.append(
            {
                "type": "enemy_attack",
                "name": enemy_name,
                "damage": damage,
                "action": enemy_action,
                "player_hp_before": hp_before,
                "player_hp_after": player.hp,
            }
        )
    death_penalty = None
    if player.hp <= 0:
        death_penalty = game_logic.apply_death_penalty(player)
        ACTIVE_COMBATS.pop(player.id, None)
        result["status"] = "defeat"
        events.append({"type": "defeat", "death_penalty": death_penalty})
    else:
        result["status"] = "ongoing"

    db.commit()
    result["death_penalty"] = death_penalty
    result["enemy"] = enemy
    result["player"] = schemas.PlayerResponse.model_validate(player)
    events.append({"type": "turn_end", "status": result["status"]})
    return result


@app.post("/use-item")
def use_item(payload: schemas.UseItemRequest, db: Session = Depends(get_db)):
    player = db.query(models.Player).filter(models.Player.id == payload.player_id).first()
    if not player:
        raise HTTPException(status_code=404, detail="Player not found.")
    if payload.item_name not in {"medkit", "food"}:
        raise HTTPException(status_code=400, detail="Only medkit and food are supported in MVP.")

    item = game_logic.ensure_item_row(db, player.id, payload.item_name)
    if item.quantity <= 0:
        raise HTTPException(status_code=400, detail=f"No {payload.item_name} left.")

    item.quantity -= 1
    heal_amount = int(player.max_hp * (0.3 if payload.item_name == "medkit" else 0.15))
    player.hp = min(player.max_hp, player.hp + heal_amount)
    db.commit()
    return {"status": "used", "item": payload.item_name, "healed": heal_amount}


@app.post("/rest")
def rest(payload: schemas.RestRequest, db: Session = Depends(get_db)):
    player = db.query(models.Player).filter(models.Player.id == payload.player_id).first()
    if not player:
        raise HTTPException(status_code=404, detail="Player not found.")

    fatigue_before = player.fatigue
    player.fatigue = max(0, player.fatigue - 25)
    player.hp = min(player.max_hp, player.hp + 8)
    db.commit()
    return {
        "status": "rested",
        "fatigue_before": fatigue_before,
        "fatigue_after": player.fatigue,
        "hp": player.hp,
    }
