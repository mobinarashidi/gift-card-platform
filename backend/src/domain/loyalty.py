from dataclasses import dataclass, replace


TOMANS_PER_EARNED_POINT = 10_000
TOMANS_PER_REDEEMED_POINT = 1_000


class InvalidPoints(ValueError):
    pass


class InsufficientPoints(ValueError):
    pass


@dataclass(frozen=True)
class LoyaltyAccount:
    user_id: str
    available_points: int = 0

    def discount_for(self, points: int) -> int:
        self._ensure_available(points)
        return points * TOMANS_PER_REDEEMED_POINT

    def reserve(self, points: int) -> "LoyaltyAccount":
        self._ensure_available(points)
        return replace(self, available_points=self.available_points - points)

    def release(self, points: int) -> "LoyaltyAccount":
        return replace(self, available_points=self.available_points + points)

    def earn_for(self, paid_amount: int) -> "LoyaltyAccount":
        earned = paid_amount // TOMANS_PER_EARNED_POINT
        return replace(self, available_points=self.available_points + earned)

    def _ensure_available(self, points: int) -> None:
        if type(points) is not int or points < 0:
            raise InvalidPoints("Points must be a non-negative integer.")
        if points > self.available_points:
            raise InsufficientPoints("Not enough available loyalty points.")
