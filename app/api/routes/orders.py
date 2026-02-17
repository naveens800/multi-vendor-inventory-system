"""Purchase order endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db
from app.permissions import CanAddVendors, CanChangeStock, CurrentRole
from app.crud.purchase_order import purchase_order_crud
from app.schemas.purchase_order import (
    PurchaseOrderCreate,
    PurchaseOrderUpdateStatus,
    PurchaseOrderResponse,
    PurchaseOrderSummary,
)

router = APIRouter(prefix="/orders", tags=["orders"])


@router.post("/", response_model=PurchaseOrderResponse, status_code=status.HTTP_201_CREATED)
async def create_order(
    payload: PurchaseOrderCreate,
    _role: CanAddVendors,
    db: AsyncSession = Depends(get_db),
) -> PurchaseOrderResponse:
    """
    Create a purchase order.
    Validates that each line item's item is linked to the selected vendor; otherwise 400.
    """
    try:
        po = await purchase_order_crud.create(db, payload=payload)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    return PurchaseOrderResponse.model_validate(po)


@router.get("/", response_model=list[PurchaseOrderSummary])
async def list_orders(
    _role: CurrentRole,
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
) -> list[PurchaseOrderSummary]:
    """List purchase orders. Use GET /orders/{id} for full details with line items."""
    pos = await purchase_order_crud.get_many(db, skip=skip, limit=limit)
    return [PurchaseOrderSummary.model_validate(po) for po in pos]


@router.get("/{order_id}", response_model=PurchaseOrderResponse)
async def get_order(
    order_id: int,
    _role: CurrentRole,
    db: AsyncSession = Depends(get_db),
) -> PurchaseOrderResponse:
    """Get a purchase order by id with line items."""
    po = await purchase_order_crud.get_with_lines(db, order_id)
    if not po:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Purchase order not found.",
        )
    return PurchaseOrderResponse.model_validate(po)


@router.patch("/{order_id}/status", response_model=PurchaseOrderResponse)
async def update_order_status(
    order_id: int,
    payload: PurchaseOrderUpdateStatus,
    _role: CanChangeStock,
    db: AsyncSession = Depends(get_db),
) -> PurchaseOrderResponse:
    """
    Update purchase order status.
    When status is set to Completed, total_stock is incremented for each line item.
    """
    po = await purchase_order_crud.get_with_lines(db, order_id)
    if not po:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Purchase order not found.",
        )
    po = await purchase_order_crud.update_status(
        db, order=po, new_status=payload.status
    )
    return PurchaseOrderResponse.model_validate(po)
