"""Item and item-vendor (link/suppliers) endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db
from app.logging_config import get_logger
from app.permissions import CanAddVendors, CurrentRole
from app.crud.item import item_crud
from app.crud.vendor import vendor_crud
from app.crud.item_vendor import item_vendor_crud
from app.schemas.item import ItemCreate, ItemUpdate, ItemResponse
from app.schemas.item_vendor import LinkVendorRequest, ItemVendorResponse, SupplierInfo

router = APIRouter(prefix="/items", tags=["items"])
logger = get_logger(__name__)


@router.post("/", response_model=ItemResponse, status_code=status.HTTP_201_CREATED)
async def create_item(
    payload: ItemCreate,
    _role: CanAddVendors,
    db: AsyncSession = Depends(get_db),
) -> ItemResponse:
    """Create a new item."""
    existing = await item_crud.get_by_sku(db, sku=payload.sku)
    if existing:
        logger.warning("item_create_duplicate_sku", sku=payload.sku)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Item with SKU {payload.sku!r} already exists.",
        )
    item = await item_crud.create(db, payload=payload)
    logger.info("item_created", item_id=item.id, sku=item.sku)
    return ItemResponse.model_validate(item)


@router.get("/", response_model=list[ItemResponse])
async def list_items(
    _role: CurrentRole,
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
) -> list[ItemResponse]:
    """List items with optional pagination."""
    items = await item_crud.get_many(db, skip=skip, limit=limit)
    return [ItemResponse.model_validate(i) for i in items]


@router.get("/{item_id}", response_model=ItemResponse)
async def get_item(
    item_id: int,
    _role: CurrentRole,
    db: AsyncSession = Depends(get_db),
) -> ItemResponse:
    """Get a single item by id."""
    item = await item_crud.get(db, item_id)
    if not item:
        logger.warning("item_not_found", item_id=item_id)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Item not found.",
        )
    return ItemResponse.model_validate(item)


@router.patch("/{item_id}", response_model=ItemResponse)
async def update_item(
    item_id: int,
    payload: ItemUpdate,
    _role: CurrentRole,
    db: AsyncSession = Depends(get_db),
) -> ItemResponse:
    """Update an item (partial)."""
    item = await item_crud.get(db, item_id)
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Item not found.",
        )
    if payload.sku is not None:
        existing = await item_crud.get_by_sku(db, sku=payload.sku)
        if existing and existing.id != item_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Item with SKU {payload.sku!r} already exists.",
            )
    item = await item_crud.update(db, item=item, payload=payload)
    return ItemResponse.model_validate(item)


@router.post(
    "/{item_id}/link-vendor/",
    response_model=ItemVendorResponse,
    status_code=status.HTTP_201_CREATED,
)
async def link_vendor(
    item_id: int,
    payload: LinkVendorRequest,
    _role: CanAddVendors,
    db: AsyncSession = Depends(get_db),
) -> ItemVendorResponse:
    """Approve a vendor for an item and set unit cost. Required before ordering from that vendor."""
    item = await item_crud.get(db, item_id)
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Item not found.",
        )
    vendor = await vendor_crud.get(db, payload.vendor_id)
    if not vendor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vendor not found.",
        )
    existing = await item_vendor_crud.get_link(
        db, item_id=item_id, vendor_id=payload.vendor_id
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This item is already linked to this vendor.",
        )
    link = await item_vendor_crud.link_vendor(db, item_id=item_id, payload=payload)
    return ItemVendorResponse.model_validate(link)


@router.get("/{item_id}/suppliers", response_model=list[SupplierInfo])
async def get_item_suppliers(
    item_id: int,
    _role: CurrentRole,
    db: AsyncSession = Depends(get_db),
) -> list[SupplierInfo]:
    """List all approved vendors (suppliers) for a specific item."""
    item = await item_crud.get(db, item_id)
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Item not found.",
        )
    suppliers = await item_vendor_crud.get_suppliers_for_item(db, item_id=item_id)
    return suppliers
