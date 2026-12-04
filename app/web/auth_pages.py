from fastapi import APIRouter, Depends, Form, Request, status
from fastapi.responses import RedirectResponse
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import set_auth_cookie
from app.api.deps import get_current_user_optional
from app.core.security import ACCESS_TOKEN_COOKIE
from app.db.database import get_session
from app.models import User
from app.schemas.user import UserCreate, UserLogin
from app.services.users import EmailAlreadyRegistered, authenticate_user, create_user
from app.web.forms import form_errors, safe_next
from app.web.templating import templates

router = APIRouter(include_in_schema=False)


@router.get("/inloggen")
async def login_page(
    request: Request,
    next: str = "/",
    user: User | None = Depends(get_current_user_optional),
):
    if user:
        return RedirectResponse(safe_next(next), status_code=status.HTTP_303_SEE_OTHER)
    return templates.TemplateResponse(
        request,
        "auth/login.html",
        {"current_user": None, "next": safe_next(next), "errors": {}, "form": {}},
    )


@router.post("/inloggen")
async def login_submit(
    request: Request,
    email: str = Form(""),
    password: str = Form(""),
    next: str = Form("/"),
    session: AsyncSession = Depends(get_session),
):
    context = {"current_user": None, "next": safe_next(next), "form": {"email": email}}

    try:
        data = UserLogin(email=email, password=password)
    except ValidationError as error:
        context["errors"] = form_errors(error)
        return templates.TemplateResponse(
            request, "auth/login.html", context, status_code=status.HTTP_400_BAD_REQUEST
        )

    user = await authenticate_user(session, data.email, data.password)
    if user is None:
        context["errors"] = {"form": "Onjuist e-mailadres of wachtwoord"}
        return templates.TemplateResponse(
            request, "auth/login.html", context, status_code=status.HTTP_400_BAD_REQUEST
        )

    response = RedirectResponse(safe_next(next), status_code=status.HTTP_303_SEE_OTHER)
    set_auth_cookie(response, user.id)
    return response


@router.get("/registreren")
async def register_page(
    request: Request,
    user: User | None = Depends(get_current_user_optional),
):
    if user:
        return RedirectResponse("/", status_code=status.HTTP_303_SEE_OTHER)
    return templates.TemplateResponse(
        request, "auth/register.html", {"current_user": None, "errors": {}, "form": {}}
    )


@router.post("/registreren")
async def register_submit(
    request: Request,
    full_name: str = Form(""),
    email: str = Form(""),
    password: str = Form(""),
    session: AsyncSession = Depends(get_session),
):
    context = {
        "current_user": None,
        "form": {"full_name": full_name, "email": email},
    }

    try:
        data = UserCreate(full_name=full_name, email=email, password=password)
        user = await create_user(session, data)
    except ValidationError as error:
        context["errors"] = form_errors(error)
    except EmailAlreadyRegistered:
        context["errors"] = {"email": "Dit e-mailadres is al geregistreerd"}
    else:
        response = RedirectResponse("/", status_code=status.HTTP_303_SEE_OTHER)
        set_auth_cookie(response, user.id)
        return response

    return templates.TemplateResponse(
        request, "auth/register.html", context, status_code=status.HTTP_400_BAD_REQUEST
    )


@router.post("/uitloggen")
async def logout_submit():
    response = RedirectResponse("/", status_code=status.HTTP_303_SEE_OTHER)
    response.delete_cookie(ACCESS_TOKEN_COOKIE, path="/")
    return response