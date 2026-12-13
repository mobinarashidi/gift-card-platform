import sqlite3
from contextlib import closing, contextmanager
from datetime import datetime
from pathlib import Path
from typing import Iterator, Optional

from adapters.persistence.sqlite_loyalty_store import read_account, save_account
from application.ports.shopping_store import ShoppingStoreUnavailable
from domain.catalog import GiftCardProduct
from domain.fulfillment import IssuedGiftCard
from domain.loyalty import LoyaltyAccount
from domain.ordering import Cart, CartItem, Order, OrderLine, OrderStatus
from domain.payments.payment_attempt import PaymentAttempt
from domain.payments.payment_status import PaymentStatus


_SCHEMA = """
CREATE TABLE IF NOT EXISTS gift_card_products (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    price INTEGER NOT NULL CHECK (price > 0),
    active INTEGER NOT NULL CHECK (active IN (0, 1))
);
CREATE TABLE IF NOT EXISTS carts (
    id TEXT PRIMARY KEY,
    owner_id TEXT NOT NULL REFERENCES user_accounts(id)
);
CREATE TABLE IF NOT EXISTS cart_items (
    cart_id TEXT NOT NULL REFERENCES carts(id),
    product_id TEXT NOT NULL REFERENCES gift_card_products(id),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    PRIMARY KEY (cart_id, product_id)
);
CREATE TABLE IF NOT EXISTS orders (
    id TEXT PRIMARY KEY,
    cart_id TEXT NOT NULL REFERENCES carts(id),
    total_amount INTEGER NOT NULL CHECK (total_amount > 0),
    status TEXT NOT NULL,
    points_to_redeem INTEGER NOT NULL DEFAULT 0 CHECK (points_to_redeem >= 0)
);
CREATE TABLE IF NOT EXISTS order_lines (
    order_id TEXT NOT NULL REFERENCES orders(id),
    product_id TEXT NOT NULL,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_price INTEGER NOT NULL CHECK (unit_price > 0),
    PRIMARY KEY (order_id, product_id)
);
CREATE TABLE IF NOT EXISTS payment_attempts (
    id TEXT PRIMARY KEY,
    order_id TEXT NOT NULL REFERENCES orders(id),
    amount INTEGER NOT NULL CHECK (amount > 0),
    status TEXT NOT NULL CHECK (status IN ('pending', 'succeeded', 'failed')),
    gateway_reference TEXT UNIQUE
);
CREATE UNIQUE INDEX IF NOT EXISTS one_pending_attempt_per_order
ON payment_attempts (order_id) WHERE status = 'pending';

CREATE TABLE IF NOT EXISTS issued_gift_cards (
    code TEXT PRIMARY KEY,
    order_id TEXT NOT NULL,
    product_id TEXT NOT NULL,
    unit_number INTEGER NOT NULL CHECK (unit_number > 0),
    expires_at TEXT NOT NULL,
    UNIQUE (order_id, product_id, unit_number),
    FOREIGN KEY (order_id, product_id)
        REFERENCES order_lines (order_id, product_id)
);
"""


