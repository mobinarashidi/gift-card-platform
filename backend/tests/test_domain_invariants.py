import unittest

from domain.loyalty import InvalidPoints, LoyaltyAccount
from domain.ordering import InvalidQuantity, OrderLine
from domain.wallet import WalletAccount


class DomainInvariantTests(unittest.TestCase):
    def test_wallet_rejects_non_positive_movements(self) -> None:
        wallet = WalletAccount("user", 100_000)
        for amount in (0, -1):
            with self.subTest(amount=amount):
                with self.assertRaises(ValueError):
                    wallet.debit(amount)
                with self.assertRaises(ValueError):
                    wallet.credit(amount)

    def test_loyalty_rejects_negative_release_and_earnings(self) -> None:
        account = LoyaltyAccount("user", 10)
        with self.assertRaises(InvalidPoints):
            account.release(-1)
        with self.assertRaises(ValueError):
            account.earn_for(-10_000)

    def test_order_line_rejects_non_positive_quantity(self) -> None:
        for quantity in (0, -1):
            with self.subTest(quantity=quantity):
                with self.assertRaises(InvalidQuantity):
                    OrderLine("product", quantity, 10_000)
