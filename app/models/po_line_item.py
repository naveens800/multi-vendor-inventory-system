"""Purchase Order line item model."""

from __future__ import annotations

from sqlalchemy import ForeignKey, Integer, Numeric
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class POLineItem(Base):
    """Line item linking a Purchase Order to an Item with quantity and price."""

    __tablename__ = "po_line_items"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    purchase_order_id: Mapped[int] = mapped_column(
        ForeignKey("purchase_orders.id", ondelete="CASCADE"),
        nullable=False,
        index=True,  # get line items by PO; reports JOIN POLineItem -> PurchaseOrder
    )
    item_id: Mapped[int] = mapped_column(
        ForeignKey("items.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,  # stock increment by item; joins Item
    )
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    price_at_purchase: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)

    # Relationships
    purchase_order: Mapped["PurchaseOrder"] = relationship(
        "PurchaseOrder",
        back_populates="line_items",
    )
    item: Mapped["Item"] = relationship("Item", back_populates="po_line_items")

    def __repr__(self) -> str:
        return f"<POLineItem(po_id={self.purchase_order_id}, item_id={self.item_id}, qty={self.quantity})>"
