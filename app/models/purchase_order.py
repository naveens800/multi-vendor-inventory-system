"""Purchase Order model."""

from datetime import datetime
from enum import Enum as PyEnum

from sqlalchemy import ForeignKey, Enum, DateTime, func, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class POStatus(str, PyEnum):
    """Purchase order status."""

    DRAFT = "Draft"
    PENDING = "Pending"
    COMPLETED = "Completed"


class PurchaseOrder(Base):
    """Purchase order header."""

    __tablename__ = "purchase_orders"
    __table_args__ = (
        Index("ix_purchase_orders_status_vendor", "status", "vendor_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    vendor_id: Mapped[int] = mapped_column(
        ForeignKey("vendors.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,  # list POs by vendor; reports JOIN/group by vendor_id
    )
    status: Mapped[POStatus] = mapped_column(
        Enum(POStatus),
        default=POStatus.DRAFT,
        nullable=False,
        index=True,  # reports: WHERE status = COMPLETED
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # Relationships
    vendor: Mapped["Vendor"] = relationship("Vendor", back_populates="purchase_orders")
    line_items: Mapped[list["POLineItem"]] = relationship(
        "POLineItem",
        back_populates="purchase_order",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<PurchaseOrder(id={self.id}, vendor_id={self.vendor_id}, status={self.status})>"
