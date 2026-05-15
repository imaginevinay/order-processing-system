from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Order, OrderItem, OrderStatus
from app.services.order_service import promote_pending_orders


async def _create_order(db: AsyncSession, status: OrderStatus = OrderStatus.PENDING) -> Order:
    order = Order(customer_name="Test User", total_amount=10.0, status=status)
    order.items.append(
        OrderItem(product_name="Item", quantity=1, unit_price=10.0)
    )
    db.add(order)
    await db.commit()
    await db.refresh(order)
    return order


async def test_promote_pending_orders(db_session):
    await _create_order(db_session, OrderStatus.PENDING)
    await _create_order(db_session, OrderStatus.PENDING)
    await _create_order(db_session, OrderStatus.PROCESSING)

    count = await promote_pending_orders(db_session)
    assert count == 2


async def test_promote_no_pending_orders(db_session):
    await _create_order(db_session, OrderStatus.PROCESSING)
    await _create_order(db_session, OrderStatus.SHIPPED)

    count = await promote_pending_orders(db_session)
    assert count == 0