from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import Order, Product, User
from app.models.enums import OrderStatus, ShippingMethod
from app.schemas.order import CheckoutForm

SHIPPING_COSTS = {
    ShippingMethod.POSTNL: Decimal("4.95"),
    ShippingMethod.OPHALEN: Decimal("0.00"),
}


class ProductUnavailable(Exception):
    """Het item bestaat niet (meer) of is al verkocht."""


async def place_order(
    session: AsyncSession, user: User, product_id: int, data: CheckoutForm
) -> Order:

    product = await session.scalar(
        select(Product).where(Product.id == product_id).with_for_update()
    )
    if product is None or product.is_sold:
        raise ProductUnavailable

    order = Order(
        user_id=user.id,
        product_id=product.id,
        price_at_purchase=product.price,
        shipping_cost=SHIPPING_COSTS[data.shipping_method],
        status=OrderStatus.BETAALD,
        **data.model_dump(),
    )
    product.is_sold = True
    session.add(order)

    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise ProductUnavailable
    return order


async def get_user_order(session: AsyncSession, user: User, order_id: int) -> Order | None:
    return await session.scalar(
        select(Order)
        .options(selectinload(Order.product))
        .where(Order.id == order_id, Order.user_id == user.id)
    )

async def list_user_orders(session: AsyncSession, user: User) -> list[Order]:
    result = await session.scalars(
        select(Order)
        .options(selectinload(Order.product))
        .where(Order.user_id == user.id)
        .order_by(Order.created_at.desc(), Order.id.desc())
    )
    return list(result)



ORDER_FLOW = {
    OrderStatus.BETAALD: OrderStatus.VERZONDEN,
    OrderStatus.VERZONDEN: OrderStatus.BEZORGD,
}


class InvalidStatusChange(Exception):
    """De gevraagde status is niet de volgende stap."""


async def list_all_orders(
    session: AsyncSession, status: OrderStatus | None = None
) -> list[Order]:
    query = (
        select(Order)
        .options(selectinload(Order.product))
        .order_by(Order.created_at.desc(), Order.id.desc())
    )
    if status is not None:
        query = query.where(Order.status == status)
    result = await session.scalars(query)
    return list(result)


async def count_orders_by_status(session: AsyncSession) -> dict[OrderStatus, int]:
    rows = await session.execute(
        select(Order.status, func.count()).group_by(Order.status)
    )
    counts = {status: 0 for status in OrderStatus}
    counts.update(dict(rows.all()))
    return counts


async def get_order(session: AsyncSession, order_id: int) -> Order | None:
    return await session.scalar(
        select(Order).options(selectinload(Order.product)).where(Order.id == order_id)
    )


async def advance_order_status(
    session: AsyncSession, order: Order, new_status: OrderStatus
) -> None:
    if ORDER_FLOW.get(order.status) != new_status:
        raise InvalidStatusChange
    order.status = new_status
    await session.commit()
