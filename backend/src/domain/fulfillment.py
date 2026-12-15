from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Callable, Iterable



CARD_VALIDITY = timedelta(days=365)


@dataclass(frozen=True)
class IssuedGiftCard:
    code: str
    order_id: str
    product_id: str
    unit_number: int
    expires_at: datetime

    def status_at(self, now: datetime) -> str:
        return "expired" if now >= self.expires_at else "active"


def issue_cards(
    order_id: str,
    items: Iterable[tuple[str, int]],
    issued_at: datetime,
    generate_code: Callable[[], str],
) -> tuple[IssuedGiftCard, ...]:
    expires_at = issued_at + CARD_VALIDITY
    return tuple(
        IssuedGiftCard(
            code=generate_code(),
            order_id=order_id,
            product_id=product_id,
            unit_number=number,
            expires_at=expires_at,
        )
        for product_id, quantity in items
        for number in range(1, quantity + 1)
    )
