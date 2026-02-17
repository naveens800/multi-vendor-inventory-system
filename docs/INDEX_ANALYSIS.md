# Database Index Analysis and Optimization

This document explains how indexing is used to optimize database performance for the Inventory Management API, and how to reason about future index choices.

---

## 1. Why index?

- **Speed up WHERE / JOIN / ORDER BY / GROUP BY**: Without an index, the database does a full table scan (O(n)). With a B-tree index, lookups and range scans are O(log n) and often allow index-only scans.
- **Enforce uniqueness**: Unique constraints create unique indexes; they also optimize lookups for that key.
- **Trade-off**: Indexes speed reads but slow writes (INSERT/UPDATE/DELETE) and use storage. Add indexes for columns that are frequently filtered, joined, or sorted on.

---

## 2. Query patterns and index choices

### 2.1 `items`

| Query | Location | Columns used | Index |
|-------|----------|--------------|--------|
| Get by id | CRUD base, routes | `id` | Primary key (implicit index) |
| Get by SKU | `item_crud.get_by_sku` | `sku` | **Unique + index** (model: `unique=True, index=True`) |
| List (paginated) | CRUD base | `id` ORDER BY | Primary key used for ordering |

**Already optimal:** Primary key on `id`; unique index on `sku` for lookups and duplicate checks.

**Optional:** If you add “search by name”, consider `CREATE INDEX ix_items_name ON items (name);` or a text search index.

---

### 2.2 `vendors`

| Query | Location | Columns used | Index |
|-------|----------|--------------|--------|
| Get by id | CRUD base, routes | `id` | Primary key |
| List (paginated) | CRUD base | `id` ORDER BY | Primary key |

**No extra indexes added:** Only primary key lookups and list by id; no filters on `name` or `is_active` in current code.

**Optional:** If you add “filter active vendors” or “search by name”, add indexes on `is_active` and/or `name`.

---

### 2.3 `item_vendors`

| Query | Location | Columns used | Index |
|-------|----------|--------------|--------|
| Get link by (item_id, vendor_id) | `item_vendor_crud.get_link` | `item_id`, `vendor_id` | **Unique on (item_id, vendor_id)** + **index on item_id** + **index on vendor_id** |
| List suppliers for item | `item_vendor_crud.get_suppliers_for_item` | `item_id` (JOIN vendor_id) | Same indexes |

**Added:**

- **Unique constraint** `uq_item_vendor_pair` on `(item_id, vendor_id)`: enforces one row per pair and gives a unique index for `get_link(item_id, vendor_id)`.
- **Index on `item_id`**: supports `WHERE item_id = ?` (suppliers for one item) and the leftmost column of the unique index.
- **Index on `vendor_id`**: supports JOINs to `vendors` and lookups by vendor.

**Note:** In PostgreSQL, a FOREIGN KEY does **not** create an index on the referencing column; we add these explicitly.

---

### 2.4 `purchase_orders`

| Query | Location | Columns used | Index |
|-------|----------|--------------|--------|
| Get by id | `purchase_order_crud.get_with_lines` | `id` | Primary key |
| List (paginated) | `purchase_order_crud.get_many` | `id` ORDER BY | Primary key |
| Reports: completed POs | `reports.get_profits_report` | `status = COMPLETED` | **Index on status** |
| Reports: by vendor | Same | `status`, `vendor_id` GROUP BY vendor_id | **Composite index (status, vendor_id)** |
| JOIN from po_line_items | Reports, PO lines | `vendor_id` | **Index on vendor_id** |

**Added:**

- **Index on `vendor_id`**: JOINs from `po_line_items` and reports; “list POs by vendor”.
- **Index on `status`**: `WHERE status = 'Completed'` in reports.
- **Composite index** `ix_purchase_orders_status_vendor` on `(status, vendor_id)`: for the report that filters by status and groups by vendor_id (one index can serve both filter and group).

---

### 2.5 `po_line_items`

| Query | Location | Columns used | Index |
|-------|----------|--------------|--------|
| Lines for a PO | `purchase_order_crud._apply_stock_increment`, get_with_lines | `purchase_order_id` | **Index on purchase_order_id** |
| Reports: JOIN to PO | `reports.get_profits_report` | `purchase_order_id` → PurchaseOrder | Same index |
| Stock update by item | CRUD (by item_id) | `item_id` (indirect via PO lines) | **Index on item_id** |

**Added:**

- **Index on `purchase_order_id`**: all “lines for this PO” and JOINs from reports.
- **Index on `item_id`**: useful for “all lines for this item” and future analytics; joins to `items`.

---

## 3. Summary of indexes (as implemented)

| Table | Index | Type | Purpose |
|-------|--------|------|--------|
| items | (id) | PK | Get by id |
| items | (sku) | Unique | Get by SKU, duplicate check |
| vendors | (id) | PK | Get by id |
| item_vendors | (item_id, vendor_id) | Unique | One link per pair; get_link lookup |
| item_vendors | (item_id) | B-tree | Suppliers for item |
| item_vendors | (vendor_id) | B-tree | Joins, lookups by vendor |
| purchase_orders | (id) | PK | Get by id |
| purchase_orders | (vendor_id) | B-tree | Joins, list by vendor |
| purchase_orders | (status) | B-tree | Reports WHERE status = COMPLETED |
| purchase_orders | (status, vendor_id) | B-tree composite | Reports filter + group by vendor |
| po_line_items | (purchase_order_id) | B-tree | Lines per PO; JOINs in reports |
| po_line_items | (item_id) | B-tree | Joins; stock/analytics by item |

---

## 4. Optional / future considerations

- **Partial index (PostgreSQL):** If reports almost always use `status = 'Completed'`, a partial index can be smaller and faster:
  ```sql
  CREATE INDEX ix_purchase_orders_completed_vendor
  ON purchase_orders (vendor_id) WHERE status = 'Completed';
  ```
- **created_at:** If you add “recent POs” or “POs by date range”, add an index on `purchase_orders(created_at)` or `(vendor_id, created_at)`.
- **Full-text search:** For search on item name/description, use PostgreSQL `tsvector` / `GIN` instead of a plain B-tree on text.

---

## 5. Applying the changes

Indexes are defined on the SQLAlchemy models. If you use `Base.metadata.create_all()` (e.g. in dev), they are created with the tables. For production, use migrations (e.g. Alembic) so you can add or drop indexes without recreating tables.

To inspect indexes in PostgreSQL:

```sql
\di+                    -- list indexes
\d item_vendors        -- table definition including indexes
```
