"""Role-based permission dependencies.

Role → Permission map:
- Owner:        add vendors ✅, change stock ✅, see profits ✅
- Purchasing:   add vendors ✅, change stock ❌, see profits ✅
- Warehouse:    add vendors ❌, change stock ✅, see profits ❌
- Sales Clerk: add vendors ❌, change stock ❌, see profits ❌

Caller must send header: X-User-Role: Owner | Purchasing | Warehouse | SalesClerk
"""

from enum import Enum
from typing import Annotated

from fastapi import Depends, Header, HTTPException, status


class Role(str, Enum):
    """User roles in the system."""

    OWNER = "Owner"
    PURCHASING = "Purchasing"
    WAREHOUSE = "Warehouse"
    SALES_CLERK = "SalesClerk"


# Roles that can add new vendors and link items to vendors (and create POs)
_CAN_ADD_VENDORS: frozenset[Role] = frozenset({Role.OWNER, Role.PURCHASING})
# Roles that can change stock (PATCH order status → complete, or manual stock edit)
_CAN_CHANGE_STOCK: frozenset[Role] = frozenset({Role.OWNER, Role.WAREHOUSE})
# Roles that can see reports / total profits
_CAN_SEE_PROFITS: frozenset[Role] = frozenset({Role.OWNER, Role.PURCHASING})

_VALID_ROLES: set[str] = {r.value for r in Role}


def _normalize_role(raw: str) -> str:
    """Normalize header value; e.g. 'Sales Clerk' -> 'SalesClerk'."""
    s = raw.strip()
    return "SalesClerk" if s == "Sales Clerk" else s


def get_current_role(
    x_user_role: Annotated[str | None, Header(alias="X-User-Role")] = None,
) -> Role:
    """Dependency: resolve current user role from X-User-Role header. Raises 403 if missing or invalid."""
    if not x_user_role or not x_user_role.strip():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Missing X-User-Role header. Use one of: Owner, Purchasing, Warehouse, SalesClerk.",
        )
    role_str = _normalize_role(x_user_role)
    if role_str not in _VALID_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Invalid X-User-Role: {x_user_role.strip()!r}. Use one of: Owner, Purchasing, Warehouse, SalesClerk.",
        )
    return Role(role_str)


def require_can_add_vendors(role: Annotated[Role, Depends(get_current_role)]) -> Role:
    """Dependency: allow only Owner, Purchasing. Use for POST /vendors, POST /items/{id}/link-vendor, POST /orders."""
    if role not in _CAN_ADD_VENDORS:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only Owner or Purchasing can add vendors, link vendors to items, or create orders.",
        )
    return role


def require_can_change_stock(role: Annotated[Role, Depends(get_current_role)]) -> Role:
    """Dependency: allow only Owner, Warehouse. Use for PATCH /orders/{id}/status (and manual stock updates)."""
    if role not in _CAN_CHANGE_STOCK:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only Owner or Warehouse can change stock levels (e.g. complete a purchase order).",
        )
    return role


def require_can_see_profits(role: Annotated[Role, Depends(get_current_role)]) -> Role:
    """Dependency: allow only Owner, Purchasing. Use for GET /reports/profits."""
    if role not in _CAN_SEE_PROFITS:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only Owner or Purchasing can view profit reports.",
        )
    return role


# Type aliases for use in route signatures (optional but clear)
CurrentRole = Annotated[Role, Depends(get_current_role)]
CanAddVendors = Annotated[Role, Depends(require_can_add_vendors)]
CanChangeStock = Annotated[Role, Depends(require_can_change_stock)]
CanSeeProfits = Annotated[Role, Depends(require_can_see_profits)]
