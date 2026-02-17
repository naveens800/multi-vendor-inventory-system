"""Item CRUD operations."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.crud.base import CRUDBase
from app.models.item import Item
from app.schemas.item import ItemCreate, ItemUpdate


class CRUDItem(CRUDBase[Item]):
    """CRUD for Item with create and update."""

    async def get_by_sku(self, db: AsyncSession, sku: str) -> Item | None:
        """Fetch item by unique SKU."""
        result = await db.execute(select(Item).where(Item.sku == sku))
        return result.scalar_one_or_none()

    async def create(self, db: AsyncSession, *, payload: ItemCreate) -> Item:
        """Create a new item."""
        item = Item(
            sku=payload.sku,
            name=payload.name,
            description=payload.description,
            total_stock=payload.total_stock,
        )
        db.add(item)
        await db.flush()
        await db.refresh(item)
        return item

    async def update(
        self,
        db: AsyncSession,
        *,
        item: Item,
        payload: ItemUpdate,
    ) -> Item:
        """Update an item with partial data."""
        data = payload.model_dump(exclude_unset=True)
        for key, value in data.items():
            setattr(item, key, value)
        await db.flush()
        await db.refresh(item)
        return item

    async def increment_stock(
        self,
        db: AsyncSession,
        *,
        item_id: int,
        quantity: int,
    ) -> None:
        """Increment total_stock for an item by quantity."""
        item = await self.get(db, item_id)
        if item is not None:
            item.total_stock += quantity
            await db.flush()


item_crud = CRUDItem(Item)
