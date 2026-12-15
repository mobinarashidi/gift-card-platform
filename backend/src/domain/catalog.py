from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class GiftCardProduct:
    id: str
    title: str
    price: int
    active: bool
    sale_ends_at: datetime

    def sale_has_ended(self, now: datetime) -> bool:
        return now >= self.sale_ends_at

    def can_be_purchased(self, now: datetime) -> bool:
        return self.active and self.price > 0 and not self.sale_has_ended(now)
