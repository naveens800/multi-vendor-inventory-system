"""Unit tests for permission/role logic."""

import pytest
from fastapi import HTTPException

from app.permissions import (
    Role,
    get_current_role,
    _normalize_role,
    require_can_add_vendors,
    require_can_change_stock,
    require_can_see_profits,
)


class TestNormalizeRole:
    """Header value normalization."""

    def test_sales_clerk_with_space(self):
        assert _normalize_role("Sales Clerk") == "SalesClerk"

    def test_other_roles_unchanged(self):
        assert _normalize_role("Owner") == "Owner"
        assert _normalize_role("  Purchasing  ") == "Purchasing"


class TestGetCurrentRole:
    """Role resolution from header (dependency behavior tested via integration)."""

    def test_missing_header_raises_403(self):
        with pytest.raises(HTTPException) as exc_info:
            get_current_role(x_user_role=None)
        assert exc_info.value.status_code == 403
        assert "Missing" in exc_info.value.detail

    def test_empty_header_raises_403(self):
        with pytest.raises(HTTPException) as exc_info:
            get_current_role(x_user_role="   ")
        assert exc_info.value.status_code == 403

    def test_valid_roles_return_enum(self):
        assert get_current_role(x_user_role="Owner") == Role.OWNER
        assert get_current_role(x_user_role="Purchasing") == Role.PURCHASING
        assert get_current_role(x_user_role="Warehouse") == Role.WAREHOUSE
        assert get_current_role(x_user_role="SalesClerk") == Role.SALES_CLERK
        assert get_current_role(x_user_role="Sales Clerk") == Role.SALES_CLERK

    def test_invalid_role_raises_403(self):
        with pytest.raises(HTTPException) as exc_info:
            get_current_role(x_user_role="Admin")
        assert exc_info.value.status_code == 403
        assert "Invalid" in exc_info.value.detail


class TestRequirePermissions:
    """Permission dependencies raise 403 when role not allowed."""

    def test_require_can_add_vendors_owner_ok(self):
        assert require_can_add_vendors(Role.OWNER) == Role.OWNER

    def test_require_can_add_vendors_purchasing_ok(self):
        assert require_can_add_vendors(Role.PURCHASING) == Role.PURCHASING

    def test_require_can_add_vendors_warehouse_forbidden(self):
        with pytest.raises(HTTPException) as exc_info:
            require_can_add_vendors(Role.WAREHOUSE)
        assert exc_info.value.status_code == 403

    def test_require_can_change_stock_warehouse_ok(self):
        assert require_can_change_stock(Role.WAREHOUSE) == Role.WAREHOUSE

    def test_require_can_change_stock_purchasing_forbidden(self):
        with pytest.raises(HTTPException) as exc_info:
            require_can_change_stock(Role.PURCHASING)
        assert exc_info.value.status_code == 403

    def test_require_can_see_profits_sales_clerk_forbidden(self):
        with pytest.raises(HTTPException) as exc_info:
            require_can_see_profits(Role.SALES_CLERK)
        assert exc_info.value.status_code == 403

    def test_require_can_see_profits_owner_ok(self):
        assert require_can_see_profits(Role.OWNER) == Role.OWNER