class SQLiteShoppingStore:
    def __init__(self, path: Path) -> None:
        self._path = path

    def initialize(self) -> None:
        with closing(sqlite3.connect(self._path)) as connection, connection:
            connection.execute("PRAGMA foreign_keys = ON")
            connection.executescript(_SCHEMA)
            connection.execute("BEGIN IMMEDIATE")
            columns = connection.execute("PRAGMA table_info(carts)").fetchall()
            if not any(column[1] == "owner_id" for column in columns):
                connection.execute(
                    "ALTER TABLE carts ADD COLUMN owner_id TEXT "
                    "REFERENCES user_accounts(id)"
                )
            order_columns = connection.execute("PRAGMA table_info(orders)")
            if not any(column[1] == "points_to_redeem" for column in order_columns):
                connection.execute(
                    "ALTER TABLE orders ADD COLUMN points_to_redeem "
                    "INTEGER NOT NULL DEFAULT 0 CHECK (points_to_redeem >= 0)"
                )
            connection.executemany(
                """INSERT INTO gift_card_products (id, title, price, active)
                   VALUES (?, ?, ?, 1) ON CONFLICT (id) DO NOTHING""",
                [
                    ("bookshop-card", "Bookshop Gift Card", 100_000),
                    ("coffee-card", "Coffee Gift Card", 50_000),
                ],
            )

    @contextmanager
    def transaction(
        self, *, write: bool = False
    ) -> Iterator["SQLiteShoppingSession"]:
        try:
            with closing(sqlite3.connect(self._path)) as connection, connection:
                connection.row_factory = sqlite3.Row
                connection.execute("PRAGMA foreign_keys = ON")
                connection.execute("BEGIN IMMEDIATE" if write else "BEGIN")
                yield SQLiteShoppingSession(connection)
        except sqlite3.Error as error:
            raise ShoppingStoreUnavailable("Storage is unavailable.") from error


