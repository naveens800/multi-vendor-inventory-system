"""Vendor CRUD endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db
from app.permissions import CanAddVendors, CurrentRole
from app.crud.vendor import vendor_crud
from app.schemas.vendor import VendorCreate, VendorUpdate, VendorResponse

router = APIRouter(prefix="/vendors", tags=["vendors"])


@router.post("/", response_model=VendorResponse, status_code=status.HTTP_201_CREATED)
async def create_vendor(
    payload: VendorCreate,
    _role: CanAddVendors,
    db: AsyncSession = Depends(get_db),
) -> VendorResponse:
    """Create a new vendor."""
    vendor = await vendor_crud.create(db, payload=payload)
    return VendorResponse.model_validate(vendor)


@router.get("/", response_model=list[VendorResponse])
async def list_vendors(
    _role: CurrentRole,
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
) -> list[VendorResponse]:
    """List vendors with optional pagination."""
    vendors = await vendor_crud.get_many(db, skip=skip, limit=limit)
    return [VendorResponse.model_validate(v) for v in vendors]


@router.get("/{vendor_id}", response_model=VendorResponse)
async def get_vendor(
    vendor_id: int,
    _role: CurrentRole,
    db: AsyncSession = Depends(get_db),
) -> VendorResponse:
    """Get a single vendor by id."""
    vendor = await vendor_crud.get(db, vendor_id)
    if not vendor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vendor not found.",
        )
    return VendorResponse.model_validate(vendor)


@router.patch("/{vendor_id}", response_model=VendorResponse)
async def update_vendor(
    vendor_id: int,
    payload: VendorUpdate,
    _role: CanAddVendors,
    db: AsyncSession = Depends(get_db),
) -> VendorResponse:
    """Update a vendor (partial)."""
    vendor = await vendor_crud.get(db, vendor_id)
    if not vendor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vendor not found.",
        )
    vendor = await vendor_crud.update(db, vendor=vendor, payload=payload)
    return VendorResponse.model_validate(vendor)
