from sqlalchemy import Column, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from .database import Base


class Player(Base):
    __tablename__ = "players"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    hp = Column(Integer, nullable=False, default=100)
    max_hp = Column(Integer, nullable=False, default=100)
    strength = Column(Integer, nullable=False, default=5)
    dexterity = Column(Integer, nullable=False, default=5)
    intelligence = Column(Integer, nullable=False, default=5)
    willpower = Column(Integer, nullable=False, default=5)
    level = Column(Integer, nullable=False, default=1)
    xp = Column(Integer, nullable=False, default=0)
    gold = Column(Integer, nullable=False, default=100)
    fatigue = Column(Integer, nullable=False, default=0)

    inventory_items = relationship("Inventory", back_populates="player")


class Inventory(Base):
    __tablename__ = "inventory"

    id = Column(Integer, primary_key=True, index=True)
    player_id = Column(Integer, ForeignKey("players.id"), nullable=False, index=True)
    item_name = Column(String, nullable=False)
    quantity = Column(Integer, nullable=False, default=0)

    player = relationship("Player", back_populates="inventory_items")
