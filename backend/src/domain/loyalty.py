from dataclasses import dataclass


@dataclass(frozen=True)
class LoyaltyAccount:
    user_id: str
    available_points: int = 0
