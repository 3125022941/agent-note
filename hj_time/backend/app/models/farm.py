"""FarmState ORM model (singleton, id=1). Aligned with Flutter domain/farm.dart."""
from __future__ import annotations

from sqlmodel import Field, SQLModel


class FarmState(SQLModel, table=True):
    __tablename__ = "farm_state"

    id: int = Field(primary_key=True, default=1)
    nutrients: int = Field(default=0)
    growth_stage: int = Field(default=0)
    is_visible: bool = Field(default=True)

    def reward_for_completion(self) -> "FarmState":
        """Mirror Dart FarmState.rewardForCompletion: +1 nutrient, every 3 → stage up."""
        next_nutrients = self.nutrients + 1
        if next_nutrients >= 3:
            self.nutrients = 0
            self.growth_stage += 1
        else:
            self.nutrients = next_nutrients
        return self
