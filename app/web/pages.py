from fastapi import APIRouter, Depends, Request

from app.api.deps import get_current_user_optional
from app.models import User
from app.web.templating import templates

router = APIRouter(include_in_schema=False)


@router.get("/")
async def home(
    request: Request,
    user: User | None = Depends(get_current_user_optional),
):
    return templates.TemplateResponse(
        request, "index.html", {"current_user": user}
    )