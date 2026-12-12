from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user_optional
from app.db.database import get_session
from app.models import User
from app.services.products import list_catalog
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