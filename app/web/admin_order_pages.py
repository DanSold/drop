from fastapi import APIRouter, Depends, Form, HTTPException, Query, Request, status
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_session
from app.models import Order, User
from app.models.enums import OrderStatus
from app.services.orders import (
    ORDER_FLOW,
    InvalidStatusChange,
    advance_order_status,
    count_orders_by_status,
    get_order,
    list_all_orders,
)
from app.web.admin_pages import require_admin_page
from app.web.templating import templates

router = APIRouter(prefix="/beheer/bestellingen", include_in_schema=False)

STATUS_FLOW = list(OrderStatus)


async def get_order_or_404(
    order_id: int, session: AsyncSession = Depends(get_session)
) -> Order:
    order = await get_order(session, order_id)
    if order is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND)
    return order


def render_detail(request, user, order, updated=False, error=None, status_code=status.HTTP_200_OK):
    return templates.TemplateResponse(
        request,
        "admin/order_detail.html",
        {
            "current_user": user,
            "order": order,
            "flow": STATUS_FLOW,
            "step": STATUS_FLOW.index(order.status),
            "next_status": ORDER_FLOW.get(order.status),
            "updated": updated,
            "error": error,
        },
        status_code=status_code,
    )


@router.get("")
async def order_overview(
    request: Request,
    status_filter: str | None = Query(None, alias="status"),
    user: User = Depends(require_admin_page),
    session: AsyncSession = Depends(get_session),
):
    try:
        active = OrderStatus(status_filter) if status_filter else None
    except ValueError:
        active = None

    orders = await list_all_orders(session, active)
    counts = await count_orders_by_status(session)
    return templates.TemplateResponse(
        request,
        "admin/orders.html",
        {
            "current_user": user,
            "orders": orders,
            "counts": counts,
            "total": sum(counts.values()),
            "active": active,
        },
    )


@router.get("/{order_id:int}")
async def order_detail(
    request: Request,
    bijgewerkt: int | None = None,
    user: User = Depends(require_admin_page),
    order: Order = Depends(get_order_or_404),
):
    return render_detail(request, user, order, updated=bool(bijgewerkt))


@router.post("/{order_id:int}/status")
async def order_status_submit(
    request: Request,
    new_status: str = Form(""),
    user: User = Depends(require_admin_page),
    order: Order = Depends(get_order_or_404),
    session: AsyncSession = Depends(get_session),
):
    try:
        await advance_order_status(session, order, OrderStatus(new_status))
    except (ValueError, InvalidStatusChange):
        return render_detail(
            request,
            user,
            order,
            error="Deze statuswijziging is niet mogelijk. Ververs de pagina en probeer het opnieuw.",
            status_code=status.HTTP_409_CONFLICT,
        )

    return RedirectResponse(
        f"/beheer/bestellingen/{order.id}?bijgewerkt=1",
        status_code=status.HTTP_303_SEE_OTHER,
    )
