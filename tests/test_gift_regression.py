"""The marketplace remains a paid-external, regular-order entry point."""

from sqlalchemy import func, select
from store.db import get_session
from store.models import Order, Product
from store.payments import FakePaymentProcessor


def _marketplace_request(client, external_id="GIFT-REG-MP-1"):
    return client.post(
        "/api/marketplace/orders",
        headers={"X-Marketplace-Key": "same-day-test-key"},
        json={
            "external_order_id": external_id,
            "buyer": {"name": "Marketplace buyer", "email": "buyer@example.com"},
            "shipping": {"method": "store_pickup", "address": ""},
            "items": [{"sku": "TEST-1", "quantity": 1}],
        },
    )


def test_marketplace_remains_regular_with_idempotency_and_no_local_charge(app, monkeypatch):
    app.config["MARKETPLACE_API_KEY"] = "same-day-test-key"
    client = app.test_client()

    def no_web_charge(*args, **kwargs):
        raise AssertionError("Marketplace must not run FakePaymentProcessor")

    monkeypatch.setattr(FakePaymentProcessor, "charge", no_web_charge)
    first = _marketplace_request(client)
    second = _marketplace_request(client)
    assert first.status_code == 201
    assert second.status_code == 200
    assert first.json["order_id"] == second.json["order_id"]
    with app.app_context():
        db = get_session()
        order = db.scalar(select(Order))
        assert order.source == "marketplace"
        assert order.is_gift is False
        assert order.gift_message == ""
        assert db.scalar(select(func.count()).select_from(Order)) == 1
        assert db.scalar(select(Product.stock_quantity).where(Product.sku == "TEST-1")) == 4


def test_web_regular_and_gift_orders_coexist(client, app, first_product_id):
    def buy(gift=False):
        client.post(f"/cart/add/{first_product_id}")
        data = {
            "customer_name": "Alex", "customer_email": "alex@example.com",
            "shipping_address": "123 Street", "payment_token": "tok_success",
            "fulfillment_method": "standard_shipping",
        }
        if gift:
            data.update(is_gift="1", gift_message="Enjoy your gift")
        return client.post("/checkout", data=data, follow_redirects=True)

    assert buy().status_code == 200
    assert buy(True).status_code == 200
    with app.app_context():
        db = get_session()
        orders = db.scalars(select(Order).order_by(Order.id)).all()
        assert [o.is_gift for o in orders] == [False, True]
        assert [o.gift_message for o in orders] == ["", "Enjoy your gift"]
        assert [o.shipping_cents for o in orders] == [9900, 9900]
        assert db.get(Product, first_product_id).stock_quantity == 3
