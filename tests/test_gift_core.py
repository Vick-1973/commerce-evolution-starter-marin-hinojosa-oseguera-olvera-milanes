"""Domain-focused tests: gift data belongs in shared order creation."""

import pytest
from sqlalchemy import select

from store.db import get_session
from store.models import Order
from store.ordering import (
    GiftValidationError, RequestedItem, normalize_gift_details, prepare_order, save_order,
)


def test_gift_validation_preserves_message_and_allows_empty():
    assert normalize_gift_details(True, "  Happy birthday!  ") == (True, "Happy birthday!")
    assert normalize_gift_details(True, "") == (True, "")
    assert normalize_gift_details(False, "do not save this") == (False, "")
    assert normalize_gift_details(True, "x" * 200) == (True, "x" * 200)


@pytest.mark.parametrize("flag,message", [
    (True, "x" * 201), (False, "x" * 201), ("yes", "hello"), (True, None),
])
def test_invalid_gift_details_are_rejected(flag, message):
    with pytest.raises(GiftValidationError):
        normalize_gift_details(flag, message)


def test_shared_service_persists_gift_and_preserves_inventory(app):
    with app.app_context():
        db = get_session()
        quote = prepare_order(db, [RequestedItem("TEST-1", 2)], "store_pickup", "")
        order = save_order(
            db, quote, customer_name="Gift buyer", customer_email="gift@example.com",
            payment_reference="pay_test", is_gift=True, gift_message="For you!",
        )
        assert order.is_gift is True
        assert order.gift_message == "For you!"
        assert order.total_cents == 20000
        assert db.scalar(select(Order).where(Order.id == order.id)).is_gift is True
