# Data Model: Order Processing API

**Date**: 2026-05-15

## Entities

### Order
- **id**: UUID4 (primary key, unique identifier)
- **customer_name**: String (1-255 characters, customer identifier)
- **status**: Enum (PENDING, PROCESSING, SHIPPED, DELIVERED, CANCELLED)
- **total_amount**: Float (calculated sum of item quantities * unit_prices)
- **created_at**: Timestamp (auto-generated on creation)
- **updated_at**: Timestamp (auto-updated on changes)
- **items**: One-to-many relationship with OrderItem (eager-loaded via selectin)

### OrderItem
- **id**: Autoincrement integer (primary key)
- **order_id**: UUID4 (foreign key to Order, cascade delete)
- **product_name**: String (product identifier)
- **quantity**: Integer (≥1, number of units)
- **unit_price**: Float (≥0, price per unit)

## Relationships
- Order ↔ OrderItem: One-to-many, cascade delete on Order deletion
- Loading: Eager via selectin for Order.items

## Constraints
- Order.id: UUID4 format
- Order.customer_name: Length 1-255
- Order.status: Enum values only
- OrderItem.quantity: ≥1
- OrderItem.unit_price: ≥0
- Foreign key: order_id references Order.id with CASCADE DELETE

## State Transitions
- PENDING → PROCESSING (via scheduler)
- PROCESSING → SHIPPED (via API)
- SHIPPED → DELIVERED (via API)
- PENDING → CANCELLED (via API)
- DELIVERED and CANCELLED are terminal states