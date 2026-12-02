"""Gift columns are added without changing historical orders."""

import sqlite3

from store import create_app
from store.db import get_session
from store.models import Order


def test_historical_order_remains_regular_after_repeatable_migration(tmp_path):
    path = tmp_path / "old.sqlite"
    with sqlite3.connect(path) as conn:
        conn.execute("""CREATE TABLE orders (
            id INTEGER PRIMARY KEY, source VARCHAR(20) NOT NULL DEFAULT 'storefront',
            external_order_id VARCHAR(120), external_payload_hash VARCHAR(64),
            customer_name VARCHAR(120) NOT NULL, customer_email VARCHAR(160) NOT NULL,
            shipping_address TEXT NOT NULL,
            fulfillment_method VARCHAR(40) NOT NULL DEFAULT 'standard_shipping',
            subtotal_cents INTEGER NOT NULL, shipping_cents INTEGER NOT NULL,
            total_cents INTEGER NOT NULL, payment_reference VARCHAR(80) NOT NULL,
            status VARCHAR(30) NOT NULL, created_at DATETIME NOT NULL
        )""")
        conn.execute("""INSERT INTO orders
            (id, customer_name, customer_email, shipping_address, fulfillment_method,
             subtotal_cents, shipping_cents, total_cents, payment_reference, status, created_at)
            VALUES (77,'Old Customer','old@example.com','Address','standard_shipping',
                    10000,9900,19900,'pay_old','confirmed','2026-11-01 10:00:00')""")
    for _ in range(2):
        app = create_app({"DATABASE": str(path), "TESTING": True})
        with app.app_context():
            order = get_session().get(Order, 77)
            assert order is not None
            assert order.is_gift is False
            assert order.gift_message == ""
            assert order.payment_reference == "pay_old"
            assert order.total_cents == 19900
        app.extensions["store_engine"].dispose()
    with sqlite3.connect(path) as conn:
        rows = conn.execute("SELECT is_gift, gift_message FROM orders WHERE id=77").fetchall()
        assert rows == [(0, "")]
