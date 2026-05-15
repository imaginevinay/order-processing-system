from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Order, OrderItem, OrderStatus
from app.schemas import OrderCreate, OrderStatusUpdate

# Allowed manual transitions via PATCH endpoint.
# PENDING → PROCESSING is reserved for the background scheduler.
VALID_TRANSITIONS: dict[OrderStatus, list[OrderStatus]] = {
    OrderStatus.PENDING: [],
    OrderStatus.PROCESSING: [OrderStatus.SHIPPED],
    OrderStatus.SHIPPED: [OrderStatus.DELIVERED],
    OrderStatus.DELIVERED: [],
    OrderStatus.CANCELLED: [],
}


async def create_order(db: AsyncSession, payload: OrderCreate) -> Order:
    total = sum(item.quantity * item.unit_price for item in payload.items)

    order = Order(
        customer_name=payload.customer_name,
        total_amount=round(total, 2),
    )
    for item in payload.items:
        order.items.append(
            OrderItem(
                product_name=item.product_name,
                quantity=item.quantity,
                unit_price=item.unit_price,
            )
        )

    db.add(order)
    await db.commit()
    await db.refresh(order)
    return order


async def get_order(db: AsyncSession, order_id: str) -> Order:
    order = await db.get(Order, order_id)
    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Order {order_id} not found",
        )
    return order


async def list_orders(
    db: AsyncSession, status_filter: OrderStatus | None = None
) -> list[Order]:
    stmt = select(Order).order_by(Order.created_at.desc())
    if status_filter is not None:
        stmt = stmt.where(Order.status == status_filter)
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def update_order_status(
    db: AsyncSession, order_id: str, payload: OrderStatusUpdate
) -> Order:
    order = await get_order(db, order_id)
    new_status = payload.status

    allowed = VALID_TRANSITIONS.get(order.status, [])
    if new_status not in allowed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Cannot transition from {order.status.value} to {new_status.value}. "
                f"Allowed transitions: {[s.value for s in allowed] if allowed else 'none'}"
            ),
        )

    order.status = new_status
    await db.commit()
    await db.refresh(order)
    return order


async def cancel_order(db: AsyncSession, order_id: str) -> Order:
    order = await get_order(db, order_id)

    if order.status != OrderStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot cancel order in {order.status.value} status. Only PENDING orders can be cancelled.",
        )

    order.status = OrderStatus.CANCELLED
    await db.commit()
    await db.refresh(order)
    return order


async def promote_pending_orders(db: AsyncSession) -> int:
    """Move all PENDING orders to PROCESSING. Returns the count of updated orders."""
    stmt = select(Order).where(Order.status == OrderStatus.PENDING)
    result = await db.execute(stmt)
    orders = list(result.scalars().all())

    for order in orders:
        order.status = OrderStatus.PROCESSING

    await db.commit()
    return len(orders)