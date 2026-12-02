from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base
from .fulfillment import DEFAULT_FULFILLMENT_CODE


class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(primary_key=True)
    sku: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(120))
    description: Mapped[str] = mapped_column(Text)
    price_cents: Mapped[int] = mapped_column(Integer)
    stock_quantity: Mapped[int] = mapped_column(Integer, default=0)
    image_url: Mapped[str] = mapped_column(String(255))
    active: Mapped[int] = mapped_column(Integer, default=1)


class Order(Base):
    __tablename__ = "orders"
    # Nullable external IDs permit many storefront orders; marketplace IDs are unique.
    __table_args__ = (
        Index("uq_orders_source_external", "source", "external_order_id", unique=True),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    source: Mapped[str] = mapped_column(
        String(20), nullable=False, default="storefront", server_default="storefront",
    )
    external_order_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    external_payload_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    customer_name: Mapped[str] = mapped_column(String(120))
    customer_email: Mapped[str] = mapped_column(String(160))
    # Empty string is allowed for Store Pickup (no shipping address).
    shipping_address: Mapped[str] = mapped_column(Text)
    fulfillment_method: Mapped[str] = mapped_column(
        String(40), nullable=False,
        default=DEFAULT_FULFILLMENT_CODE,
        server_default=DEFAULT_FULFILLMENT_CODE,
    )
    # Gift metadata stays on the order, not on each order item.
    is_gift: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="0",
    )
    gift_message: Mapped[str] = mapped_column(
        Text, nullable=False, default="", server_default="",
    )
    subtotal_cents: Mapped[int] = mapped_column(Integer)
    shipping_cents: Mapped[int] = mapped_column(Integer)
    total_cents: Mapped[int] = mapped_column(Integer)
    payment_reference: Mapped[str] = mapped_column(String(80))
    status: Mapped[str] = mapped_column(String(30), default="confirmed")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
    )

    items: Mapped[list["OrderItem"]] = relationship(
        back_populates="order",
        cascade="all, delete-orphan",
        order_by="OrderItem.id",
    )


class OrderItem(Base):
    __tablename__ = "order_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"))
    sku: Mapped[str] = mapped_column(String(40))
    product_name: Mapped[str] = mapped_column(String(120))
    unit_price_cents: Mapped[int] = mapped_column(Integer)
    quantity: Mapped[int] = mapped_column(Integer)

    order: Mapped[Order] = relationship(back_populates="items")
