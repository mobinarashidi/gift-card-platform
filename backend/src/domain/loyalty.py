from dataclasses import dataclass, replace


TOMANS_PER_EARNED_POINT = 10_000
TOMANS_PER_REDEEMED_POINT = 1_000
MAX_LOYALTY_DISCOUNT_PERCENT = 50
MIN_PAYMENT_AFTER_DISCOUNT = 10_000


class InvalidPoints(ValueError):
    pass


class InsufficientPoints(ValueError):
    pass


@dataclass(frozen=True)
class LoyaltyAccount:
    user_id: str
    available_points: int = 0

    def max_redemption(self, subtotal: int) -> tuple[int, int]:
        discount_limit = max(0, min(
            subtotal * MAX_LOYALTY_DISCOUNT_PERCENT // 100,
            subtotal - MIN_PAYMENT_AFTER_DISCOUNT,
        ))
        points = min(self.available_points, discount_limit // TOMANS_PER_REDEEMED_POINT)
        return points, points * TOMANS_PER_REDEEMED_POINT

    def reserve(self, points: int) -> "LoyaltyAccount":
        self._ensure_available(points)
        return replace(self, available_points=self.available_points - points)

    def release(self, points: int) -> "LoyaltyAccount":
        self._ensure_valid_points(points)
        return replace(self, available_points=self.available_points + points)

    def earn_for(self, paid_amount: int) -> "LoyaltyAccount":
        if type(paid_amount) is not int or paid_amount < 0:
            raise ValueError("The amount eligible for points must be a non-negative integer.")
        earned = paid_amount // TOMANS_PER_EARNED_POINT
        return replace(self, available_points=self.available_points + earned)

    def _ensure_available(self, points: int) -> None:
        self._ensure_valid_points(points)
        if points > self.available_points:
            raise InsufficientPoints("Not enough available loyalty points for this order discount.")

    @staticmethod
    def _ensure_valid_points(points: int) -> None:
        if type(points) is not int or points < 0:
            raise InvalidPoints("Points must be a non-negative integer.")
