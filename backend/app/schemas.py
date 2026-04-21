from typing import Dict, Literal, Optional

from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=32)


class PlayerResponse(BaseModel):
    id: int
    username: str
    hp: int
    max_hp: int
    strength: int
    dexterity: int
    intelligence: int
    willpower: int
    level: int
    xp: int
    gold: int
    fatigue: int

    class Config:
        from_attributes = True


class ContractStartRequest(BaseModel):
    player_id: int
    contract_type: Literal["hunt", "scavenge", "escort"]


class CombatActionRequest(BaseModel):
    player_id: int
    action: Literal["attack", "dodge", "flee", "heal", "block"]
    stat_choice: Optional[Literal["strength", "dexterity", "intelligence", "willpower"]] = None
    item_name: Optional[Literal["medkit", "food"]] = None
    attack_style: Optional[Literal["weapon", "punch"]] = None


class UseItemRequest(BaseModel):
    player_id: int
    item_name: str


class RestRequest(BaseModel):
    player_id: int


class InventoryResponse(BaseModel):
    player_id: int
    items: Dict[str, int]
