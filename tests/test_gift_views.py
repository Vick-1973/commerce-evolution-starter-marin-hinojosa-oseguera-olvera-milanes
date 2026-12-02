"""Order details and history identify gifts and safely render their messages."""

from sqlalchemy import select
from store.db import get_session
from store.models import Order


def _submit(client, product_id, gift=False, message=""):
    client.post(f"/cart/add/{product_id}")
    data = {
        "customer_name": "Alex", "customer_email": "alex@example.com",
        "shipping_address": "Street 1", "payment_token": "tok_success",
    }
    if gift:
        data["is_gift"] = "1"
        data["gift_message"] = message
    return client.post("/checkout", data=data, follow_redirects=True)


def test_gift_message_visible_in_confirmation_and_history(client, first_product_id):
    response = _submit(client, first_product_id, True, "Happy birthday!")
    assert b"Gift order" in response.data
    assert b"Happy birthday!" in response.data
    history = client.get("/orders")
    assert b"Gift order" in history.data
    assert b"Happy birthday!" in history.data


def test_regular_order_is_not_mislabeled_gift(client, first_product_id):
    response = _submit(client, first_product_id)
    assert b"Regular order" in response.data
    assert b"Gift message:" not in response.data
    history = client.get("/orders")
    assert b"Gift order" not in history.data


def test_gift_without_message_is_labeled(client, first_product_id):
    response = _submit(client, first_product_id, True)
    assert b"Gift order" in response.data
    assert b"Gift message:" not in response.data
    assert b"Gift order" in client.get("/orders").data


def test_gift_message_is_html_escaped(client, first_product_id):
    html = '<script>alert("hi")</script>'
    response = _submit(client, first_product_id, True, html)
    assert b"<script>" not in response.data
    assert b"&lt;script&gt;" in response.data
    history = client.get("/orders")
    assert b"<script>" not in history.data
    assert b"&lt;script&gt;" in history.data