class SQLiteShoppingSession:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection

    def list_products(self) -> list[GiftCardProduct]:
        rows = self._connection.execute(
            """SELECT id, title, price, active FROM gift_card_products
               ORDER BY id"""
        )
        return [
            GiftCardProduct(
                row["id"], row["title"], row["price"], bool(row["active"])
            )
            for row in rows
        ]

    def get_product(self, product_id: str) -> Optional[GiftCardProduct]:
        row = self._connection.execute(
            """SELECT id, title, price, active FROM gift_card_products
               WHERE id = ?""",
            (product_id,),
        ).fetchone()
        if row is None:
            return None
        return GiftCardProduct(
            row["id"], row["title"], row["price"], bool(row["active"])
        )

    def get_cart(self, cart_id: str, *, user_id: str) -> Optional[Cart]:
        row = self._connection.execute(
            "SELECT id FROM carts WHERE id = ? AND owner_id = ?",
            (cart_id, user_id),
        ).fetchone()
        if row is None:
            return None
        items = self._connection.execute(
            """SELECT product_id, quantity FROM cart_items WHERE cart_id = ?
               ORDER BY rowid""",
            (cart_id,),
        )
        return Cart(cart_id, user_id, tuple(CartItem(**item) for item in items))

    def add_cart(self, cart: Cart) -> None:
        self._connection.execute(
            "INSERT INTO carts (id, owner_id) VALUES (?, ?)",
            (cart.id, cart.owner_id),
        )

    def save_cart(self, cart: Cart) -> None:
        self._connection.execute(
            "DELETE FROM cart_items WHERE cart_id = ?", (cart.id,)
        )
        self._connection.executemany(
            """INSERT INTO cart_items (cart_id, product_id, quantity)
               VALUES (?, ?, ?)""",
            [(cart.id, item.product_id, item.quantity) for item in cart.items],
        )

    def get_order(self, order_id: str, *, user_id: str) -> Optional[Order]:
        row = self._connection.execute(
            """SELECT orders.id, orders.cart_id, orders.total_amount,
                      orders.status, orders.points_to_redeem
               FROM orders JOIN carts ON carts.id = orders.cart_id
               WHERE orders.id = ? AND carts.owner_id = ?""",
            (order_id, user_id),
        ).fetchone()
        if row is None:
            return None
        items = self._connection.execute(
            """SELECT product_id, quantity, unit_price FROM order_lines
               WHERE order_id = ? ORDER BY rowid""",
            (order_id,),
        )
        return Order(
            id=row["id"],
            cart_id=row["cart_id"],
            items=tuple(OrderLine(**item) for item in items),
            total_amount=row["total_amount"],
            status=OrderStatus(row["status"]),
            points_to_redeem=row["points_to_redeem"],
        )

    def add_order(self, order: Order) -> None:
        self._connection.execute(
            """INSERT INTO orders
                   (id, cart_id, total_amount, status, points_to_redeem)
               VALUES (?, ?, ?, ?, ?)""",
            (
                order.id, order.cart_id, order.total_amount, order.status.value,
                order.points_to_redeem,
            ),
        )
        self._connection.executemany(
            """INSERT INTO order_lines (
                   order_id, product_id, quantity, unit_price
               )
               VALUES (?, ?, ?, ?)""",
            [
                (order.id, item.product_id, item.quantity, item.unit_price)
                for item in order.items
            ],
        )

    def save_order_status(self, order: Order) -> None:
        self._connection.execute(
            "UPDATE orders SET status = ? WHERE id = ?",
            (order.status.value, order.id),
        )

    def list_attempts(self, order_id: str) -> list[PaymentAttempt]:
        rows = self._connection.execute(
            """SELECT id, order_id, amount, status, gateway_reference
               FROM payment_attempts WHERE order_id = ? ORDER BY rowid""",
            (order_id,),
        )
        return [self._payment_attempt(row) for row in rows]

    def has_pending_attempt(self, order_id: str) -> bool:
        row = self._connection.execute(
            """SELECT 1 FROM payment_attempts
               WHERE order_id = ? AND status = 'pending'""",
            (order_id,),
        ).fetchone()
        return row is not None

    def get_attempt(
        self, order_id: str, attempt_id: str
    ) -> Optional[PaymentAttempt]:
        row = self._connection.execute(
            """SELECT id, order_id, amount, status, gateway_reference
               FROM payment_attempts WHERE id = ? AND order_id = ?""",
            (attempt_id, order_id),
        ).fetchone()
        return self._payment_attempt(row) if row is not None else None

    @staticmethod
    def _payment_attempt(row: sqlite3.Row) -> PaymentAttempt:
        return PaymentAttempt(
            id=row["id"], order_id=row["order_id"], amount=row["amount"],
            status=PaymentStatus(row["status"]),
            gateway_reference=row["gateway_reference"],
        )

    def add_attempt(self, attempt: PaymentAttempt) -> None:
        self._connection.execute(
            """INSERT INTO payment_attempts (id, order_id, amount, status)
               VALUES (?, ?, ?, ?)""",
            (attempt.id, attempt.order_id, attempt.amount, attempt.status.value),
        )

    def save_attempt(self, attempt: PaymentAttempt) -> None:
        self._connection.execute(
            """UPDATE payment_attempts SET status = ?, gateway_reference = ?
               WHERE id = ?""",
            (attempt.status.value, attempt.gateway_reference, attempt.id),
        )

    def add_cards(self, cards: tuple[IssuedGiftCard, ...]) -> None:
        self._connection.executemany(
            """INSERT INTO issued_gift_cards
                   (code, order_id, product_id, unit_number, expires_at)
               VALUES (?, ?, ?, ?, ?)""",
            [
                (card.code, card.order_id, card.product_id, card.unit_number,
                 card.expires_at.isoformat())
                for card in cards
            ],
        )

    def list_cards(self, order_id: str) -> tuple[IssuedGiftCard, ...]:
        rows = self._connection.execute(
            """SELECT code, order_id, product_id, unit_number, expires_at
               FROM issued_gift_cards WHERE order_id = ?
               ORDER BY product_id, unit_number""",
            (order_id,),
        )
        return tuple(
            IssuedGiftCard(
                code=row["code"], order_id=row["order_id"],
                product_id=row["product_id"], unit_number=row["unit_number"],
                expires_at=datetime.fromisoformat(row["expires_at"]),
            )
            for row in rows
        )

    def get_loyalty_account(self, user_id: str) -> LoyaltyAccount:
        return read_account(self._connection, user_id)

    def save_loyalty_account(self, account: LoyaltyAccount) -> None:
        save_account(self._connection, account)
