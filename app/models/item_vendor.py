"""Item-Vendor association model (approved vendor per item + unit cost)."""

from sqlalchemy import ForeignKey, Numeric, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class ItemVendor(Base):
    """Many-to-many link between Item and Vendor with unit_cost for that pair."""

    __tablename__ = "item_vendors"
    __table_args__ = (
        UniqueConstraint("item_id", "vendor_id", name="uq_item_vendor_pair"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    item_id: Mapped[int] = mapped_column(
        ForeignKey("items.id", ondelete="CASCADE"),
        nullable=False,
        index=True,  # get_suppliers_for_item WHERE item_id = ?; get_link (composite with vendor_id)
    )
    vendor_id: Mapped[int] = mapped_column(
        ForeignKey("vendors.id", ondelete="CASCADE"),
        nullable=False,
        index=True,  # joins Vendor; get_link lookup
    )
    unit_cost: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)

    # Relationships
    item: Mapped["Item"] = relationship("Item", back_populates="item_vendors")
    vendor: Mapped["Vendor"] = relationship("Vendor", back_populates="item_vendors")

    def __repr__(self) -> str:
        return f"<ItemVendor(item_id={self.item_id}, vendor_id={self.vendor_id})>"
