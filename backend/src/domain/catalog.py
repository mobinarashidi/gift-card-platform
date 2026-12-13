from dataclasses import dataclass


@dataclass(frozen=True)
class GiftCardProduct:
    id: str
    title: str
    price: int
    active: bool

    @property
    def can_be_purchased(self) -> bool:
        return self.active and self.price > 0
