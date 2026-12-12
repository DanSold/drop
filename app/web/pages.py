from decimal import Decimal, InvalidOperation
from enum import StrEnum

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user_optional
from app.db.database import get_session
from app.models import User
from app.models.enums import Category, ProductCondition, Size
from app.services.products import SORT_OPTIONS, CatalogFilters, get_product, list_catalog
from app.web.templating import templates

router = APIRouter(include_in_schema=False)


def parse_page(value: str | None) -> int:
    try:
        return max(int(value), 1)
    except (TypeError, ValueError):
        return 1


def parse_choice(enum_class: type[StrEnum], value: str | None):
    try:
        return enum_class(value) if value else None
    except ValueError:
        return None


def parse_price(value: str | None) -> Decimal | None:
    if not value:
        return None
    try:
        price = Decimal(value.strip().replace(",", "."))
    except InvalidOperation:
        return None
    return price if price.is_finite() and price >= 0 else None


@router.get("/")
async def home(
    request: Request,
    pagina: str | None = None,
    category: str | None = Query(None, alias="type"),
    staat: str | None = None,
    maat: str | None = None,
    van: str | None = None,
    tot: str | None = None,
    sorteer: str | None = None,
    user: User | None = Depends(get_current_user_optional),
    session: AsyncSession = Depends(get_session),
):
    filters = CatalogFilters(
        category=parse_choice(Category, category),
        condition=parse_choice(ProductCondition, staat),
        size=parse_choice(Size, maat),
        min_price=parse_price(van),
        max_price=parse_price(tot),
        sort=sorteer if sorteer in SORT_OPTIONS else "nieuw",
    )
    catalog = await list_catalog(session, parse_page(pagina), filters)
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "current_user": user,
            "catalog": catalog,
            "filters": filters,
            "query": filters.query_string(),
            "sort_options": SORT_OPTIONS,
        },
    )

@router.get("/product/{product_id:int}")
async def product_detail(
    request: Request,
    product_id: int,
    user: User | None = Depends(get_current_user_optional),
    session: AsyncSession = Depends(get_session),
):
    product = await get_product(session, product_id)
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    return templates.TemplateResponse(
        request,
        "product.html",
        {"current_user": user, "product": product},
    )