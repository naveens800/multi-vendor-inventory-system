"""Item model."""

from sqlalchemy import String, Text, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Item(Base):
    """Stock item entity."""

    __tablename__ = "items"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    sku: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(256), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    total_stock: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Relationships
    item_vendors: Mapped[list["ItemVendor"]] = relationship(
        "ItemVendor",
        back_populates="item",
        cascade="all, delete-orphan",
    )
    po_line_items: Mapped[list["POLineItem"]] = relationship(
        "POLineItem",
        back_populates="item",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<Item(id={self.id}, sku={self.sku!r})>"
