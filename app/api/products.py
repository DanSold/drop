from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_session
from app.schemas.product import ProductPage
from app.services.products import list_products, parse_filters

router = APIRouter(prefix="/api/products", tags=["products"])


@router.get("", response_model=ProductPage)
async def get_products(request: Request, session: AsyncSession = Depends(get_session)):
    return await list_products(session, parse_filters(request.query_params))