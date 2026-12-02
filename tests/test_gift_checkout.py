"""Gift checkout must use the original web payment and inventory workflow."""

from sqlalchemy import func, select

from store.db import get_session
from store.models import Order, Product
from store.payments import FakePaymentProcessor


def _buy(client, pid, **gift_fields):
    client.post(f"/cart/add/{pid}")
    data = {
        "customer_name": "Gift customer", "customer_email": "buyer@example.com",
        "shipping_address": "123 Main Street", "payment_token": "tok_success",
        **gift_fields,
    }
    return client.post("/checkout", data=data, follow_redirects=True)


def test_checkout_offers_optional_gift_fields(client, first_product_id):
    client.post(f"/cart/add/{first_product_id}")
    page = client.get("/checkout")
    assert b'name="is_gift"' in page.data
    assert b'name="gift_message"' in page.data
    assert b'maxlength="200"' in page.data


def test_gift_purchase_persists_flag_and_message(client, app, first_product_id):
    response = _buy(client, first_product_id, is_gift="1", gift_message="Enjoy it!")
    assert response.status_code == 200
    with app.app_context():
        db = get_session()
        order = db.scalar(select(Order))
        assert order.is_gift is True
        assert order.gift_message == "Enjoy it!"
        assert order.payment_reference.startswith("pay_")
        assert db.get(Product, first_product_id).stock_quantity == 4


def test_regular_checkout_discards_unselected_message(client, app, first_product_id):
    response = _buy(client, first_product_id, gift_message="Should be ignored")
    assert response.status_code == 200
    with app.app_context():
        order = get_session().scalar(select(Order))
        assert order.is_gift is False
        assert order.gift_message == ""


def test_201_character_message_rejected_before_payment(client, app, first_product_id, monkeypatch):
    def forbidden_charge(*args, **kwargs):
        raise AssertionError("Invalid gift must not reach payment")
    monkeypatch.setattr(FakePaymentProcessor, "charge", forbidden_charge)
    response = _buy(client, first_product_id, is_gift="1", gift_message="x" * 201)
    assert response.status_code == 200
    assert b"must not exceed 200 characters" in response.data
    with app.app_context():
        db = get_session()
        assert db.scalar(select(func.count()).select_from(Order)) == 0
        assert db.get(Product, first_product_id).stock_quantity == 5


def test_200_character_message_is_accepted(client, app, first_product_id):
    _buy(client, first_product_id, is_gift="1", gift_message="a" * 200)
    with app.app_context():
        assert get_session().scalar(select(Order)).gift_message == "a" * 200


def test_gift_with_declined_payment_creates_no_order(client, app, first_product_id):
    client.post(f"/cart/add/{first_product_id}")
    response = client.post("/checkout", data={
        "customer_name": "Gift Buyer", "customer_email": "buyer@example.com",
        "shipping_address": "Street", "payment_token": "tok_fail",
        "is_gift": "1", "gift_message": "Hello",
    }, follow_redirects=True)
    assert b"Payment was declined" in response.data
    with app.app_context():
        assert get_session().scalar(select(func.count()).select_from(Order)) == 0
        assert get_session().get(Product, first_product_id).stock_quantity == 5
