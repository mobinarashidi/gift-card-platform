import sqlite3
from contextlib import closing, contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Iterator, Optional

from adapters.persistence.sqlite_loyalty_store import read_account, save_account
from adapters.persistence.sqlite_wallet import save_wallet
from application.order_details import OrderSummary, PurchasedCard
from application.ports.shopping_store import ShoppingStoreUnavailable
from domain.catalog import GiftCardProduct
from domain.fulfillment import IssuedGiftCard
from domain.loyalty import LoyaltyAccount
from domain.ordering import Cart, CartItem, Order, OrderLine, OrderStatus
from domain.payments.payment_attempt import PaymentAttempt
from domain.payments.payment_status import PaymentStatus
from domain.wallet import WalletAccount


_SCHEMA = """
CREATE TABLE IF NOT EXISTS gift_card_products (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    price INTEGER NOT NULL CHECK (price > 0),
    active INTEGER NOT NULL CHECK (active IN (0, 1)),
    sale_ends_at TEXT NOT NULL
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
    points_to_redeem INTEGER NOT NULL DEFAULT 0 CHECK (points_to_redeem >= 0),
    gift_note TEXT,
    gift_recipient TEXT,
    gift_note_fee INTEGER NOT NULL DEFAULT 0 CHECK (gift_note_fee >= 0)
);
CREATE TABLE IF NOT EXISTS order_lines (
    order_id TEXT NOT NULL REFERENCES orders(id),
    product_id TEXT NOT NULL,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_price INTEGER NOT NULL CHECK (unit_price > 0),
    design_id TEXT NOT NULL DEFAULT 'standard',
    design_fee INTEGER NOT NULL DEFAULT 0 CHECK (design_fee >= 0),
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

CREATE TABLE IF NOT EXISTS wallet_accounts (
    user_id TEXT PRIMARY KEY REFERENCES user_accounts(id),
    balance INTEGER NOT NULL CHECK (balance >= 0)
);
CREATE TABLE IF NOT EXISTS wallet_demo_top_ups (
    user_id TEXT NOT NULL REFERENCES user_accounts(id),
    request_id TEXT NOT NULL,
    PRIMARY KEY (user_id, request_id)
);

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
            order_columns = {
                column[1] for column in connection.execute("PRAGMA table_info(orders)")
            }
            if "points_to_redeem" not in order_columns:
                connection.execute(
                    "ALTER TABLE orders ADD COLUMN points_to_redeem "
                    "INTEGER NOT NULL DEFAULT 0 CHECK (points_to_redeem >= 0)"
                )
            if "gift_note" not in order_columns:
                connection.execute("ALTER TABLE orders ADD COLUMN gift_note TEXT")
            if "gift_recipient" not in order_columns:
                connection.execute("ALTER TABLE orders ADD COLUMN gift_recipient TEXT")
            if "gift_note_fee" not in order_columns:
                connection.execute(
                    "ALTER TABLE orders ADD COLUMN gift_note_fee "
                    "INTEGER NOT NULL DEFAULT 0 CHECK (gift_note_fee >= 0)"
                )
            order_line_columns = {
                column[1] for column in connection.execute("PRAGMA table_info(order_lines)")
            }
            if "design_id" not in order_line_columns:
                connection.execute(
                    "ALTER TABLE order_lines ADD COLUMN design_id TEXT NOT NULL DEFAULT 'standard'"
                )
            if "design_fee" not in order_line_columns:
                connection.execute(
                    "ALTER TABLE order_lines ADD COLUMN design_fee "
                    "INTEGER NOT NULL DEFAULT 0 CHECK (design_fee >= 0)"
                )
            now = datetime.now(timezone.utc)
            future = (now + timedelta(days=365)).isoformat()
            past = (now - timedelta(days=1)).isoformat()
            product_columns = connection.execute("PRAGMA table_info(gift_card_products)")
            if not any(column[1] == "sale_ends_at" for column in product_columns):
                connection.execute(
                    "ALTER TABLE gift_card_products ADD COLUMN sale_ends_at TEXT"
                )
                connection.execute(
                    "UPDATE gift_card_products SET sale_ends_at = ?", (future,)
                )
            connection.executemany(
                """INSERT INTO gift_card_products (id, title, price, active, sale_ends_at)
                   VALUES (?, ?, ?, 1, ?) ON CONFLICT (id) DO NOTHING""",
                [
                    ("bookshop-card", "Bookshop Gift Card", 100_000, future),
                    ("coffee-card", "Coffee Gift Card", 50_000, future),
                    ("demo-expired-card", "Cinema Gift Card", 75_000, past),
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
            """SELECT id, title, price, active, sale_ends_at FROM gift_card_products
               ORDER BY id"""
        )
        return [self._product(row) for row in rows]

    def get_product(self, product_id: str) -> Optional[GiftCardProduct]:
        row = self._connection.execute(
            """SELECT id, title, price, active, sale_ends_at
               FROM gift_card_products WHERE id = ?""",
            (product_id,),
        ).fetchone()
        return self._product(row) if row is not None else None

    @staticmethod
    def _product(row: sqlite3.Row) -> GiftCardProduct:
        return GiftCardProduct(
            row["id"], row["title"], row["price"], bool(row["active"]),
            datetime.fromisoformat(row["sale_ends_at"]),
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
        return Cart(cart_id, user_id, tuple(
            CartItem(row["product_id"], row["quantity"])
            for row in items
        ))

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

    def list_orders(self, user_id: str) -> list[OrderSummary]:
        rows = self._connection.execute(
            """SELECT orders.id, orders.status, orders.total_amount,
                      SUM(order_lines.quantity) AS card_count
               FROM carts
               JOIN orders ON orders.cart_id = carts.id
               JOIN order_lines ON order_lines.order_id = orders.id
               WHERE carts.owner_id = ?
               GROUP BY orders.rowid
               ORDER BY orders.rowid DESC""",
            (user_id,),
        )
        return [
            OrderSummary(row["id"], OrderStatus(row["status"]), row["total_amount"], row["card_count"])
            for row in rows
        ]

    def get_order(self, order_id: str, *, user_id: str) -> Optional[Order]:
        row = self._connection.execute(
            """SELECT orders.id, orders.cart_id, orders.total_amount,
                      orders.status, orders.points_to_redeem,
                      orders.gift_note, orders.gift_note_fee, orders.gift_recipient
               FROM orders JOIN carts ON carts.id = orders.cart_id
               WHERE orders.id = ? AND carts.owner_id = ?""",
            (order_id, user_id),
        ).fetchone()
        if row is None:
            return None
        items = self._connection.execute(
            """SELECT product_id, quantity, unit_price, design_id, design_fee FROM order_lines
               WHERE order_id = ? ORDER BY rowid""",
            (order_id,),
        )
        return Order(
            id=row["id"],
            cart_id=row["cart_id"],
            items=tuple(
                OrderLine(
                    line["product_id"], line["quantity"], line["unit_price"],
                    line["design_id"], line["design_fee"],
                )
                for line in items
            ),
            total_amount=row["total_amount"],
            status=OrderStatus(row["status"]),
            points_to_redeem=row["points_to_redeem"],
            gift_note=row["gift_note"], gift_note_fee=row["gift_note_fee"],
            gift_recipient=row["gift_recipient"],
        )

    def add_order(self, order: Order) -> None:
        self._connection.execute(
            """INSERT INTO orders
                   (id, cart_id, total_amount, status, points_to_redeem, gift_note, gift_note_fee, gift_recipient)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                order.id, order.cart_id, order.total_amount, order.status.value,
                order.points_to_redeem, order.gift_note, order.gift_note_fee, order.gift_recipient,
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
        return tuple(self._issued_card(row) for row in rows)

    @staticmethod
    def _issued_card(row: sqlite3.Row) -> IssuedGiftCard:
        return IssuedGiftCard(
            code=row["code"], order_id=row["order_id"], product_id=row["product_id"],
            unit_number=row["unit_number"], expires_at=datetime.fromisoformat(row["expires_at"]),
        )

    def list_purchased_cards(self, user_id: str) -> list[PurchasedCard]:
        rows = self._connection.execute(
            """SELECT cards.*, lines.unit_price, lines.design_id, orders.gift_note, orders.gift_recipient,
                      COALESCE(products.title, 'Gift card') AS title
               FROM issued_gift_cards AS cards
               JOIN orders ON orders.id = cards.order_id
               JOIN carts ON carts.id = orders.cart_id
               JOIN order_lines AS lines
                 ON lines.order_id = cards.order_id AND lines.product_id = cards.product_id
               LEFT JOIN gift_card_products AS products ON products.id = cards.product_id
               WHERE carts.owner_id = ? AND orders.status = 'paid'
               ORDER BY cards.expires_at DESC, cards.product_id, cards.unit_number""",
            (user_id,),
        )
        return [
            PurchasedCard(
                self._issued_card(row), row["title"], row["unit_price"], row["gift_note"],
                row["design_id"], row["gift_recipient"],
            )
            for row in rows
        ]

    def get_loyalty_account(self, user_id: str) -> LoyaltyAccount:
        return read_account(self._connection, user_id)

    def save_loyalty_account(self, account: LoyaltyAccount) -> None:
        save_account(self._connection, account)

    def get_wallet(self, user_id: str) -> WalletAccount:
        row = self._connection.execute(
            "SELECT balance FROM wallet_accounts WHERE user_id = ?", (user_id,)
        ).fetchone()
        return WalletAccount(user_id, row["balance"] if row is not None else 0)

    def save_wallet(self, account: WalletAccount) -> None:
        save_wallet(self._connection, account)

    def record_wallet_top_up(self, user_id: str, request_id: str) -> bool:
        result = self._connection.execute(
            """INSERT INTO wallet_demo_top_ups (user_id, request_id) VALUES (?, ?)
               ON CONFLICT (user_id, request_id) DO NOTHING""",
            (user_id, request_id),
        )
        return result.rowcount == 1
