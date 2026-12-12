from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user_optional
from app.db.database import get_session
from app.models import User
from app.services.products import get_product, list_catalog
from app.web.templating import templates

router = APIRouter(include_in_schema=False)


def parse_page(value: str | None) -> int:
    """?pagina=abc of ?pagina=-3 geeft gewoon pagina 1, geen foutmelding."""
    try:
        return max(int(value), 1)
    except (TypeError, ValueError):
        return 1


@router.get("/")
async def home(
    request: Request,
    pagina: str | None = None,
    user: User | None = Depends(get_current_user_optional),
    session: AsyncSession = Depends(get_session),
):
    catalog = await list_catalog(session, parse_page(pagina))
    return templates.TemplateResponse(
        request,
        "index.html",
        {"current_user": user, "catalog": catalog},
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