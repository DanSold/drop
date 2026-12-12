from urllib.parse import quote

from fastapi import APIRouter, Depends, Form, HTTPException, Request, status
from fastapi.responses import RedirectResponse
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user_optional
from app.db.database import get_session
from app.models import Product, User
from app.models.enums import UserRole
from app.schemas.order import BANKS, CheckoutForm
from app.services.orders import (
    SHIPPING_COSTS,
    ProductUnavailable,
    get_user_order,
    list_user_orders,
    place_order,
)
from app.services.products import get_product
from app.web.forms import form_errors
from app.web.templating import templates

router = APIRouter(include_in_schema=False)


async def require_buyer_page(
    request: Request,
    user: User | None = Depends(get_current_user_optional),
) -> User:
    if user is None:
        login_url = f"/inloggen?next={quote(request.url.path)}"
        raise HTTPException(status.HTTP_303_SEE_OTHER, headers={"Location": login_url})
    if user.role == UserRole.ADMIN:
        raise HTTPException(status.HTTP_403_FORBIDDEN)
    return user


async def get_available_product(product_id: int, session: AsyncSession) -> Product:
    product = await get_product(session, product_id)
    if product is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND)
    if product.is_sold:
        raise HTTPException(
            status.HTTP_303_SEE_OTHER, headers={"Location": f"/product/{product.id}"}
        )
    return product


def checkout_page(request: Request, user: User, product: Product, form: dict,
                  errors: dict, status_code: int = 200):
    return templates.TemplateResponse(
        request,
        "checkout/checkout.html",
        {
            "current_user": user,
            "product": product,
            "form": form,
            "errors": errors,
            "banks": BANKS,
            "shipping_costs": SHIPPING_COSTS,
        },
        status_code=status_code,
    )


@router.get("/afrekenen/{product_id:int}")
async def checkout(
    request: Request,
    product_id: int,
    user: User = Depends(require_buyer_page),
    session: AsyncSession = Depends(get_session),
):
    product = await get_available_product(product_id, session)
    form = {
        "full_name": user.full_name,
        "email": user.email,
        "shipping_method": "postnl",
        "payment_method": "ideal",
    }
    return checkout_page(request, user, product, form, {})


@router.post("/afrekenen/{product_id:int}")
async def checkout_submit(
    request: Request,
    product_id: int,
    full_name: str = Form(""),
    email: str = Form(""),
    phone: str = Form(""),
    address: str = Form(""),
    postal_code: str = Form(""),
    city: str = Form(""),
    shipping_method: str = Form(""),
    payment_method: str = Form(""),
    bank: str = Form(""),
    user: User = Depends(require_buyer_page),
    session: AsyncSession = Depends(get_session),
):
    product = await get_available_product(product_id, session)
    form = {
        "full_name": full_name, "email": email, "phone": phone,
        "address": address, "postal_code": postal_code, "city": city,
        "shipping_method": shipping_method, "payment_method": payment_method, "bank": bank,
    }

    try:
        data = CheckoutForm(**form)
    except ValidationError as error:
        return checkout_page(
            request, user, product, form, form_errors(error), status.HTTP_400_BAD_REQUEST
        )

    try:
        order = await place_order(session, user, product.id, data)
    except ProductUnavailable:
        return RedirectResponse(f"/product/{product.id}", status_code=status.HTTP_303_SEE_OTHER)

    return RedirectResponse(f"/bestellingen/{order.id}", status_code=status.HTTP_303_SEE_OTHER)


@router.get("/bestellingen/{order_id:int}")
async def order_confirmation(
    request: Request,
    order_id: int,
    user: User = Depends(require_buyer_page),
    session: AsyncSession = Depends(get_session),
):
    order = await get_user_order(session, user, order_id)
    if order is None:  # bestaat niet of is van iemand anders
        raise HTTPException(status.HTTP_404_NOT_FOUND)
    return templates.TemplateResponse(
        request, "checkout/confirmation.html", {"current_user": user, "order": order}
    )

@router.get("/bestellingen")
async def order_history(
    request: Request,
    user: User = Depends(require_buyer_page),
    session: AsyncSession = Depends(get_session),
):
    orders = await list_user_orders(session, user)
    return templates.TemplateResponse(
        request, "orders/list.html", {"current_user": user, "orders": orders}
    )
